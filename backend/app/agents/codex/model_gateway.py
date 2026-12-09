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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4

from app.agents.codex.cache_observation import CacheObservation
from app.agents.codex.model_errors import model_error_payload, model_failure_code
from app.agents.codex.read_decisions import catalog_query, is_catalog_action
from app.agents.codex.responses_wire import (
    action_response,
    admission_result,
    completed_response,
    executed_action,
    request_digest,
    response_sse,
    valid_action,
)
from cachesec.contracts import ActionEntry, ActionKey
from cachesec.engine import ExactActionCache, ScopedActionCache

MAX_BODY = 2_000_000
MAX_RESPONSE = 4_000_000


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
        clock=time.time,
        ttl_seconds=86400,
    ):
        if mode not in {"off", "verified"}:
            raise ValueError("INVALID_CACHE_MODE")
        self.mode, self.cache = mode, ExactActionCache(cache)
        self.scoped_cache = ScopedActionCache(cache)
        self.catalog_pending = False
        self.namespace, self.check, self.permitted = namespace, check, permitted
        self.upstream, self.emit = upstream, emit
        self.verify_request = verify_request
        self.dependencies = dependency_digest or (lambda: namespace)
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

    def begin_turn(self, *, catalog=False):
        with self.lock:
            self.catalog_pending = catalog
            self.pending = None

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
            entry_evidence_id = None
            query = None
            match_kind = "exact"
            candidate_reason = None
            candidate_rejection = None
            timings = {
                "verification_ms": 0.0,
                "lookup_ms": 0.0,
                "upstream_ms": 0.0,
                "fingerprint_ms": 0.0,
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
                key = ActionKey(
                    self.namespace, timed("fingerprint_ms", lambda: request_digest(value))
                )
                if self.initial_request_digest is None:
                    self.initial_request_digest = key.request_digest
                    if (
                        self.expected_initial_digest
                        and self.expected_initial_digest != key.request_digest
                    ):
                        self.initial_input_rejected = True
                        self.emit("error", {"code": "COMPARISON_INITIAL_INPUT_CHANGED"})
                        raise ValueError("COMPARISON_INITIAL_INPUT_CHANGED")
                entry = None
                if self.catalog_pending:
                    query = catalog_query(value, self.namespace)
                if self.mode == "verified":
                    reason = "storage_unavailable"
                    if self.entries_at_start is None:
                        self.entries_at_start = timed(
                            "lookup_ms", lambda: self.cache.store.count(self.namespace)
                        )
                    if query:
                        result = timed(
                            "lookup_ms",
                            lambda: self.scoped_cache.lookup(
                                self.namespace,
                                query,
                                now=self.clock(),
                                ttl_seconds=self.ttl_seconds,
                            ),
                        )
                        entry = result.entry
                        candidate_reason = result.reason
                        if result.outcome == "rejected":
                            candidate_rejection = result.reason
                        if entry:
                            match_kind = "scoped"
                    if entry is None:
                        entry = timed("lookup_ms", lambda: self.cache.lookup(key))
                outcome, reason = (
                    ("off", "cache_disabled")
                    if self.mode == "off"
                    else ("miss", candidate_reason or "no_exact_entry")
                )
                if entry is not None:
                    action = entry.action
                    if match_kind == "exact" and entry.dependency_digest != dependencies:
                        entry, reason = None, "dependencies_changed"
                        candidate_rejection = reason
                    elif (
                        entry.schema_version != (2 if match_kind == "scoped" else 1)
                        or not entry.created_at <= self.clock() < entry.expires_at
                        or entry.expires_at > entry.created_at + self.ttl_seconds
                        or not valid_action(
                            action.name, json.loads(action.arguments_json), self.permitted
                        )
                        or (
                            match_kind == "scoped" and not is_catalog_action(action, self.permitted)
                        )
                    ):
                        entry, reason = None, "invalid_candidate"
                        candidate_rejection = reason
                if entry is not None:
                    timed("verification_ms", self.check)
                    if (
                        match_kind == "exact"
                        and timed("verification_ms", self.dependencies) != dependencies
                    ):
                        raise ValueError("CACHE_DEPENDENCIES_CHANGED")
                    if match_kind == "scoped" and catalog_query(value, self.namespace) != query:
                        raise ValueError("CACHE_DEPENDENCIES_CHANGED")
                    self.hits += 1
                    outcome, reason = "hit", match_kind + "_verified"
                    self.current_decision["source"] = "cache"
                    entry_evidence_id = entry.evidence_id
                    response = action_response(action)
                    self.sources[response["output"][0]["call_id"]] = "cache"
                    self.cached_execution = executed_action(action, self.permitted)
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
                    action, admission_reason = admission_result(response, self.permitted)
                    if self.mode == "verified" and action:
                        scoped = (
                            query if query and is_catalog_action(action, self.permitted) else None
                        )
                        self.pending = (key, action, dependencies, decision_id, scoped)
                    elif self.mode == "verified":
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
                # A retry/second inference is never another catalog opportunity.
                self.catalog_pending = False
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
                        "duration_ms": round((time.monotonic() - started) * 1000, 3),
                        "timings_ms": {k: round(v, 3) for k, v in timings.items()},
                        "request_digest": key.request_digest if key else None,
                        "entry_evidence_id": entry_evidence_id,
                        "match_kind": match_kind,
                        "decision_kind": query.kind if query else None,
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
                        self.scoped_cache.dependency_digest(pending[4])
                        if pending[4]
                        else pending[2],
                        context["id"],
                        now,
                        now + self.ttl_seconds,
                        schema_version=2 if pending[4] else 1,
                        decision=pending[4],
                    )
                    recorded = (
                        self.scoped_cache.record(self.namespace, pending[4], entry)
                        if pending[4]
                        else self.cache.record(pending[0], entry)
                    )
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
                            "decision_kind": pending[4].kind if pending[4] else "exact-read",
                        },
                    )

    def summary(self):
        return {
            "mode": self.mode,
            "request_attempts": self.attempts,
            "model_requests": self.model_requests,
            "inference_bypassed": self.hits,
            "admitted": self.admitted,
            "token_savings": None,
            "initial_request_digest": self.initial_request_digest,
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

    def reset_observations(self):
        self.observation = CacheObservation()
        self.last_failure = None
        self.execution_decisions.clear()
        self.entries_at_start = None

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
