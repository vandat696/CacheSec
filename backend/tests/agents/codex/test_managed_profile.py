import pytest

from app.agents.codex.managed_profile import ManagedCodexProfile


def test_profile_path_is_stable_but_auth_and_generated_content_are_transient(tmp_path):
    key = "a" * 64
    first = ManagedCodexProfile(tmp_path, key)
    path = first.path
    (path / "auth.json").write_text("fixture-not-a-credential")
    (path / "generated").mkdir()
    (path / "generated/state.json").write_text("fixture generated content")
    first.cleanup()
    assert not path.exists()
    second = ManagedCodexProfile(tmp_path, key)
    try:
        assert second.path == path
        assert not (path / "auth.json").exists()
    finally:
        second.cleanup()


def test_profile_lease_blocks_a_second_host_and_unmarked_directories_are_preserved(tmp_path):
    key = "b" * 64
    first = ManagedCodexProfile(tmp_path, key)
    try:
        with pytest.raises(OSError):
            ManagedCodexProfile(tmp_path, key)
        with pytest.raises(OSError):
            ManagedCodexProfile(tmp_path, "d" * 64)
    finally:
        first.cleanup()
    path = tmp_path / "managed-profiles" / key
    path.mkdir()
    (path / "keep.txt").write_text("not owned")
    with pytest.raises(ValueError, match="CODEX_PROFILE_UNOWNED"):
        ManagedCodexProfile(tmp_path, key)
    assert (path / "keep.txt").read_text() == "not owned"


def test_abandoned_marked_profile_is_recovered_only_after_exclusive_lease(tmp_path):
    first = ManagedCodexProfile(tmp_path, "c" * 64)
    (first.path / "auth.json").write_text("stale fixture")
    first.stream.close()  # Simulate process death; no recursive user-data cleanup.
    second = ManagedCodexProfile(tmp_path, "c" * 64)
    try:
        assert not (second.path / "auth.json").exists()
    finally:
        second.cleanup()


def test_profile_key_cannot_select_an_arbitrary_directory(tmp_path):
    with pytest.raises(ValueError, match="INVALID_CODEX_PROFILE"):
        ManagedCodexProfile(tmp_path, "../outside")
