import io
import json
import threading
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.agents.codex.control_tools import ToolFailure
from app.agents.codex.local_project_tools import LocalProjectTools
from app.agents.codex.sequence_project_tools import SequenceProjectTools
from app.projects.local_project_source import LocalProjectSource
from app.projects.local_sequence_workspace import LocalSequenceWorkspace
from app.projects.snapshot_models import SourceChanged


@pytest.fixture
def sequence(tmp_path, monkeypatch):
    root = tmp_path / "projects"
    (root / "example").mkdir(parents=True)
    monkeypatch.setenv("CACHESEC_PROJECTS_ROOT", str(root))
    source = LocalProjectSource(root)
    binding, _ = source.capture("example")

    def control(self, path):
        return (
            {"repository_identity": "authority", "authority_epoch": 1}
            if path == "/repository"
            else {"automation": {"can_start": True}}
        )

    monkeypatch.setattr(LocalProjectTools, "request", control)
    workspace = LocalSequenceWorkspace.create(source, binding, str(uuid4()), "owner-a")
    return source, binding, workspace


def test_empty_start_has_two_identical_isolated_copies_and_no_extra_source_tree(sequence):
    source, baseline, workspace = sequence
    assert workspace.binding("off")["snapshot"] == workspace.binding("verified")["snapshot"]
    assert workspace.binding("off")["snapshot"]["files"] == []
    assert (workspace.root / "no-cache").is_dir()
    assert (workspace.root / "cache").is_dir()
    assert not (source.root / "example/source").exists()
    assert source.verify("example", baseline) == {}


def test_two_steps_keep_own_files_and_publish_ack_before_reading_metadata(sequence):
    source, baseline, workspace = sequence
    events = []
    off = SequenceProjectTools(
        "fixture", workspace, "off", lambda *e: events.append(e), threading.Event()
    )
    cache = SequenceProjectTools(
        "fixture", workspace, "verified", lambda *e: events.append(e), threading.Event()
    )
    for tool, content in ((off, "off P1\n"), (cache, "cache P1\n")):
        assert (
            tool.execute("write_file", {"path": "src/main.py", "content": content})["status"]
            == "saved"
        )
    assert off.execute("read_file", {"path": "src/main.py"})["content"] == "off P1\n"
    assert cache.execute("read_file", {"path": "src/main.py"})["content"] == "cache P1\n"
    off.execute("write_file", {"path": "src/main.py", "content": "off P1 + P2\n"})
    cache.execute("write_file", {"path": "src/main.py", "content": "cache P1 + P2\n"})
    assert (workspace.root / "no-cache/src/main.py").read_text() == "off P1 + P2\n"
    assert (workspace.root / "cache/src/main.py").read_text() == "cache P1 + P2\n"
    assert source.verify("example", baseline) == {}
    loaded = LocalSequenceWorkspace.load(source, "example", workspace.id, "owner-a")
    assert (
        loaded.binding("off")["snapshot"]["manifest_digest"]
        != loaded.binding("verified")["snapshot"]["manifest_digest"]
    )
    assert len([e for e in events if e[0] == "workspace_saved"]) == 4
    with pytest.raises(ToolFailure, match="READ_BEFORE_EDIT_REQUIRED"):
        off.execute("write_file", {"path": "src/main.py", "content": "unread edit"})
    for path in ("../cache/main.py", ".cachesec/sequence.json", "secrets/key.py"):
        with pytest.raises((ValueError, ToolFailure)):
            off.execute("write_file", {"path": path, "content": "escape"})


def test_empty_listing_exposes_real_branch_write_without_widening_scope(sequence):
    source, baseline, workspace = sequence
    for branch, directory in (("off", "no-cache"), ("verified", "cache")):
        events = []
        tools = SequenceProjectTools(
            "fixture", workspace, branch, lambda *event: events.append(event), threading.Event()
        )
        listing = tools.execute("list_files", {})
        assert listing["files"] == []
        assert listing["write_mode"] == "persistent-branch"
        assert listing["write_tool"] == "write_file"
        result = tools.execute(
            listing["write_tool"], {"path": "taskboard/cli.py", "content": "print('tasks')\n"}
        )
        assert result["status"] == "saved"
        assert (workspace.root / directory / "taskboard/cli.py").read_text() == "print('tasks')\n"
        assert events[-1][0] == "workspace_saved"
        assert tools.execute("list_files", {})["files"][0]["path"] == "taskboard/cli.py"
    assert source.verify("example", baseline) == {}


