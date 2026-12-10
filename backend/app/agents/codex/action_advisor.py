"""Translate verified local execution observations into historical, non-binding advice."""

import hashlib
import json
import re
import threading
import time
import unicodedata
from dataclasses import asdict, dataclass, replace
from uuid import uuid4

from app.agents.codex import cache_binding
from app.agents.codex.advice_delivery import AdviceDelivery
from app.agents.codex.control_tools import ToolFailure
from app.agents.codex.read_context import ModelReadContext, covers
from app.agents.codex.responses_wire import canonical, digest, valid_action
from app.agents.codex.source_read import source_read
from cachesec.contracts import ActionExperience, ExperienceContext, ToolAction
from cachesec.engine import ActionExperienceCache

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


def task_terms(prompt):
    words = re.findall(r"\w{3,}", unicodedata.normalize("NFKC", prompt).casefold())
    # Keep room for action/provenance in the store's 16 KiB evidence envelope.
    distinct = list(dict.fromkeys(words))[:128]
    return tuple(sorted(hashlib.sha256(word.encode()).hexdigest() for word in distinct))


@dataclass(frozen=True)
class BeforeAction:
    context: ExperienceContext
    source_digest: str
    target_digest: str | None
    step: int


class CodexActionAdvisor:
    def __init__(self, tools, *, mode, scope, store, emit, clock=time.time):
        self.tools, self.mode, self.scope, self.store = tools, mode, scope, store
        self.emit, self.clock = emit, clock
        self.lock = threading.RLock()
        self.read_context = ModelReadContext()
        self.available = {}
        self.delivery = AdviceDelivery(emit)
        self.begin_turn("")

    def begin_turn(self, prompt):
        with self.lock:
            self.stage, self.focus, self.terms = "start", "", task_terms(prompt)
            self.reads = {}
            self.discovery, self.step = None, 0
            self.turn_key = uuid4().hex
            self.available = {}
            self.delivery.reset()

    def context(self):
        return ExperienceContext(
            self.scope(),
            "coding-assistance",
            self.stage,
            self.focus,
            self.terms,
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

    def cache(self):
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
                now = self.clock()
                evidence = ActionExperience(
                    evidence_id,
                    before.context,
                    action,
                    before.source_digest,
                    success,
                    "unknown",
                    False,  # Visibility is now proved per actual model input, not tool shape.
                    cost.get("tool_ms"),
                    cost.get("model_ms"),
                    cost.get("input_tokens"),
                    cost.get("output_tokens"),
                    now,
                    now + cache_binding.TTL_SECONDS,
                )
                if self.cache().record(evidence):
                    if name == "read_file" and success:
                        raw = result.get("content")
                        version = (
                            hashlib.sha256(raw.encode("utf-8")).hexdigest()
                            if isinstance(raw, str)
                            else None
                        )
                        self.reads[args["path"]] = (evidence, version, before.step)
                    elif success and name in {"list_files", "search_source"}:
                        items = result.get("files" if name == "list_files" else "matches", [])
                        paths = frozenset(
                            item["path"]
                            for item in items
                            if isinstance(item, dict) and isinstance(item.get("path"), str)
                        )
                        self.discovery = (evidence, paths, before.step)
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
            if (
                enabled
                and name == "read_file"
                and self.discovery
                and args["path"] in self.discovery[1]
                and before.source_digest == self.discovery[0].source_digest
            ):
                prior_discovery = self.discovery
                self.discovery = None
                self.tools.check()
                if prior_discovery[0].context.scope != self.scope():
                    raise ToolFailure("AUTHORITY_CHANGED")
                supported = replace(
                    prior_discovery[0],
                    usefulness="followed_by_read",
                    steps_to_progress=before.step - prior_discovery[2],
                )
                if self.cache().record(supported):
                    self.emit(
                        "experience_feedback",
                        {
                            "evidence_id": supported.evidence_id,
                            "read_call_id": call_id,
                            "usefulness": "followed_by_read",
                            "quality": "unassessed",
                            "steps_to_progress": supported.steps_to_progress,
                        },
                    )
            if name == "write_file":
                self.discovery = None
                prior = self.reads.pop(args.get("path"), None)
                if (
                    enabled
                    and prior
                    and prior[1] is not None
                    and prior[1] == before.target_digest
                    and self.target_digest(args["path"]) != before.target_digest
                ):
                    self.tools.check()
                    if prior[0].context.scope != self.scope():
                        raise ToolFailure("AUTHORITY_CHANGED")
                    evidence = replace(
                        prior[0],
                        usefulness="followed_by_edit",
                        steps_to_progress=before.step - prior[2],
                    )
                    if self.cache().record(evidence):
                        self.emit(
                            "experience_feedback",
                            {
                                "evidence_id": evidence.evidence_id,
                                "write_call_id": call_id,
                                "usefulness": "followed_by_edit",
                                "quality": "unassessed",
                                "steps_to_progress": evidence.steps_to_progress,
                            },
                        )
            self.stage = {
                "list_files": "after_list",
                "search_source": "after_search",
                "read_file": "after_read",
                "write_file": "after_write",
            }.get(name, self.stage)
            if name in {"read_file", "write_file"}:
                self.focus = args["path"]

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

    def _rank_current(self):
        """Internal lookup; caller owns before/after source and authority checks."""
        if self.mode() != "verified":
            return {"status": "disabled", "recommendations": []}
        contents = self.contents()

        def eligible(action):
            args = json.loads(action.arguments_json)
            if action.name == "exec" or not valid_action(action.name, args, frozenset(contents)):
                return False
            if action.name == "read_file":
                try:
                    source_read(contents[args["path"]], args)
                except (ToolFailure, UnicodeError):
                    return False
            return True

        ranked = self.cache().rank(
            self.context(), already_available=self.already_available, eligible=eligible
        )
        recommendations = []
        for item in ranked:
            value = asdict(item)
            value["action"] = {
                "tool": item.action.name,
                "arguments": json.loads(item.action.arguments_json),
            }
            recommendations.append(value)
        return {
            "status": "advice" if ranked else "no_evidence",
            "quality": "unassessed",
            "recommendations": recommendations,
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
            recommendations = self._rank_current()["recommendations"]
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
        self.emit("advice_turn_outcome", {**self.delivery.summary(), "status": status})


def experience_scope(namespace, model):
    return digest({"namespace": namespace, "model": model, "experience_policy": "rank-v2"})
