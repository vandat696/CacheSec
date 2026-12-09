from types import SimpleNamespace

from app.agents.codex.cache_binding import dependencies, namespace


def tools():
    return SimpleNamespace(
        local_project=True,
        repository={"repo_id": "repo-a", "authority_epoch": 1},
        snapshot={
            "snapshot_id": "uuid-a",
            "manifest_digest": "source-a",
            "source_profile_digest": "profile-a",
        },
        config={"tool_policy": "v1"},
        staged={},
    )


def scope(value):
    return namespace({"token": "fixture"}, value, "instructions", [], "pinned-cli")


def test_local_namespace_survives_source_revisions_but_not_policy_or_authority():
    value = tools()
    original = scope(value)
    value.snapshot["snapshot_id"] = "uuid-b"
    assert scope(value) == original
    value.snapshot["manifest_digest"] = "source-b"
    assert scope(value) == original
    for target, key in [
        (value.snapshot, "source_profile_digest"),
        (value.repository, "repo_id"),
        (value.repository, "authority_epoch"),
        (value.config, "tool_policy"),
    ]:
        before = target[key]
        target[key] = "changed"
        assert scope(value) != original
        target[key] = before


def test_sequence_namespace_uses_verified_baseline_profile_not_generated_file_list():
    value = tools()
    value.sequence_workspace = True
    value.workspace = SimpleNamespace(baseline={"snapshot": {"source_profile_digest": "base"}})
    original = scope(value)
    value.snapshot["source_profile_digest"] = "new-branch-files"
    value.snapshot["manifest_digest"] = "new-content"
    assert scope(value) == original
    value.workspace.baseline["snapshot"]["source_profile_digest"] = "different-policy"
    assert scope(value) != original


def test_dependency_fingerprint_includes_actual_draft_state():
    value = tools()
    before = dependencies(value)
    value.staged["a.py"] = b"changed source"
    assert dependencies(value) != before
