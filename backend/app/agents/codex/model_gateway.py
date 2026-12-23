"""Private loopback Responses boundary; both experimental branches use this transport.

The caller supplies a trusted authority/source check. No client-selected upstream,
redirect, credential logging, tool execution, or persistent response cache.
"""

import hmac
import json
import secrets
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4

from agenticache.contracts import ActionEntry, ActionKey
from agenticache.decisions import ExactActionCache
from app.agents.codex.cache_observation import CacheObservation
from app.agents.codex.model_errors import model_error_payload, model_failure_code
from app.agents.codex.responses_wire import (
    action_response,
    admission_result,
    completed_response,
    executed_action,
    request_digest,
    response_sse,
    valid_action,
)

MAX_BODY = 2_000_000
MAX_RESPONSE = 4_000_000


@dataclass(frozen=True)
class PreparedInference:
    request: dict
    advice_id: str | None = None
    advice_count: int = 0
    advice_bytes: int = 0
    source_bytes: int = 0
    context_bytes: int = 0


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class OpenAIResponsesUpstream:
    """Fixed production destinations; credentials pass only to their original service."""

    def __init__(self, *, chatgpt: bool):
        self.url = (
            "https://chatgpt.com/backend-api/codex/responses"
            if chatgpt
            else "https://api.openai.com/v1/responses"
        )
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def __call__(self, body, headers):
        allowed = {
            "authorization",
            "chatgpt-account-id",
            "openai-organization",
            "openai-project",
            "openai-beta",
            "content-type",
            "accept",
            "originator",
            "user-agent",
            "version",
            "session_id",
            "x-codex-turn-state",
            "x-codex-turn-metadata",
            "x-codex-routing-hint",
            "x-codex-installation-id",
            "x-codex-client-request-id",
            "x-openai-internal-codex-residency",
            "x-responsesapi-include-timing-metrics",
        }
        forwarded = {k: v for k, v in headers.items() if k.lower() in allowed}
        request = urllib.request.Request(self.url, data=body, headers=forwarded, method="POST")
        try:
            response = self.opener.open(request, timeout=90)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            payload = response.read(MAX_RESPONSE + 1)
            if len(payload) > MAX_RESPONSE:
                raise ValueError("MODEL_RESPONSE_LIMIT")
            # Preserve only the stream routing token; never return upstream diagnostics/headers.
            return response.status, payload, response.headers.get("x-codex-turn-state")


