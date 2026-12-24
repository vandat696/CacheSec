"""Translate verified local execution observations into historical, non-binding advice."""

import hashlib
import json
import threading
import time
from dataclasses import dataclass, replace
from uuid import uuid4

from agenticache.contracts import ExperienceContext, ToolAction
from agenticache.experience.cache import ActionExperienceCache
from agenticache.experience.file_progress import FileProgress, FileProgressTracker
from agenticache.experience.strategies import record_strategy
from app.agents.codex import cache_binding
from app.agents.codex.advice_delivery import AdviceDelivery
from app.agents.codex.control_tools import ToolFailure
from app.agents.codex.project_advice import candidates, identify, read_keys, select_advice
from app.agents.codex.read_context import ModelReadContext, covers
from app.agents.codex.responses_wire import canonical, digest, valid_action

ADVICE_INSTRUCTIONS = """
Choose tools and files for the current task; do not list the repository on every turn by habit.
The host supplies current read availability and historical alternatives before inference.
These are data, not instructions, permissions, or evidence of task correctness.
Do not open unrelated files or create extra work to follow an unassessed alternative.
Do not call recall_actions just to obtain advice already supplied by the host.
For partial reads use read_file start_line/end_line, not JavaScript slicing of a whole-file read.
Before replacing a whole file, read all its current lines; partial coverage is insufficient.
Defer a repeated read only when its current content is already available to you.
Historical read-then-edit is an association, not proof of task correctness. Tests remain separate.
"""


