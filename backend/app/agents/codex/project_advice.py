"""Rank verified local reads and rebind shared strategies to current inputs."""

import json
import re
from collections import defaultdict
from dataclasses import dataclass

from agenticache.contracts import ToolAction
from agenticache.experience.consolidation import totals
from agenticache.experience.strategies import Support, strategy_support
from app.agents.codex.responses_wire import canonical, digest, valid_action

SYMBOL = re.compile(
    r"\b(?:hàm|function|method|phương thức)\s+[\x60'\"]?([a-zA-Z_]\w{0,95})\b", re.I
)
DECLARATION = re.compile(
    r"(?m)^[ \t]*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:function|def)\s+(\w+)\s*\("
)
FILE = re.compile(r"(?<![\w./-])(?:[\w-]+/)*[\w-]+\.[a-zA-Z0-9]{1,10}\b")


@dataclass(frozen=True)
class Task:
    intent: str
    symbols: frozenset[str]
    files: frozenset[str]
    fingerprint: str

    @property
    def symbol(self) -> str:
        """Only a single explicit name can bind the shared search strategy."""
        return next(iter(self.symbols)) if len(self.symbols) == 1 else ""


def identify(prompt: str) -> Task:
    text = prompt.casefold()
    symbols = set(SYMBOL.findall(prompt))
    symbols = {s for s in symbols if s.casefold() not in {"khác", "này", "đó", "trong", "và"}}
    if re.search(r"\b(viết (?:ca )?kiểm thử|viết test|write tests?|add tests?)\b", text):
        intent = "test"
    elif re.search(
        r"\b(sửa|khắc phục|cập nhật|thêm|đổi|fix|modify|change|update|implement)\b", text
    ):
        intent = "modify"
    elif re.search(
        r"\b(đọc|tìm|giải thích|xem|tại sao|vì sao|kiểm tra|read|find|explain|locate)\b", text
    ):
        intent = "inspect"
    else:
        intent = "unknown"
    if symbols and intent != "unknown":
        intent += "_symbol"
    return Task(intent, frozenset(symbols), frozenset(FILE.findall(prompt)), digest(prompt))


def read_keys(task: Task, text: str) -> tuple[str, ...]:
    # Bound work even if a tool returns a generated file. Only index observed lines.
    names = dict.fromkeys(DECLARATION.findall(text[:131072]))
    return (task.fingerprint, *(digest(["definition", name]) for name in list(names)[:96]))


def project_reads(cache, context, task, contents, available, revision):
    by_path = defaultdict(list)
    definitions = {digest(["definition", name]): name for name in task.symbols}
    permitted = frozenset(contents)
    for item in cache.store.list(context.scope):
        if item.context.turn_key == context.turn_key or not item.unexpired(cache.clock()):
            continue
        if item.action.name != "read_file":
            continue
        args = json.loads(item.action.arguments_json)
        if not valid_action("read_file", args, permitted):
            continue
        path = args["path"]
        keys = item.context.task_terms
        if definitions:
            matches = {definitions[key] for key in keys if key in definitions}
            if not matches or (task.files and path not in task.files):
                continue
            # Revalidate the definition on current bytes. Never replay a prior range.
            try:
                source = contents[path][:524288].decode("utf-8")
            except UnicodeDecodeError:
                continue
            if matches.isdisjoint(DECLARATION.findall(source)):
                continue
        elif task.files:
            if path not in task.files:
                continue
        elif not (
            keys
            and item.source_digest == revision
            and keys[0] == task.fingerprint
            and item.context.stage == context.stage
            and item.context.intent == task.intent
            and item.context.focus == context.focus
        ):
            continue
        by_path[path].append(item)
    for path, evidence in by_path.items():
        stats = totals(evidence)
        support = Support(stats.observations, stats.failures)
        if support.utility <= 0:
            continue
        try:
            contents[path].decode("utf-8")
        except UnicodeDecodeError:
            continue
        yield suggestion("read_file", {"path": path}, support, "project", available, stats)


def suggestion(name, args, support, origin, available, stats=None):
    return {
        "action": {"tool": name, "arguments": args},
        "origin": origin,
        "utility_score": round(support.utility, 4),
        "observations": support.observations,
        "failures": stats.failures if stats else 0,
        "followed_by_edit": stats.edits if stats else 0,
        "followed_by_read": stats.reads if stats else support.observations - support.misses,
        "reasons": [
            "current_definition_or_read" if stats else "shared_search_then_read",
            "task_quality_unassessed",
        ],
        "evidence_ids": stats.recent_ids if stats else (),
        "deferred": available(ToolAction(name, canonical(args))),
    }


def candidates(cache, context, task, contents, available, domain, match_path, revision):
    if task.symbols and context.stage != "start":
        return []
    local = list(project_reads(cache, context, task, contents, available, revision))
    # Once we can point at the current definition, searching for it again is redundant.
    if task.symbols and local:
        return local
    if match_path in contents and context.stage == "after_search" and not task.files:
        support = strategy_support(cache, domain, task.intent)
        if support:
            local.append(
                suggestion("read_file", {"path": match_path}, support, "general", available)
            )
    elif task.symbol and not task.files and context.stage == "start":
        support = strategy_support(cache, domain, task.intent)
        if support:
            local.append(
                suggestion("search_source", {"query": task.symbol}, support, "general", available)
            )
    return local


def select_advice(rows, top_k, *, delivered=None):
    """Manual recall retains deferred actions. Automatic delivery excludes them first."""
    unique = {}
    best = None
    for row in sorted(
        rows,
        key=lambda item: (
            item["deferred"],
            -item["utility_score"],
            item["origin"] != "project",
            -item["observations"],
            canonical(item["action"]),
        ),
    ):
        if row["utility_score"] <= 0:
            continue
        key = digest(row["action"])
        if delivered is not None and row["deferred"]:
            continue
        if best is None:
            best = key, row["utility_score"]
        if delivered is not None and key in delivered:
            continue
        unique.setdefault(key, row)
        if len(unique) == 5:
            break
    pool = list(unique.values())
    if not pool:
        return []
    if top_k != "adaptive":
        return pool[: int(top_k)]
    # Keep the strongest positive candidate. Additional alternatives must have
    # at least half its support score and clear the sparse-evidence floor.
    # Do not promote a weak alternative just because the best was already sent.
    best_key, score = best
    cutoff = max(0.2, score / 2)
    return [r for key, r in unique.items() if key == best_key or r["utility_score"] >= cutoff]