class ModelGateway:
    def __init__(
        self,
        *,
        mode,
        cache,
        namespace,
        check,
        permitted,
        upstream,
        emit,
        verify_request=None,
        dependency_digest=None,
        prepare_request=None,
        inference_finished=None,
        clock=time.time,
        ttl_seconds=86400,
    ):
        if mode not in {"off", "verified"}:
            raise ValueError("INVALID_CACHE_MODE")
        self.mode = mode
        # Local projects only advise the model. Legacy Control owns the exact store.
        self.cache = ExactActionCache(cache) if cache is not None else None
        self.namespace, self.check, self.permitted = namespace, check, permitted
        self.upstream, self.emit = upstream, emit
        self.verify_request = verify_request
        self.dependencies = dependency_digest or (lambda: namespace)
        self.prepare_request, self.inference_finished = prepare_request, inference_finished
        self.clock, self.ttl_seconds = clock, ttl_seconds
        if not 1 <= ttl_seconds <= 86400:
            raise ValueError("INVALID_CACHE_TTL")
        self.observation = CacheObservation()
        self.execution_decisions = {}
        self.current_decision = None
        self.entries_at_start = None
        self.attempts = self.model_requests = self.hits = self.admitted = 0
        self.lock = threading.Lock()
        self.sources = {}
        self.cached_execution = None
        self.initial_request_digest = None
        self.initial_effective_request_digest = None
        self.expected_initial_digest = None
        self.initial_input_rejected = False
        self.last_failure = None
        self.path = "/" + secrets.token_urlsafe(32) + "/responses"
        gateway = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                self.connection.settimeout(10)
                if (
                    not hmac.compare_digest(self.path, gateway.path)
                    or self.headers.get("Origin") is not None
                    or self.headers.get("Transfer-Encoding")
                    or self.headers.get("Content-Encoding")
                ):
                    self.send_error(403)
                    return
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size <= MAX_BODY:
                        self.send_error(413)
                        return
                    body = self.rfile.read(size)
                    if (
                        len(body) != size
                        or self.headers.get("Content-Type", "").split(";")[0] != "application/json"
                    ):
                        raise ValueError("MODEL_REQUEST_INVALID")
                    value = json.loads(body)
                    if not isinstance(value, dict) or value.get("stream") is not True:
                        raise ValueError("MODEL_REQUEST_INVALID")
                    status, payload, routing = gateway.resolve(value, body, self.headers)
                    self.send_response(status)
                    self.send_header(
                        "Content-Type", "text/event-stream" if status == 200 else "application/json"
                    )
                    self.send_header("Content-Length", str(len(payload)))
                    self.send_header("Cache-Control", "no-store")
                    if routing:
                        self.send_header("x-codex-turn-state", routing)
                    self.end_headers()
                    self.wfile.write(payload)
                except Exception:
                    gateway.emit("error", {"code": "CODEX_MODEL_BOUNDARY_FAILED"})
                    try:
                        self.send_error(503, "Model boundary unavailable")
                    except OSError:
                        pass  # A cancelled client may already have closed the connection.

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.server.timeout = 1
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def base_url(self):
        return f"http://127.0.0.1:{self.server.server_port}" + self.path.removesuffix("/responses")

    def resolve(self, value, body, headers):
        with self.lock:
            self.cached_execution = None
            self.sources.clear()
            self.pending = None
            self.attempts += 1
            self.last_failure = None
            started = time.monotonic()
            decision_id = uuid4().hex
            self.current_decision = {"id": decision_id, "source": "none"}
            provider_cached_tokens = None
            entry_evidence_id = None
            candidate_rejection = None
            prepared, base_digest = PreparedInference(value), None
            timings = {
                "verification_ms": 0.0,
                "lookup_ms": 0.0,
                "upstream_ms": 0.0,
                "fingerprint_ms": 0.0,
                "advice_ms": 0.0,
            }
            key, reason, outcome, status, dispatched = (
                None,
                "request_rejected",
                "rejected",
                503,
                False,
            )

            def timed(label, work):
                before = time.monotonic()
                try:
                    return work()
                finally:
                    timings[label] += (time.monotonic() - before) * 1000

            try:
                if self.initial_input_rejected:
                    raise ValueError("COMPARISON_INITIAL_INPUT_CHANGED")
                if self.verify_request:
                    timed("verification_ms", lambda: self.verify_request(value))
                timed("verification_ms", self.check)  # Same guards in off and verified.
                dependencies = timed("verification_ms", self.dependencies)
                base_digest = timed("fingerprint_ms", lambda: request_digest(value))
                if self.initial_request_digest is None:
                    self.initial_request_digest = base_digest
                    if self.expected_initial_digest and self.expected_initial_digest != base_digest:
                        self.initial_input_rejected = True
                        self.emit("error", {"code": "COMPARISON_INITIAL_INPUT_CHANGED"})
                        raise ValueError("COMPARISON_INITIAL_INPUT_CHANGED")
                if self.prepare_request:
                    prepared = timed("advice_ms", lambda: self.prepare_request(value, decision_id))
                    if not isinstance(prepared, PreparedInference):
                        raise ValueError("MODEL_CONTEXT_INVALID")
                    timed("verification_ms", self.check)
                    if timed("verification_ms", self.dependencies) != dependencies:
                        raise ValueError("CACHE_DEPENDENCIES_CHANGED")
                    if prepared.request != value:
                        # Keep the CLI's tool/schema field order on the wire.
                        body = json.dumps(
                            prepared.request, separators=(",", ":"), allow_nan=False
                        ).encode()
                key = ActionKey(
                    self.namespace,
                    timed("fingerprint_ms", lambda: request_digest(prepared.request)),
                )
                if self.initial_effective_request_digest is None:
                    self.initial_effective_request_digest = key.request_digest
                entry = None
                exact = self.mode == "verified" and self.cache is not None
                if exact:
                    reason = "storage_unavailable"
                    if self.entries_at_start is None:
                        self.entries_at_start = timed(
                            "lookup_ms", lambda: self.cache.store.count(self.namespace)
                        )
                    entry = timed("lookup_ms", lambda: self.cache.lookup(key))
                if self.mode == "off":
                    outcome, reason = "off", "cache_disabled"
                elif exact:
                    outcome, reason = "miss", "no_exact_entry"
                else:
                    outcome, reason = "experience", "no_experience_advice"
                if entry is not None:
                    action = entry.action
                    if entry.dependency_digest != dependencies:
                        entry, reason = None, "dependencies_changed"
                        candidate_rejection = reason
                    elif (
                        entry.schema_version != 1
                        or not entry.created_at <= self.clock() < entry.expires_at
                        or entry.expires_at > entry.created_at + self.ttl_seconds
                        or not valid_action(
                            action.name, json.loads(action.arguments_json), self.permitted
                        )
                    ):
                        entry, reason = None, "invalid_candidate"
                        candidate_rejection = reason
                if entry is not None:
                    timed("verification_ms", self.check)
                    if timed("verification_ms", self.dependencies) != dependencies:
                        raise ValueError("CACHE_DEPENDENCIES_CHANGED")
                    self.hits += 1
                    outcome, reason = "hit", "exact_verified"
                    self.current_decision["source"] = "cache"
                    entry_evidence_id = entry.evidence_id
                    response = action_response(action)
                    self.sources[response["output"][0]["call_id"]] = "cache"
                    self.cached_execution = executed_action(action, self.permitted)
                    self.current_decision["read_action"] = self.cached_execution
                    status, payload, routing = 200, response_sse(response), None
                else:
                    self.model_requests += 1
                    dispatched = True
                    self.current_decision["source"] = "model"
                    status, payload, routing = timed(
                        "upstream_ms", lambda: self.upstream(body, headers)
                    )
                    timed("verification_ms", self.check)
                    response = completed_response(payload) if status == 200 else None
                    usage = (response or {}).get("usage") or {}
                    details = usage.get("input_tokens_details") or {}
                    cached = details.get("cached_tokens")
                    if type(cached) is int and cached >= 0:
                        provider_cached_tokens = cached
                    action, admission_reason = admission_result(response, self.permitted)
                    if action:
                        self.current_decision["read_action"] = executed_action(
                            action, self.permitted
                        )
                        self.current_decision["model_ms"] = timings["upstream_ms"]
                        for field in ("input_tokens", "output_tokens"):
                            measured = usage.get(field)
                            if type(measured) is int and measured >= 0:
                                self.current_decision[field] = measured
                    if self.mode == "verified" and not exact:
                        if status != 200:
                            reason = "model_http_error"
                        elif prepared.advice_count:
                            reason = "experience_advice_sent"
                    if exact and action:
                        self.pending = (key, action, dependencies, decision_id)
                    elif exact:
                        self.emit(
                            "cache_admission",
                            {
                                "decision_id": decision_id,
                                "reason": admission_reason if status == 200 else "model_http_error",
                            },
                        )
                    self.last_failure = model_failure_code(status, payload)
                    if status != 200:
                        payload = model_error_payload(self.last_failure)
                return status, payload, routing
            except Exception as error:
                outcome = "rejected"
                reason = {
                    "STALE_SNAPSHOT": "source_changed",
                    "AUTHORITY_CHANGED": "authority_changed",
                    "AGENT_DENIED": "authority_denied",
                    "INTERRUPTED": "interrupted",
                    "CONTROL_HTTP_401": "authority_denied",
                    "CONTROL_HTTP_403": "authority_denied",
                    "CONTROL_UNAVAILABLE": "verification_unavailable",
                    "CODEX_MODEL_REQUEST_SCOPE_CHANGED": "request_scope_changed",
                    "COMPARISON_INITIAL_INPUT_CHANGED": "initial_input_changed",
                    "CACHE_DEPENDENCIES_CHANGED": "dependencies_changed",
                }.get(str(error), "model_unavailable" if dispatched else reason)
                status = 503
                raise
            finally:
                if self.inference_finished:
                    self.inference_finished(
                        decision_id,
                        prepared,
                        dispatched=dispatched,
                        status=status,
                        request_digest=key.request_digest if key else None,
                    )
                self.observation.request(reason, timings)
                self.emit(
                    "model_request",
                    {
                        "attempt": self.attempts,
                        "decision_id": decision_id,
                        "source": self.current_decision["source"],
                        "model_dispatched": dispatched,
                        "cache_outcome": outcome,
                        "cache_reason": reason,
                        "http_status": status,
                        "provider_error": self.last_failure,
                        "provider_cached_tokens": provider_cached_tokens,
                        "duration_ms": round((time.monotonic() - started) * 1000, 3),
                        "timings_ms": {k: round(v, 3) for k, v in timings.items()},
                        "request_digest": key.request_digest if key else None,
                        "base_request_digest": base_digest,
                        "advice_id": prepared.advice_id,
                        "advice_count": prepared.advice_count,
                        "advice_input_bytes": prepared.advice_bytes if dispatched else 0,
                        "source_context_input_bytes": prepared.source_bytes if dispatched else 0,
                        "injected_context_bytes": prepared.context_bytes if dispatched else 0,
                        "entry_evidence_id": entry_evidence_id,
                        "match_kind": "exact" if self.cache is not None else "experience",
                        "candidate_rejection": candidate_rejection,
                    },
                )

    def tool_completed(self, name, args, success, *, call_id=None, duration_ms=0):
        from app.agents.codex.responses_wire import canonical

        with self.lock:
            pending = getattr(self, "pending", None)
            self.pending = None
            context = (
                self.execution_decisions.pop(call_id, None) if call_id else self.current_decision
            )
            if not context:
                return
            expected = executed_action(pending[1], self.permitted) if pending else None
            reason = "tool_failed" if not success else "not_eligible"
            try:
                if success and (context["source"] == "cache" or pending):
                    before = time.monotonic()
                    try:
                        self.check()
                    finally:
                        self.observation.timings["verification_ms"] += (
                            time.monotonic() - before
                        ) * 1000
                if (
                    pending
                    and success
                    and expected
                    and expected.name == name
                    and expected.arguments_json == canonical(args)
                    and pending[3] == context["id"]
                ):
                    if self.dependencies() != pending[2]:
                        raise ValueError("CACHE_DEPENDENCIES_CHANGED")
                    now = self.clock()
                    entry = ActionEntry(
                        pending[1],
                        pending[2],
                        context["id"],
                        now,
                        now + self.ttl_seconds,
                    )
                    recorded = self.cache.record(pending[0], entry)
                    reason = "admitted" if recorded else "store_rejected"
                    self.admitted += int(recorded)
            except Exception:
                success, reason = False, "verification_or_storage_failed"
                raise
            finally:
                if self.observation.tool(
                    (context["id"], call_id), context["source"], success, duration_ms
                ):
                    self.emit(
                        "decision_tool_result",
                        {
                            "decision_id": context["id"],
                            "call_id": call_id,
                            "source": context["source"],
                            "tool": name,
                            "success": success,
                            "duration_ms": round(duration_ms, 3),
                        },
                    )
                if pending:
                    self.emit(
                        "cache_admission",
                        {
                            "decision_id": pending[3],
                            "reason": reason,
                            "decision_kind": "exact-read",
                        },
                    )

    def summary(self):
        return {
            "mode": self.mode,
            "cache_strategy": "exact" if self.cache is not None else "experience",
            "request_attempts": self.attempts,
            "model_requests": self.model_requests,
            "inference_bypassed": self.hits,
            "admitted": self.admitted,
            "token_savings": None,
            "initial_request_digest": self.initial_request_digest,
            "initial_effective_request_digest": self.initial_effective_request_digest,
            "initial_input_measurement": "before-cache-advice",
            "cache_entries_at_start": self.entries_at_start,
            **self.observation.summary(),
        }

    def decision_source(self, call_id, name=None, args=None):
        from app.agents.codex.responses_wire import canonical

        with self.lock:
            source = self.sources.pop(call_id, "model")
            if self.cached_execution and (
                source == "cache"
                or (
                    name == self.cached_execution.name
                    and canonical(args) == self.cached_execution.arguments_json
                )
            ):
                self.cached_execution = None
                self.sources.clear()
                source = "cache"
            if self.current_decision:
                self.execution_decisions[call_id] = {**self.current_decision, "source": source}
            return source

    def tool_decision_id(self, call_id):
        return self.execution_decisions.get(call_id, {}).get("id")

    def tool_evidence(self, call_id, name, args):
        """Attribute model cost only to a recognized single-read decision.

        A raw read inside arbitrary code-mode may be projected/batched. Do not claim
        its complete output reached the model or assign the whole batch's cost to it.
        Legacy full_result_visible only describes wrapper shape; read_context
        separately proves source availability in the next actual request.
        """
        from app.agents.codex.responses_wire import canonical

        with self.lock:
            context = self.execution_decisions.get(call_id, {})
            expected = context.get("read_action")
            single_read = (
                expected and expected.name == name and expected.arguments_json == canonical(args)
            )
            return {
                "decision_id": context.get("id"),
                "full_result_visible": bool(single_read),
                **{
                    key: context.get(key) if single_read else None
                    for key in ("model_ms", "input_tokens", "output_tokens")
                },
            }

    def reset_observations(self):
        self.observation = CacheObservation()
        self.last_failure = None
        self.execution_decisions.clear()
        self.entries_at_start = None

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
