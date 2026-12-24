"""V2 project boundaries and anonymous transfer, with no model/provider access."""

from dataclasses import asdict
from types import SimpleNamespace

import pytest

from agenticache.storage.memory_action_experiences import MemoryActionExperienceStore
from agenticache.storage.sqlite_action_experiences import SqliteActionExperienceStore
from app.agents.codex.action_advisor import CodexActionAdvisor
from app.agents.codex.cache_binding import sharing_domain
from app.agents.codex.source_read import source_read


@pytest.fixture(params=["memory", "sqlite"])
def store(request, tmp_path):
    if request.param == "memory":
        return MemoryActionExperienceStore()
    return SqliteActionExperienceStore(tmp_path / "experience.sqlite3")


def host(store, project, owner="owner", tenant="root", model="model", top_k="5"):
    tools = SimpleNamespace(
        local_project=True,
        repository=dict(tenant_id=tenant, repo_id=project, authority_epoch=1),
        contents={"private.py": b"def oldName(): pass\ndef target(): pass\n"},
        snapshot={"manifest_digest": "live", "source_profile_digest": project},
        config={"control_authority": {"id": "control"}},
        check=lambda: None,
        staged={},
    )
    return CodexActionAdvisor(
        tools,
        top_k=top_k,
        mode=lambda: "verified",
        scope=lambda: f"{tenant}/{owner}/{project}/{model}",
        sharing=lambda: sharing_domain(
            {"token": "test", "owner": owner, "advice_top_k": top_k}, tools, model, "cli", "i", []
        ),
        store=lambda: store,
        emit=lambda *_: None,
    )


def observe(advisor, name, args, result, key):
    advisor.observe(
        name,
        args,
        result,
        True,
        before=advisor.before(args),
        evidence_id=key,
        source="model",
        cost={"decision_id": advisor.turn_key},
    )


def search(advisor, query, paths=("private.py",)):
    observe(
        advisor, "search_source", {"query": query}, {"matches": [{"path": p} for p in paths]}, "s"
    )


def read(advisor, path="private.py"):
    args = {"path": path}
    observe(advisor, "read_file", args, source_read(advisor.tools.contents[path], args), "r" + path)


def learn(a, prompt="Sửa hàm oldName", progress=True, status="completed"):
    a.begin_turn(prompt)
    search(a, "oldName")
    if progress:
        read(a)
    a.finish_turn(status)


def test_project_index_checks_live_definition_and_does_not_leak(store):
    a = host(store, "alpha")
    learn(a)
    a.begin_turn("Cập nhật hàm target")
    (hint,) = a.recall()["recommendations"]
    assert hint["origin"] == "project"
    assert hint["action"] == {"tool": "read_file", "arguments": {"path": "private.py"}}
    a.tools.contents["private.py"] = b"def removed(): pass"
    assert not a.recall()["recommendations"]
    b = host(store, "beta")
    b.begin_turn("Sửa hàm target")
    assert not b.recall()["recommendations"]
    learn(a, progress=False)
    assert not b.recall()["recommendations"]


def test_shared_strategy_only_rebinds_current_symbol(store):
    first = host(store, "alpha")
    learn(first)
    learn(first)
    a = host(store, "gamma")
    a.begin_turn("Cập nhật hàm bestSeller trong mô-đun hiện có. Giữ hành vi các hàm khác.")
    assert not a.recall()["recommendations"]
    learn(host(store, "beta"))
    domain, _ = first.sharing()
    records = store.list(domain)
    assert len(records) == 2
    for item in records:
        stored = str(asdict(item))
        assert not item.context.task_terms
        assert not any(s in stored for s in ("private.py", "oldName", "alpha", "beta", "Sửa"))
    (hint,) = a.recall()["recommendations"]
    assert hint["origin"] == "general" and hint["utility_score"] > 0
    assert hint["action"] == {"tool": "search_source", "arguments": {"query": "bestSeller"}}
    assert not hint["evidence_ids"]
    for key in ("owner", "tenant", "model"):
        other = host(store, "gamma", **{key: "another"})
        other.begin_turn("Sửa hàm bestSeller")
        assert not other.recall()["recommendations"]
    a.begin_turn("Tìm hàm bestSeller")
    assert not a.recall()["recommendations"]
    a.begin_turn("Sửa hàm receipt và hàm oldName")
    assert not a.recall()["recommendations"]


def test_no_progress_and_interrupted_turns_do_not_earn_support(store):
    learn(host(store, "a"))
    learn(host(store, "b"), status="interrupted")
    a = host(store, "c")
    a.begin_turn("Modify function newName")
    assert not a.recall()["recommendations"]
    learn(host(store, "b"), progress=False)
    assert not a.recall()["recommendations"]


