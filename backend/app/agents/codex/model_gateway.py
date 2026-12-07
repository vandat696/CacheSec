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

from app.agents.codex.responses_wire import (
    action_response,
    admitted_action,
    completed_response,
    executed_action,
    request_digest,
    response_sse,
    valid_action,
)
from cachesec.contracts import ActionKey
from cachesec.engine import ExactActionCache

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
        self, *, mode, cache, namespace, check, permitted, upstream, emit, verify_request=None
    ):
        if mode not in {"off", "verified"}:
            raise ValueError("INVALID_CACHE_MODE")
        self.mode, self.cache = mode, ExactActionCache(cache)
        self.namespace, self.check, self.permitted = namespace, check, permitted
        self.upstream, self.emit = upstream, emit
        self.verify_request = verify_request
        self.attempts = self.model_requests = self.hits = self.admitted = 0
        self.lock = threading.Lock()
        self.sources = {}
        self.cached_execution = None
        self.initial_request_digest = None
        self.expected_initial_digest = None
        self.initial_input_rejected = False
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
            if self.initial_input_rejected:
                raise ValueError("COMPARISON_INITIAL_INPUT_CHANGED")
            if self.verify_request:
                self.verify_request(value)
            self.cached_execution = None
            self.sources.clear()
            self.pending = None
            self.check()  # Also off: both branches pay the same source/authorization overhead.
            self.attempts += 1
            started = time.monotonic()
            key = ActionKey(self.namespace, request_digest(value))
            if self.initial_request_digest is None:
                self.initial_request_digest = key.request_digest
                if (
                    self.expected_initial_digest
                    and self.expected_initial_digest != key.request_digest
                ):
                    self.initial_input_rejected = True
                    self.emit("error", {"code": "COMPARISON_INITIAL_INPUT_CHANGED"})
                    raise ValueError("COMPARISON_INITIAL_INPUT_CHANGED")
            action = self.cache.lookup(key) if self.mode == "verified" else None
            outcome = self.mode if self.mode != "verified" else "miss"
            if action is not None:
                if not valid_action(action.name, json.loads(action.arguments_json), self.permitted):
                    raise ValueError("CACHE_ACTION_REJECTED")
                self.check()
                self.hits += 1
                outcome = "hit"
                response = action_response(action)
                self.sources[response["output"][0]["call_id"]] = "cache"
                self.cached_execution = executed_action(action, self.permitted)
                status, payload, routing = 200, response_sse(response), None
            else:
                self.model_requests += 1
                status, payload, routing = self.upstream(body, headers)
                self.check()
                response = completed_response(payload) if status == 200 else None
                action = admitted_action(response, self.permitted) if response else None
                if self.mode == "verified" and action:
                    # Confirm execution through the host before admission (see tool_completed).
                    self.pending = (key, action)
                if status != 200:
                    payload = b'{"error":{"message":"Model request failed"}}'
            self.emit(
                "model_request",
                {
                    "attempt": self.attempts,
                    "source": "cache" if outcome == "hit" else "model",
                    "cache_outcome": outcome,
                    "http_status": status,
                    "duration_ms": round((time.monotonic() - started) * 1000, 3),
                    "request_digest": key.request_digest,
                },
            )
            return status, payload, routing

    def tool_completed(self, name, args, success):
        from app.agents.codex.responses_wire import canonical

        with self.lock:
            pending = getattr(self, "pending", None)
            self.pending = None
            expected = executed_action(pending[1], self.permitted) if pending else None
            if (
                pending
                and success
                and expected
                and expected.name == name
                and expected.arguments_json == canonical(args)
            ):
                self.check()
                if self.cache.record(*pending):
                    self.admitted += 1

    def summary(self):
        return {
            "mode": self.mode,
            "request_attempts": self.attempts,
            "model_requests": self.model_requests,
            "inference_bypassed": self.hits,
            "admitted": self.admitted,
            "token_savings": None,
            "initial_request_digest": self.initial_request_digest,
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
                return "cache"
            return source

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