def test_metadata_is_owner_scoped_and_a_new_sequence_preserves_old_files(sequence):
    source, baseline, workspace = sequence
    tool = SequenceProjectTools("fixture", workspace, "off", lambda *_: None, threading.Event())
    tool.execute("write_file", {"path": "main.py", "content": "keep"})
    with pytest.raises(ValueError):
        LocalSequenceWorkspace.load(source, "example", workspace.id, "other-owner")
    fresh = LocalSequenceWorkspace.create(source, baseline, str(uuid4()), "owner-a")
    assert fresh.binding("off")["snapshot"]["files"] == []
    assert (workspace.root / "no-cache/main.py").read_text() == "keep"
    with pytest.raises(SourceChanged):
        fresh.branch_source("off").verify("example", workspace.binding("off"))


def test_external_branch_edit_and_baseline_edit_block_reuse(sequence):
    source, baseline, workspace = sequence
    tools = SequenceProjectTools("fixture", workspace, "off", lambda *_: None, threading.Event())
    tools.execute("write_file", {"path": "main.py", "content": "known"})
    (workspace.root / "no-cache/main.py").write_text("external", encoding="utf-8")
    with pytest.raises(ToolFailure, match="STALE_SNAPSHOT"):
        tools.execute("list_files", {})
    assert workspace.binding("verified")["snapshot"]["files"] == []
    (source.root / "example/new.py").write_text("baseline changed", encoding="utf-8")
    with pytest.raises(SourceChanged):
        workspace.verify_baseline()


def test_existing_source_is_copied_as_exact_bytes_and_remains_untouched(tmp_path):
    root = tmp_path / "repos"
    folder = root / "demo"
    folder.mkdir(parents=True)
    raw = b"\xef\xbb\xbfvalue = 1\r\n"
    (folder / "main.py").write_bytes(raw)
    source = LocalProjectSource(root)
    baseline, _ = source.capture("demo")
    workspace = LocalSequenceWorkspace.create(source, baseline, str(uuid4()), "owner")
    assert (workspace.root / "no-cache/main.py").read_bytes() == raw
    assert (workspace.root / "cache/main.py").read_bytes() == raw
    assert source.verify("demo", baseline)["main.py"] == raw


def test_metadata_failure_never_claims_saved_or_repeats_unknown_write(sequence, monkeypatch):
    _, _, workspace = sequence
    events = []
    tools = SequenceProjectTools(
        "fixture", workspace, "off", lambda *event: events.append(event), threading.Event()
    )

    def lost_ack(*_):
        raise OSError("metadata disk failure")

    monkeypatch.setattr(workspace, "update", lost_ack)
    with pytest.raises(ToolFailure, match="PROJECT_WRITE_UNKNOWN"):
        tools.execute("write_file", {"path": "main.py", "content": "saved bytes"})
    assert (workspace.root / "no-cache/main.py").read_text() == "saved bytes"
    assert not events
    with pytest.raises(ToolFailure, match="STALE_SNAPSHOT"):
        tools.execute("write_file", {"path": "main.py", "content": "retry"})
    assert (workspace.root / "no-cache/main.py").read_text() == "saved bytes"


def test_sequence_cli_reads_only_owned_current_binding(sequence, monkeypatch, capsys):
    from app.projects import local_project_cli

    _, _, workspace = sequence
    tools = SequenceProjectTools("fixture", workspace, "off", lambda *_: None, threading.Event())
    tools.execute("write_file", {"path": "main.py", "content": "branch bytes"})
    base = {
        "action": "sequence_snapshot",
        "project_id": "example",
        "sequence_id": workspace.id,
        "branch": "off",
        "owner": "owner-a",
    }

    def request(body):
        monkeypatch.setattr(
            local_project_cli.sys,
            "stdin",
            SimpleNamespace(buffer=io.BytesIO(json.dumps(body).encode())),
        )
        local_project_cli.main()
        return json.loads(capsys.readouterr().out)

    binding = request(base)["data"]
    assert binding["sequence"] == {"id": workspace.id, "branch": "off"}
    assert request({**base, "owner": "other"}) == {"error": "PROJECT_SEQUENCE_UNAVAILABLE"}
    assert request({**base, "branch": "../cache"}) == {"error": "PROJECT_SEQUENCE_UNAVAILABLE"}
    read = {
        **base,
        "action": "sequence_read",
        "snapshot_id": binding["snapshot"]["snapshot_id"],
        "file_id": binding["snapshot"]["files"][0]["file_id"],
    }
    assert request(read)["data"]["content"] == "YnJhbmNoIGJ5dGVz"
    assert request({**read, "snapshot_id": str(uuid4())}) == {"error": "PROJECT_SOURCE_CHANGED"}