def test_symptom_prompt_uses_only_current_unique_search_hit(store):
    for project in ("a", "b"):
        learn(host(store, project), "Sửa giúp mình lỗi nhảy sai bài khi bấm tiếp")
    a = host(store, "c")
    a.tools.contents = {"player.js": b"next()", "another.js": b"next()"}
    a.begin_turn("Sửa giúp mình lỗi tự chuyển bài")
    assert not a.recall()["recommendations"]
    search(a, "next", ("player.js", "another.js"))
    assert not a.recall()["recommendations"]
    search(a, "next", ("player.js",))
    (hint,) = a.recall()["recommendations"]
    assert hint["action"] == {"tool": "read_file", "arguments": {"path": "player.js"}}
    assert "private.py" not in str(hint)
    a.tools.snapshot["manifest_digest"] = "changed"
    assert not a.recall()["recommendations"]


def test_shared_negative_evidence_suppresses_a_previously_supported_hint(store):
    for name in ("one", "two"):
        learn(host(store, name))
    a = host(store, "three")
    a.begin_turn("Sửa hàm newName")
    assert a.recall()["recommendations"]
    learn(host(store, "four"), progress=False)
    assert not a.recall()["recommendations"]


def test_automatic_delivery_is_compact_and_never_replays_old_queries(store):
    learn(host(store, "one"))
    learn(host(store, "two"))
    a = host(store, "three")
    prompt = "Sửa hàm bestSeller"
    a.begin_turn(prompt)
    request = {"input": [{"role": "user", "content": prompt}]}
    proposal = a.before_inference(request, "d")
    assert proposal.advice_count == 1
    assert "bestSeller" in str(proposal.request["input"][0])
    assert not any(
        t in str(proposal.request)
        for t in ("private.py", "oldName", "utility_score", "observations")
    )
    a.inference_finished("d", proposal, dispatched=True, status=200, request_digest="r")
    assert not a.before_inference(request, "e").advice_count


def test_incomplete_authority_disables_shared_learning(store):
    a = host(store, "one")
    a.tools.config.clear()
    assert a.sharing() is None
    learn(a)
    b = host(store, "two")
    assert not store.list(b.sharing()[0])


@pytest.mark.parametrize(("mode", "expected"), [("1", 1), ("3", 3), ("5", 5), ("adaptive", 3)])
def test_top_k_ranks_many_verified_paths_and_delivers_only_supported_actions(store, mode, expected):
    advisor = host(store, "one", top_k=mode)
    paths = [f"page{i}.py" for i in range(7)]
    advisor.tools.contents = {path: b"def example(): pass" for path in paths}
    for index in range(4):
        advisor.begin_turn("Read the project")
        for i, path in enumerate(reversed(paths)):
            if index < (4 if i == 6 else 2 if i >= 4 else 1):
                read(advisor, path)
        advisor.finish_turn("completed")
    prompt = "Read " + " and ".join(paths)
    advisor.begin_turn(prompt)
    rows = advisor.recall()["recommendations"]
    assert [row["action"]["arguments"]["path"] for row in rows] == paths[:expected]
    request = {"input": [{"role": "user", "content": prompt}]}
    prepared = advisor.before_inference(request, "d")
    assert prepared.advice_count == expected
    assert prepared.advice_bytes <= 2048
    assert prepared.request["input"][-1] == request["input"][-1]
    advisor.inference_finished("d", prepared, dispatched=True, status=200, request_digest="r")
    again = advisor.before_inference(request, "e")
    if mode == "adaptive":
        assert again.advice_count == 0
    if again.advice_count:
        for path in paths[:expected]:
            assert path not in str(again.request["input"][0])


def test_utility_selection_skips_repeats_deferred_and_weak_candidates():
    from app.agents.codex.project_advice import select_advice
    from app.agents.codex.responses_wire import digest

    def row(path, score, deferred=False):
        return dict(
            action={"tool": "read_file", "arguments": {"path": path}},
            origin="project",
            utility_score=score,
            observations=5,
            deferred=deferred,
        )

    top = row("a.py", 0.7)
    weak = row("b.py", 0.25)
    rows = [weak, top, top, row("c.py", 0.5), row("d.py", 0.7, True), row("e.py", 0)]
    assert select_advice(rows, "adaptive", delivered=set()) == [top, rows[3]]
    assert select_advice(rows, "5", delivered={digest(top["action"])}) == [rows[3], weak]
    assert not select_advice([rows[-1]], "adaptive")


def test_cache_namespace_separates_modes(store):
    from app.agents.codex.cache_binding import local_policy

    assert (
        len({host(store, "alpha", top_k=k).sharing()[0] for k in ("1", "3", "5", "adaptive")}) == 4
    )
    with pytest.raises(ValueError, match="INVALID_ADVICE_TOP_K"):
        local_policy("7")


def test_multi_symbol_advice_uses_only_current_local_definitions(store):
    advisor = host(store, "app", top_k="5")
    advisor.tools.contents.update(
        {"other.py": b"def newer(): pass", "ignored.py": b"def hidden(): pass"}
    )
    advisor.begin_turn("inspect")
    for path in advisor.tools.contents:
        read(advisor, path)
    advisor.finish_turn("completed")
    advisor.begin_turn("Compare function oldName and function newer")

    def paths():
        return {r["action"]["arguments"]["path"] for r in advisor.recall()["recommendations"]}

    assert paths() == {"private.py", "other.py"}
    advisor.tools.contents["other.py"] = b"def renamed(): pass"
    assert paths() == {"private.py"}
