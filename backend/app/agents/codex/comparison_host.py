"""Sequential paired Codex runs on one immutable source binding and model.

The cache accumulates successful read decisions across prompts in this host session.
Each phase has a new Codex thread and a new ControlTools proposal/test state.
"""

import json
import threading
import time
from uuid import uuid4

from app.agents.codex.control_tools import ToolFailure
from app.agents.codex.host import CodexHost


class CodexComparisonHost:
    def __init__(self, setup, *, host_factory=None):
        self.setup = setup
        self.mode = setup["cache_mode"]
        self.stop_event = threading.Event()
        self.finished = threading.Event()
        self.lock = threading.Lock()
        self.output_lock = threading.Lock()
        self.phase = None
        self.run_id = None
        self.status = None
        self.phase_failed = False
        self.usage = None
        self.test_status = None
        self.active = None
        self.host = (host_factory or CodexHost)(
            setup, emit=self.event, experiment_stop=self.stop_event
        )
        self.shadow = self.host.shadow

    def event(self, kind, data):
        if kind == "usage":
            self.usage = data.get("total")
        if kind == "test":
            self.test_status = data.get("status")
        if kind == "error" and self.phase:
            self.status = "failed"
            self.phase_failed = True
            self.stop_event.set()
            self.finished.set()
        if kind == "ready":
            if self.phase:
                return
            data = {**data, "cache_mode": self.mode}
        if kind == "turn" and data.get("status") != "inProgress":
            self.status = data["status"]
            self.finished.set()
        # Global run status is emitted only by the coordinator. Keep native statuses in trace.
        if kind == "turn":
            kind = "branch_turn"
        if self.phase:
            data = {**data, "branch": self.phase, "run_id": self.run_id}
        self.emit(kind, data)

    def emit(self, kind, data):
        with self.output_lock:
            print(json.dumps({"kind": kind, "data": data, "at": time.time()}), flush=True)

    def command(self, value):
        if value.get("action") == "stop":
            self.stop_event.set()
            self.host.command({"action": "stop"})
            return
        prompt = value.get("prompt")
        if (
            value.get("action") != "send"
            or not isinstance(prompt, str)
            or not 1 <= len(prompt.strip()) <= 4000
        ):
            raise ToolFailure("INVALID_COMMAND")
        with self.lock:
            if self.active and self.active.is_alive():
                raise ToolFailure("COMPARISON_RUNNING")
            if self.host.tools.tool_lock.locked():
                raise ToolFailure("PREVIOUS_TOOL_STOPPING")
            if self.host.turn:
                raise ToolFailure("PREVIOUS_TURN_STOPPING")
            if self.host.gateway.lock.locked():
                raise ToolFailure("PREVIOUS_MODEL_REQUEST_STOPPING")
            self.stop_event.clear()
            self.active = threading.Thread(target=self.run, args=(prompt,), daemon=True)
            self.active.start()

    def run(self, prompt):
        run_id = str(uuid4())
        self.run_id = run_id
        self.emit("turn", {"turn_id": run_id, "status": "inProgress"})
        self.emit(
            "comparison_start",
            {
                "run_id": run_id,
                "model": self.host.model,
                "snapshot_id": self.host.tools.snapshot_id,
                "manifest_digest": self.host.tools.snapshot["manifest_digest"],
                "namespace": self.host.gateway.namespace,
                "order": ["off", "verified"] if self.mode == "compare" else ["verified"],
            },
        )
        summaries = []
        off_initial_digest = None
        status = "completed"
        phases = ["off", "verified"]
        try:
            for phase in phases:
                if self.stop_event.is_set():
                    status = "interrupted"
                    break
                self.phase = phase
                self.host.cancelled.clear()
                self.host.tools = self.host.create_tools()
                if self.host.cache_namespace() != self.host.gateway.namespace:
                    raise ToolFailure("COMPARISON_BINDING_CHANGED")
                gateway = self.host.gateway
                gateway.mode = phase
                gateway.pending = None
                gateway.initial_request_digest = None
                gateway.initial_effective_request_digest = None
                gateway.initial_input_rejected = False
                gateway.expected_initial_digest = (
                    off_initial_digest if phase == "verified" else None
                )
                gateway.attempts = gateway.model_requests = gateway.hits = gateway.admitted = 0
                gateway.reset_observations()
                self.host.calls.clear()
                self.host.start_thread()
                self.finished.clear()
                self.status = None
                self.phase_failed = False
                self.usage = self.test_status = None
                started = time.monotonic()
                self.emit("branch_start", {"branch": phase})
                self.host.command({"action": "send", "prompt": prompt})
                if not self.finished.wait(620):
                    self.host.command({"action": "stop"})
                    raise ToolFailure("COMPARISON_TIMEOUT")
                summary = {
                    **gateway.summary(),
                    "branch": phase,
                    "status": "failed"
                    if self.phase_failed or self.status == "failed"
                    else ("interrupted" if self.stop_event.is_set() else self.status),
                    "usage": self.usage,
                    "test_status": self.test_status,
                    "duration_ms": round((time.monotonic() - started) * 1000, 3),
                }
                summaries.append(summary)
                if phase == "off":
                    off_initial_digest = summary["initial_request_digest"]
                self.emit("branch_summary", summary)
                if summary["status"] != "completed":
                    status = summary["status"] or "failed"
                    break
        except Exception as error:
            status = "failed"
            self.emit(
                "error",
                {
                    "code": str(error)
                    if isinstance(error, ToolFailure)
                    else "CODEX_COMPARISON_FAILED"
                },
            )
        finally:
            self.phase = None
            self.emit(
                "comparison_summary",
                {
                    "run_id": run_id,
                    "status": status,
                    "branches": summaries,
                    "token_savings": None,
                    "measurement": "technical-demo",
                    "order_controlled": False,
                    "initial_conditions_match": (
                        summaries[-1]["initial_request_digest"] == off_initial_digest
                        if self.mode == "compare"
                        and summaries
                        and summaries[-1]["branch"] == "verified"
                        and off_initial_digest
                        and summaries[-1]["initial_request_digest"]
                        else None
                    ),
                },
            )
            self.emit("turn", {"turn_id": run_id, "status": status})

    def close(self):
        self.stop_event.set()
        self.finished.set()
        self.host.close()
