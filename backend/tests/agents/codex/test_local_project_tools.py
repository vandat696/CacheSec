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
    allowed = False
    with pytest.raises(ToolFailure, match="AGENT_DENIED"):
        tools.execute("write_file", {"path": "example.py", "content": "denied"})
    with pytest.raises(ToolFailure, match="AGENT_DENIED"):
        tools.execute("read_file", {"path": "example.py"})
