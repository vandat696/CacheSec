"""One prompt sequence, two persistent threads and two scoped physical working copies."""

import json
import threading
import time
from uuid import uuid4

from agenticache.live_tool_shadow import LiveToolShadow
from app.agents.codex.control_tools import ToolFailure
from app.agents.codex.host import CodexHost
from app.agents.codex.sequence_project_tools import SequenceProjectTools
from app.projects.local_project_source import LocalProjectSource
from app.projects.local_sequence_workspace import LocalSequenceWorkspace


class CodexSequenceHost:
    def __init__(self, setup):
        self.setup = setup
        self.workspace = LocalSequenceWorkspace.create(
            LocalProjectSource(), setup["local_project"], setup["sequence_id"], setup["owner"]
        )
        self.stop_event, self.finished = threading.Event(), threading.Event()
        self.lock, self.output_lock = threading.Lock(), threading.Lock()
        self.phase = self.run_id = self.status = None
        self.phase_failed, self.blocked = False, False
        self.usage = None
        self.usage_totals = {}
        self.active = None
        self.step = 0
        self.host = CodexHost(
            setup,
            emit=self.event,
            experiment_stop=self.stop_event,
            tools_factory=lambda emit, cancelled: SequenceProjectTools(
                setup["token"], self.workspace, "off", emit, cancelled
            ),
        )
        try:
            self.tools = {
                "off": self.host.tools,
                "verified": SequenceProjectTools(
                    setup["token"], self.workspace, "verified", self.event, self.host.cancelled
                ),
            }
            self.threads = {"off": self.host.thread}
            self.shadows = {"off": self.host.shadow, "verified": LiveToolShadow(self.event)}
            self.shadow = self.host.shadow
            if self.tools["off"].snapshot != self.tools["verified"].snapshot:
                raise ToolFailure("COMPARISON_BINDING_CHANGED")
            self.emit(
                "sequence_started",
                {
                    "sequence_id": self.workspace.id,
                    "project_id": self.workspace.project_id,
                    "baseline_manifest_digest": self.workspace.baseline["snapshot"][
                        "manifest_digest"
                    ],
                    "locations": {branch: self.workspace.location(branch) for branch in self.tools},
                    "initial_conditions_match": True,
                },
            )
        except Exception:
            self.host.close()
            raise

    def emit(self, kind, data):
        with self.output_lock:
            print(json.dumps({"kind": kind, "data": data, "at": time.time()}), flush=True)

    def event(self, kind, data):
        if kind == "usage":
            self.usage = data.get("total")
        if kind == "error" and self.phase:
            self.phase_failed = True
            self.status = "failed"
            self.stop_event.set()
        if kind == "tool_end" and data.get("result", {}).get("error") in {
            "PROJECT_WRITE_UNKNOWN",
            "STALE_SNAPSHOT",
            "AUTHORITY_CHANGED",
            "AGENT_DENIED",
        }:
            self.phase_failed = True
            self.stop_event.set()
            self.host.cancelled.set()
        terminal = kind == "turn" and data.get("status") != "inProgress"
        if terminal:
            self.status = data["status"]
        if kind == "turn":
            kind = "branch_turn"
        if self.phase:
            data = {**data, "branch": self.phase, "run_id": self.run_id}
        self.emit(kind, data)
        if terminal or (kind == "error" and self.phase):
            self.finished.set()

    def command(self, value):
        if value.get("action") == "stop":
            self.stop_event.set()
            self.host.command({"action": "stop"})
            return
        prompt = value.get("prompt")
        if value.get("action") != "send" or not isinstance(prompt, str) or not prompt.strip():
            raise ToolFailure("INVALID_COMMAND")
        if len(prompt) > 4000:
            raise ToolFailure("INVALID_COMMAND")
        with self.lock:
            if self.blocked:
                raise ToolFailure("SEQUENCE_TERMINATED")
            if self.active and self.active.is_alive():
                raise ToolFailure("COMPARISON_RUNNING")
            if self.host.turn or self.host.gateway.lock.locked():
                raise ToolFailure("PREVIOUS_MODEL_REQUEST_STOPPING")
            if self.host.tools.tool_lock.locked():
                raise ToolFailure("PREVIOUS_TOOL_STOPPING")
            self.stop_event.clear()
            self.active = threading.Thread(target=self.run, args=(prompt,), daemon=True)
            self.active.start()

    def activate(self, phase):
        self.phase = phase
        self.host.cancelled.clear()
        self.host.tools = self.tools[phase]
        self.host.shadow = self.shadows[phase]
        self.shadow = self.host.shadow
        self.host.calls.clear()
        self.host.tools.check()
        gateway = self.host.gateway
        gateway.mode = phase
        gateway.pending = None
        gateway.initial_request_digest = None
        gateway.initial_effective_request_digest = None
        gateway.initial_input_rejected = False
        gateway.attempts = gateway.model_requests = gateway.hits = gateway.admitted = 0
        gateway.reset_observations()
        if phase in self.threads:
            self.host.thread = self.threads[phase]
        else:
            self.host.start_thread()
            self.threads[phase] = self.host.thread

    def run(self, prompt):
        step_started = time.monotonic()
        self.step += 1
        self.run_id = str(uuid4())
        summaries, starts = [], {}
        off_digest = None
        status = "completed"
        self.emit("turn", {"turn_id": self.run_id, "status": "inProgress"})
        self.emit(
            "comparison_start",
            {
                "run_id": self.run_id,
                "model": self.host.model,
                "sequence_id": self.workspace.id,
                "sequence_step": self.step,
                "comparison_kind": "prompt-sequence",
                "order": ["off", "verified"],
                "snapshot_id": self.workspace.baseline["snapshot"]["snapshot_id"],
            },
        )
        try:
            self.workspace.verify_baseline()
            for phase, tools in self.tools.items():
                tools.check()
                starts[phase] = tools.snapshot["manifest_digest"]
            for phase in ("off", "verified"):
                if self.stop_event.is_set():
                    status = "interrupted"
                    break
                self.activate(phase)
                gateway = self.host.gateway
                # Only the first prompt starts from identical thread history. Later histories
                # are an outcome of the intervention, not a reason to reset/reject the series.
                gateway.expected_initial_digest = (
                    off_digest if phase == "verified" and self.step == 1 else None
                )
                self.finished.clear()
                self.status, self.phase_failed, self.usage = None, False, None
                started = time.monotonic()
                self.emit(
                    "branch_start",
                    {"branch": phase, "run_id": self.run_id, "sequence_step": self.step},
                )
                self.host.command({"action": "send", "prompt": prompt})
                if not self.finished.wait(620):
                    self.host.command({"action": "stop"})
                    raise ToolFailure("COMPARISON_TIMEOUT")
                deadline = time.monotonic() + 5
                while gateway.lock.locked() or self.host.tools.tool_lock.locked():
                    if time.monotonic() > deadline:
                        raise ToolFailure("PREVIOUS_MODEL_REQUEST_STOPPING")
                    time.sleep(0.01)
                summary = {
                    **gateway.summary(),
                    "branch": phase,
                    "status": "failed"
                    if self.phase_failed
                    else "interrupted"
                    if self.stop_event.is_set()
                    else self.status,
                    "usage": self.step_usage(phase),
                    "usage_measurement": "thread-total-delta",
                    "test_status": None,
                    "duration_ms": round((time.monotonic() - started) * 1000, 3),
                    "workspace_manifest_at_start": starts[phase],
                    "workspace_manifest_at_end": self.tools[phase].snapshot["manifest_digest"],
                }
                summaries.append(summary)
                if phase == "off":
                    off_digest = summary["initial_request_digest"]
                self.emit("branch_summary", {**summary, "run_id": self.run_id})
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
            self.blocked = status != "completed"
            self.phase = None
            self.emit(
                "comparison_summary",
                {
                    "run_id": self.run_id,
                    "sequence_id": self.workspace.id,
                    "sequence_step": self.step,
                    "comparison_kind": "prompt-sequence",
                    "status": status,
                    "step_duration_ms": round((time.monotonic() - step_started) * 1000, 3),
                    "branches": summaries,
                    "measurement": "technical-demo",
                    "sequence_initial_conditions_match": True,
                    "step_starting_states_match": starts.get("off") == starts.get("verified")
                    if len(starts) == 2
                    else None,
                    "initial_conditions_match": bool(
                        off_digest and summaries[-1].get("initial_request_digest") == off_digest
                    )
                    if summaries and summaries[-1]["branch"] == "verified"
                    else None,
                    "order_controlled": False,
                    "token_savings": None,
                },
            )
            self.emit("turn", {"turn_id": self.run_id, "status": status})

    def step_usage(self, phase):
        previous = self.usage_totals.get(phase, {} if self.step == 1 else None)
        current = self.usage
        self.usage_totals[phase] = current
        if not isinstance(current, dict) or not isinstance(previous, dict):
            return None
        result = {}
        for key, value in current.items():
            before = previous.get(key, 0) if self.step == 1 else previous.get(key)
            if isinstance(value, int) and isinstance(before, int) and value >= before >= 0:
                result[key] = value - before
        return result or None

    def close(self):
        self.stop_event.set()
        self.finished.set()
        self.host.close()
