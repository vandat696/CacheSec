"""Interpret the public codex exec JSONL stream; never retain tool output or model text."""

import json

from agenticache.contracts import DecisionState, ReadOpportunity
from agenticache.read_shadow import CacheEngine

from .fixture import CONTRACT, FILES, SNAPSHOT, SYMBOL


class CodexObservation:
    def __init__(self, memory: CacheEngine):
        self.memory = memory
        self.state = DecisionState(
            "local-fixture", "quotation-smoke-v1", SNAPSHOT, "inspect-expiration", CONTRACT, SYMBOL
        )
        self.events = []
        self.observed = set()
        self.calls = {}
        self.seen_ids = set()
        self.pending = None
        self.predicted = None
        self.learning = []
        self.completed = False
        self.failed = False
        self.incomplete = False
        self.started = False
        self.usage = None

    def clear_prediction(self):
        self.pending = None
        self.predicted = None

    def consume(self, event: dict):
        kind = event["type"]
        if self.completed and (kind.startswith("item.") or kind.startswith("turn.")):
            self.incomplete = True
        if kind == "turn.started":
            if self.started:  # This adapter handles one turn per invocation.
                self.incomplete = True
            self.started = True
        elif kind == "turn.completed":
            self.completed = True
            usage = event.get("usage")
            if isinstance(usage, dict):
                self.usage = {
                    k: usage[k]
                    for k in ("input_tokens", "cached_input_tokens", "output_tokens")
                    if type(usage.get(k)) is int and usage[k] >= 0
                }
        elif kind in ("turn.failed", "error"):
            self.failed = True
        elif kind in ("item.started", "item.completed"):
            if not self.started:
                self.incomplete = True
            self.item(kind, event["item"])

    def item(self, kind: str, item: dict):
        category = item.get("type")
        if category in ("agent_message", "reasoning", "plan_update"):
            return
        if category != "mcp_tool_call" or item.get("server") != "cachesec_fixture":
            self.clear_prediction()
            self.events.append({"event": "other_item", "phase": kind})
            return
        key = item.get("id")
        if not isinstance(key, str):
            raise ValueError("missing tool call ID")
        name = item.get("tool")
        name = name if name in ("search_definition", "read_file") else "other"
        args = item.get("arguments")
        args = args if isinstance(args, dict) else {}
        target = args.get("path")
        target = target if isinstance(target, str) and target in FILES else None
        if kind == "item.started":
            if key in self.seen_ids:
                self.incomplete = True
            self.seen_ids.add(key)
            if self.calls:  # Overlapping calls do not establish a sequential decision.
                self.incomplete = True
                self.clear_prediction()
            number = len(self.seen_ids)
            self.calls[key] = (name, args, self.pending, number)
            row = {"event": "requested", "tool": name, "call": number}
            if self.predicted:
                row["agreed"] = name == "read_file" and self.predicted == target
            self.clear_prediction()
            self.events.append(row)
            return

        started = self.calls.pop(key, None)
        if not started or started[:2] != (name, args):
            self.incomplete = True
            self.clear_prediction()
            self.events.append({"event": "unpaired", "tool": name})
            return
        _, _, opportunity, number = started
        result = item.get("result")
        ok = (
            item.get("status") == "completed"
            and not item.get("error")
            and isinstance(result, dict)
            and not result.get("isError")
            and not result.get("is_error")
        )
        row = {"event": "completed" if ok else "failed_or_unknown", "tool": name, "call": number}
        if not ok:
            row["status_observed"] = (
                item.get("status")
                if item.get("status") in ("completed", "failed", "in_progress")
                else "unknown"
            )
            row["has_result"] = isinstance(result, dict)
            message = str(item.get("error", "")).lower()
            row["diagnostic"] = next(
                (
                    word
                    for word in (
                        "approval",
                        "rejected",
                        "sandbox",
                        "timeout",
                        "disabled",
                        "not found",
                        "permission",
                        "cancel",
                        "disconnect",
                        "invalid",
                        "transport",
                    )
                    if word in message
                ),
                "unspecified",
            )
        self.events.append(row)
        if not ok:
            self.clear_prediction()
            return
        content = result.get("content")
        try:
            data = json.loads(content[0]["text"]) if len(content) == 1 else None
        except (TypeError, IndexError, KeyError, ValueError):
            data = None
        if name == "search_definition" and args == {"symbol": SYMBOL}:
            expected = [path for path, source in FILES.items() if f"def {SYMBOL}(" in source]
            if data == expected:
                self.pending = ReadOpportunity(
                    self.state, tuple(data), frozenset(self.observed), frozenset(FILES)
                )
                self.predicted = self.memory.predict(self.pending)
                row["shadow"] = self.predicted or "abstain"
        elif name == "read_file" and target and data == FILES[target]:
            row["target"] = target
            self.observed.add(target)
            if opportunity and opportunity.target() == target:
                self.learning.append((opportunity, target))

    def finish(self, returncode: int) -> dict:
        if returncode or self.failed:
            status = "failed"
        elif not self.started or not self.completed or self.calls or self.incomplete:
            status = "incomplete"
        else:
            status = "completed"
            for opportunity, path in self.learning:
                self.memory.record(opportunity, path)
        return {
            "schema": "cachesec.codex-observation.v1",
            "status": status,
            "observed_search_read": bool(self.learning) and status == "completed",
            "mode": "shadow",
            "snapshot": SNAPSHOT,
            "events": self.events,
            "usage": self.usage,
            "model_requests": None,
            "inference_bypassed": 0,
        }
