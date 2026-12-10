import threading

import pytest

from app.agents.codex.control_tools import ToolFailure
from app.agents.codex.host import CodexHost
from app.agents.codex.local_project_tools import LocalProjectTools
from app.projects.local_project_source import LocalProjectSource


def test_agent_reads_and_stages_isolated_edits_with_current_authority(tmp_path, monkeypatch):
    root = tmp_path / "projects"
    (root / "demo").mkdir(parents=True)
    (root / "demo/example.py").write_bytes(b"value = 42\n")
    monkeypatch.setenv("CACHESEC_PROJECTS_ROOT", str(root))
    binding, _ = LocalProjectSource(root).capture("demo")
    allowed = True

    def control(_self, path):
        if path == "/repository":
            return {"repository_identity": "control-authority", "authority_epoch": 1}
        assert path == "/agent/config"
        return {"automation": {"can_start": allowed}}

    monkeypatch.setattr(LocalProjectTools, "request", control)
    events = []
    tools = LocalProjectTools(
        "fixture", binding, lambda *event: events.append(event), threading.Event()
    )
    other = LocalProjectTools("fixture", binding, lambda *_: None, threading.Event())
    with pytest.raises(ToolFailure, match="READ_BEFORE_EDIT_REQUIRED"):
        tools.execute("write_file", {"path": "example.py", "content": "new"})
    assert tools.execute("read_file", {"path": "example.py"})["content"] == "value = 42\n"
    assert (
        tools.execute("write_file", {"path": "example.py", "content": "value = 43\n"})["status"]
        == "draft"
    )
    tools.execute("write_file", {"path": "added.py", "content": "created = True\n"})
    for path in ("example.py", "added.py"):
        with pytest.raises(ToolFailure, match="READ_BEFORE_EDIT_REQUIRED"):
            tools.execute("write_file", {"path": path, "content": "blind replacement"})
    assert tools.execute("read_file", {"path": "example.py"})["content"] == "value = 43\n"
    assert other.execute("read_file", {"path": "example.py"})["content"] == "value = 42\n"
    assert not (root / "demo/added.py").exists()
    assert (root / "demo/example.py").read_bytes() == b"value = 42\n"
    assert events[-1][0] == "local_change"
    with pytest.raises(ToolFailure, match="PATH_DENIED"):
        tools.execute("read_file", {"path": "../other/example.py"})
    for name in ("propose_change", "run_tests", "approve", "activate"):
        with pytest.raises(ToolFailure, match="PROJECT_TOOL_UNAVAILABLE"):
            tools.execute(name, {})
    host = CodexHost.__new__(CodexHost)
    host.tools = tools
    assert {tool["name"] for tool in host.tool_specifications()} == {
        "recall_actions",
        "read_file",
        "search_source",
        "list_files",
        "write_file",
    }
    assert "quotation_validation.py" not in host.instructions()
    # A range is useful for inspection but cannot authorize a blind whole-file rewrite.
    (root / "demo/example.py").write_bytes(b"one\ntwo\nthree\n")
    fresh, _ = LocalProjectSource(root).capture("demo")
    partial = LocalProjectTools("fixture", fresh, lambda *_: None, threading.Event())
    first = partial.execute("read_file", {"path": "example.py", "start_line": 1, "end_line": 1})
    assert first["content"] == "one\n" and first["read_receipt"]["end_line"] == 1
    with pytest.raises(ToolFailure, match="READ_BEFORE_EDIT_REQUIRED"):
        partial.execute("write_file", {"path": "example.py", "content": "replacement"})
    partial.execute("read_file", {"path": "example.py", "start_line": 2, "end_line": 3})
    assert (
        partial.execute("write_file", {"path": "example.py", "content": "replacement"})["status"]
        == "draft"
    )
    partial.execute("read_file", {"path": "example.py", "start_line": 1, "end_line": 1})
    assert partial.read_coverage["example.py"][1] == ((1, 1),)  # Old version's ranges are gone.
    allowed = False
    with pytest.raises(ToolFailure, match="AGENT_DENIED"):
        tools.execute("write_file", {"path": "example.py", "content": "denied"})
    with pytest.raises(ToolFailure, match="AGENT_DENIED"):
        tools.execute("read_file", {"path": "example.py"})
