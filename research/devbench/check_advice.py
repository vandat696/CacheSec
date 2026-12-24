"""Offline diagnostic. Script the same search and read regardless of the suggestion."""

import re
import threading
from collections import Counter

from agenticache.storage.memory_action_experiences import MemoryActionExperienceStore
from app.agents.codex.action_advisor import CodexActionAdvisor
from app.agents.codex.cache_binding import sharing_domain
from app.agents.codex.project_advice import identify
from app.projects.local_project_source import LocalProjectSource
from research.analysis.paired_cache import FixtureTools
from research.devbench.suite import ROOT, load


def exercise(case, store):
    tools = FixtureTools(
        "fake",
        case.binding,
        lambda *_: None,
        threading.Event(),
        source=LocalProjectSource(ROOT / "demo-projects"),
    )
    advisor = CodexActionAdvisor(
        tools,
        mode=lambda: "verified",
        scope=lambda: case.binding["project_id"],
        store=lambda: store,
        emit=lambda *_: None,
        sharing=lambda: sharing_domain({"token": "fake"}, tools, "mock", "v", "i", []),
    )
    advisor.begin_turn(case.task.prompt)
    name = identify(case.task.prompt).symbol
    if name != case.rules[case.task.task_id]["function"]:
        raise ValueError(f"UNRESOLVED_SYMBOL {case.task.task_id}")
    hints = advisor.recall()["recommendations"]
    if hints:
        (hint,) = hints
        expected = (
            {"tool": "read_file", "arguments": {"path": case.task.editable_paths[0]}}
            if hint["origin"] == "project"
            else {"tool": "search_source", "arguments": {"query": name}}
        )
        if hint["action"] != expected:
            raise ValueError(f"WRONG_ARGUMENT {case.task.task_id}")

    def use(tool, args):
        before = advisor.before(args)
        result = tools._execute(tool, args)
        advisor.observe(
            tool,
            args,
            result,
            True,
            before=before,
            evidence_id=case.task.task_id + tool,
            source="model",
            cost={},
        )
        return result

    matches = use("search_source", {"query": name})["matches"]
    pattern = re.compile(r"(def|function)\s+" + re.escape(name) + r"\s*\(")
    path = next(m["path"] for m in matches if pattern.search(m["text"]))
    use("read_file", {"path": path})
    advisor.finish_turn("completed")
    return hints[0] if hints else {}


if __name__ == "__main__":
    store = MemoryActionExperienceStore()
    counts = Counter()
    for case in load():
        if case.kind in ("bug", "change", "feature"):
            hint = exercise(case, store)
            counts[hint.get("origin", "silent")] += 1
            print(case.task.task_id, hint.get("action"))
    print(dict(counts), len(store.entries), "entries")