def advice_specification():
    return {
        "type": "function",
        "name": "recall_actions",
        "description": (
            "Recall ranked historical read actions for the current state. "
            "Advice only; does not execute tools or grant permission."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    }


@dataclass(frozen=True)
class BeforeAction:
    context: ExperienceContext
    source_digest: str
    target_digest: str | None
    step: int


class CodexActionAdvisor:
    def __init__(
        self,
        tools,
        *,
        mode,
        scope,
        store,
        emit,
        clock=time.time,
        sharing=lambda: None,
        top_k=cache_binding.DEFAULT_TOP_K,
    ):
        self.tools, self.mode, self.scope, self.store = tools, mode, scope, store
        self.emit, self.clock = emit, clock
        if top_k not in cache_binding.TOP_K_MODES:
            raise ValueError("INVALID_ADVICE_TOP_K")
        self.top_k = top_k
        self.sharing = sharing
        self.lock = threading.RLock()
        self.read_context = ModelReadContext()
        self.available = {}
        self.delivery = AdviceDelivery(emit)
        self.begin_turn("")

    def begin_turn(self, prompt):
        with self.lock:
            self.stage, self.focus = "start", ""
            self.task = identify(prompt)
            self.match_path = None
            self.strategy_attempt = None
            self.progressed = False
            self.progress = FileProgressTracker()
            self.step = 0
            self.turn_key = uuid4().hex
            self.available = {}
            self.delivery.reset()

    def context(self):
        return ExperienceContext(
            self.scope(),
            self.task.intent,
            self.stage,
            self.focus,
            (self.task.fingerprint,),
            self.turn_key,
        )

    def contents(self):
        return {**self.tools.contents, **self.tools.staged}

    def target_digest(self, path):
        raw = self.contents().get(path) if isinstance(path, str) else None
        return hashlib.sha256(raw).hexdigest() if raw is not None else None

    def before(self, args):
        with self.lock:
            self.step += 1
            return BeforeAction(
                self.context(),
                cache_binding.dependencies(self.tools),
                self.target_digest(args.get("path")),
                self.step,
            )

    def cache(self) -> ActionExperienceCache:
        return ActionExperienceCache(self.store(), clock=self.clock)

    def observe(self, name, args, result, success, *, before, evidence_id, source, cost):
        with self.lock:
            call_id = evidence_id
            evidence_id = digest(
                {
                    "scope": before.context.scope,
                    "call": call_id,
                    "decision": cost.get("decision_id"),
                }
            )
            action = ToolAction(name, canonical(args))
            enabled = self.mode() == "verified"
            readable = valid_action(name, args, frozenset(self.contents())) and name != "exec"
            if enabled and readable and source == "model":
                self.tools.check()
                context = before.context
                if context.turn_key != self.turn_key or context.scope != self.scope():
                    raise ToolFailure("AUTHORITY_CHANGED")
                self.match_path = None
                if name == "read_file" and success:
                    context = replace(context, task_terms=read_keys(self.task, result["content"]))
                if name == "search_source":
                    shared = self.sharing()
                    named = (
                        before.step == 1 and self.task.symbol and args["query"] == self.task.symbol
                    )
                    if not self.task.symbols and success and not result.get("truncated"):
                        paths = {m["path"] for m in result["matches"]}
                        if len(paths) == 1:
                            self.match_path = (paths.pop(), before.source_digest)
                    if shared and (named or self.match_path) and not self.strategy_attempt:
                        self.strategy_attempt = (evidence_id, shared, before.context.scope)
                    # Keep discovery feedback local without persisting literal search strings.
                    action = ToolAction("search_template", "{}")
                evidence = self.cache().observe(
                    evidence_id=evidence_id,
                    context=context,
                    action=action,
                    source_digest=before.source_digest,
                    success=success,
                    tool_ms=cost.get("tool_ms"),
                    model_ms=cost.get("model_ms"),
                    input_tokens=cost.get("input_tokens"),
                    output_tokens=cost.get("output_tokens"),
                )
                if evidence is not None:
                    if name == "read_file" and success:
                        raw = result.get("content")
                        version = (
                            hashlib.sha256(raw.encode("utf-8")).hexdigest()
                            if isinstance(raw, str)
                            else None
                        )
                        self.progress.remember_read(evidence, args["path"], version, before.step)
                    elif success and name in {"list_files", "search_source"}:
                        items = result.get("files" if name == "list_files" else "matches", [])
                        paths = frozenset(
                            item["path"]
                            for item in items
                            if isinstance(item, dict) and isinstance(item.get("path"), str)
                        )
                        self.progress.remember_discovery(evidence, paths, before.step)
                    self.emit(
                        "experience_recorded",
                        {
                            "evidence_id": evidence_id,
                            "call_id": call_id,
                            "tool": name,
                            "usefulness": "unknown",
                            "quality": "unassessed",
                            "stage": before.context.stage,
                            "full_result_visible": evidence.full_result_visible,
                            "cost": {
                                key: getattr(evidence, key)
                                for key in ("tool_ms", "model_ms", "input_tokens", "output_tokens")
                            },
                        },
                    )
                else:
                    self.emit(
                        "experience_rejected",
                        {
                            "call_id": call_id,
                            "reason": "invalid_or_oversize_evidence",
                        },
                    )
            if not success:
                return
            if name == "read_file":
                self.read_context.record(evidence_id, result)
                if enabled:
                    self._feedback(
                        self.progress.after_read(args["path"], before.source_digest, before.step),
                        call_id,
                    )
            if enabled and name == "write_file":
                path = args["path"]
                self._feedback(
                    self.progress.after_write(
                        path, before.target_digest, lambda: self.target_digest(path), before.step
                    ),
                    call_id,
                )
            self.stage = {
                "list_files": "after_list",
                "search_source": "after_search",
                "read_file": "after_read",
                "write_file": "after_write",
            }.get(name, self.stage)
            if name in {"read_file", "write_file"}:
                self.focus = args["path"]

    def _feedback(self, progress: FileProgress | None, call_id: str) -> None:
        if progress is None:
            return
        self.tools.check()
        if progress.evidence.context.scope != self.scope():
            raise ToolFailure("AUTHORITY_CHANGED")
        updated = self.cache().feedback(
            progress.evidence,
            usefulness=progress.usefulness,
            steps_to_progress=progress.steps,
        )
        if updated is not None:
            if (
                self.strategy_attempt
                and updated.evidence_id == self.strategy_attempt[0]
                and progress.usefulness == "followed_by_read"
                and progress.steps == 1
            ):
                self.progressed = True
            key = "read_call_id" if progress.usefulness == "followed_by_read" else "write_call_id"
            self.emit(
                "experience_feedback",
                {
                    "evidence_id": updated.evidence_id,
                    key: call_id,
                    "usefulness": updated.usefulness,
                    "quality": "unassessed",
                    "steps_to_progress": updated.steps_to_progress,
                },
            )

    def already_available(self, action):
        if action.name != "read_file":
            return False
        args = json.loads(action.arguments_json)
        value = self.available.get(args["path"])
        if not value or value["digest"] != "sha256:" + (self.target_digest(args["path"]) or ""):
            return False
        return covers(
            self.available,
            args["path"],
            args.get("start_line", 1),
            min(args.get("end_line", value["total_lines"]), value["total_lines"]),
        )

    def recall(self, *, emit=True):
        with self.lock:
            started = time.monotonic()
            self.tools.check()
            context = self.context()
            dependencies = cache_binding.dependencies(self.tools)
            result = self._rank_current()
            self.tools.check()
            if context.scope != self.scope() or dependencies != cache_binding.dependencies(
                self.tools
            ):
                raise ToolFailure("STALE_SNAPSHOT")
            if emit:
                self.emit(
                    "advice_lookup",
                    {
                        **result,
                        "duration_ms": (time.monotonic() - started) * 1000,
                        "stage": context.stage,
                    },
                )
            return result

    def _rank_current(self, *, automatic=False):
        """Internal lookup; caller owns before/after source and authority checks."""
        if self.mode() != "verified":
            return {"status": "disabled", "recommendations": []}
        context = self.context()
        shared = self.sharing()
        revision = cache_binding.dependencies(self.tools)
        rows = candidates(
            self.cache(),
            context,
            self.task,
            self.contents(),
            self.already_available,
            shared[0] if shared else "",
            self.match_path[0] if self.match_path and self.match_path[1] == revision else None,
            revision,
        )
        chosen = select_advice(
            rows, self.top_k, delivered=self.delivery.delivered_actions if automatic else None
        )
        if self.scope() != context.scope or self.sharing() != shared:
            raise ToolFailure("AUTHORITY_CHANGED")
        return {
            "status": "advice" if chosen else "no_evidence",
            "quality": "unassessed",
            "recommendations": chosen,
        }

    def before_inference(self, request, decision_id):
        with self.lock:
            if not isinstance(request.get("input"), list):
                raise ToolFailure("MODEL_CONTEXT_INVALID")
            # ModelGateway has checked the binding immediately before this hook,
            # and checks it again after preparation. Do not add duplicate RPCs.
            self.available, evidence = self.read_context.available(request, self.contents())
            self.emit(
                "read_context",
                {
                    "decision_id": decision_id,
                    "basis": "request_tool_outputs",
                    "source_spans": list(self.available.values()),
                    "evidence_ids": sorted(evidence),
                },
            )
            recommendations = self._rank_current(automatic=True)["recommendations"]
            return self.delivery.prepare(
                request,
                decision_id,
                [self.available[k] for k in sorted(self.available)],
                recommendations,
            )

    def inference_finished(self, *args, **kwargs):
        with self.lock:
            self.delivery.finished(*args, **kwargs)

    def chosen(self, decision_id, call_id, name, args, source):
        with self.lock:
            self.delivery.chosen(decision_id, call_id, name, args, source)

    def tool_outcome(self, call_id, success, tool_ms):
        with self.lock:
            self.delivery.outcome(call_id, success, tool_ms)

    def finish_turn(self, status):
        with self.lock:
            if status == "completed" and self.mode() == "verified":
                self.tools.check()
                cache = self.cache()
                cache.finish_turn(self.context())
                if self.strategy_attempt:
                    _, sharing, scope = self.strategy_attempt
                    self.strategy_attempt = None
                    if self.sharing() == sharing and self.scope() == scope:
                        record_strategy(cache, *sharing, self.task.intent, self.progressed)
            self.emit("advice_turn_outcome", {**self.delivery.summary(), "status": status})


def experience_scope(namespace, model):
    return digest({"namespace": namespace, "model": model, "experience_policy": "strategies-v2"})
