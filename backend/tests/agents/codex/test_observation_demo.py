import json
from dataclasses import replace

import pytest

from agenticache.contracts import ReadOpportunity
from agenticache.read_shadow import CacheEngine
from agenticache.storage.sqlite_read_decisions import SqliteReadDecisionStore
from app.agents.codex.observation_demo.fixture import FILES, SYMBOL
from app.agents.codex.observation_demo.observation import CodexObservation

PATH = "quotation_validation.py"


def test_moved_launcher_keeps_the_existing_private_store():
    from pathlib import Path

    from app.agents.codex.observation_demo.__main__ import PRIVATE, ROOT

    assert ROOT == Path(__file__).resolve().parents[4]
    assert PRIVATE == ROOT / "backend/.local/action-cache"


def call(observer, name, args, data, key, **overrides):
    fields = {
        "type": "mcp_tool_call",
        "server": "cachesec_fixture",
        "tool": name,
        "arguments": args,
        "id": key,
    }
    observer.consume({"type": "item.started", "item": fields})
    result = {"content": [{"type": "text", "text": json.dumps(data)}]}
    observer.consume(
        {
            "type": "item.completed",
            "item": {**fields, "result": result, "status": "completed", **overrides},
        }
    )


def search(observer):
    call(observer, "search_definition", {"symbol": SYMBOL}, [PATH], "s")


def read(observer):
    call(observer, "read_file", {"path": PATH}, FILES[PATH], "r")


def finish(observer, code=0):
    observer.consume({"type": "turn.completed"})
    return observer.finish(code)


def start(memory):
    observer = CodexObservation(memory)
    observer.consume({"type": "turn.started"})
    return observer


def test_cold_warm_and_current_state(tmp_path):
    memory = CacheEngine(SqliteReadDecisionStore(tmp_path / "experience.sqlite"))
    cold = start(memory)
    search(cold)
    assert cold.events[-1]["shadow"] == "abstain"
    read(cold)
    assert finish(cold)["observed_search_read"]
    warm = start(CacheEngine(SqliteReadDecisionStore(tmp_path / "experience.sqlite")))
    search(warm)
    assert warm.events[-1]["shadow"] == PATH
    read(warm)
    assert warm.events[-2]["agreed"]
    call(warm, "search_definition", {"symbol": SYMBOL}, [PATH], "s2")
    assert warm.events[-1]["shadow"] == "abstain"
    report = finish(warm)
    assert report["inference_bypassed"] == 0 and report["model_requests"] is None
    assert FILES[PATH] not in json.dumps(report)


def test_matching_is_partitioned_and_can_abstain(tmp_path):
    memory = CacheEngine(SqliteReadDecisionStore(tmp_path / "memory"))
    state = start(memory).state
    opportunity = ReadOpportunity(state, (PATH,), frozenset(), frozenset({PATH}))
    memory.record(opportunity, PATH)
    for field in ("scope", "repository", "snapshot", "intent", "tool_contract", "symbol"):
        adjusted = replace(state, **{field: "other"})
        assert memory.predict(replace(opportunity, state=adjusted)) is None
    for updates in (
        {"matches": (PATH, "other")},
        {"permitted": frozenset()},
        {"observed": frozenset({PATH})},
    ):
        assert memory.predict(replace(opportunity, **updates)) is None


@pytest.mark.parametrize("failure", ["exit", "error", "missing", "parallel", "other", "mismatch"])
def test_invalid_sequence_cannot_seed_memory(tmp_path, failure):
    memory = CacheEngine(SqliteReadDecisionStore(tmp_path / "memory"))
    observer = start(memory)
    search(observer)
    if failure == "parallel":
        observer.consume(
            {
                "type": "item.started",
                "item": {
                    "type": "mcp_tool_call",
                    "id": "p",
                    "tool": "read_file",
                    "server": "cachesec_fixture",
                },
            }
        )
    if failure == "other":
        observer.consume({"type": "item.started", "item": {"type": "command_execution"}})
    if failure == "mismatch":
        call(observer, "read_file", {"path": PATH}, "wrong source", "r")
    else:
        read(observer)
    if failure == "error":
        observer.consume({"type": "turn.failed"})
    if failure == "missing":
        observer.finish(0)
    else:
        finish(observer, 1 if failure == "exit" else 0)
    next_run = start(memory)
    search(next_run)
    assert next_run.events[-1]["shadow"] == "abstain"
