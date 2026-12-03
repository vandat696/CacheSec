"""Control transport doubles: scope, freshness and allowed effects, no model calls."""

import base64
import copy
import hashlib
import threading
from uuid import uuid4

import pytest

from app.agents.codex.control_tools import EDITABLE, ControlTools, ToolFailure


class FixtureTools(ControlTools):
    def __init__(self):
        self.source = b"def validate():\n    return False\n"
        self.sid, self.fid = str(uuid4()), str(uuid4())
        self.authority = {"repository_identity": "fixture", "authority_epoch": 1}
        self.manifest = "sha256:" + "a" * 64
        self.allowed = True
        self.corrupt = False
        self.after_read = None
        self.requests = []
        self.events = []
        super().__init__(
            "private-test-token", self.sid, lambda *v: self.events.append(v), threading.Event()
        )

    def request(self, path, body=None, *, post=False):
        self.requests.append((path, copy.deepcopy(body)))
        if path == "/repository":
            return dict(self.authority)
        if path == "/agent/config":
            return {"automation": {"can_start": self.allowed}}
        if path == "/changes/config":
            return {"can_propose": True, "can_test": True}
        if "/files/" in path:
            value = self.source + (b"tampered" if self.corrupt else b"")
            if self.after_read:
                self.after_read()
            return {"content": base64.b64encode(value).decode()}
        if path.startswith("/repository/snapshots"):
            return {
                "snapshot_id": self.sid,
                "repository_identity": "fixture",
                "manifest_digest": self.manifest,
                "files": [
                    {
                        "file_id": self.fid,
                        "path": EDITABLE,
                        "byte_size": len(self.source),
                        "digest": "sha256:" + hashlib.sha256(self.source).hexdigest(),
                    }
                ],
            }
        if path == "/changes/proposals" or path.endswith("/revisions"):
            return {
                "proposal_id": str(uuid4()),
                "revision": 1,
                "artifact_digest": "sha256:" + "b" * 64,
                "diff": "a diff",
                "content": body["content"],
            }
        if path.endswith("/tests"):
            return {
                "job_id": str(uuid4()),
                "status": "passed",
                "result": {"checks": [{"passed": True}]},
            }
        raise AssertionError(path)


def test_agent_reads_only_authorized_snapshot_paths():
    tools = FixtureTools()
    assert tools.execute("read_file", {"path": EDITABLE})["content"] == tools.source.decode()
    with pytest.raises(ToolFailure, match="PATH_DENIED"):
        tools.execute("read_file", {"path": "../../.env"})


@pytest.mark.parametrize(
    "change,code",
    [
        (lambda t: setattr(t, "allowed", False), "AGENT_DENIED"),
        (lambda t: t.authority.update(authority_epoch=2), "AUTHORITY_CHANGED"),
        (lambda t: setattr(t, "manifest", "changed"), "STALE_SNAPSHOT"),
        (lambda t: setattr(t, "corrupt", True), "SOURCE_INTEGRITY"),
        (lambda t: t.cancelled.set(), "INTERRUPTED"),
    ],
)
def test_changes_block_source_disclosure(change, code):
    tools = FixtureTools()
    change(tools)
    with pytest.raises(ToolFailure, match=code):
        tools.execute("read_file", {"path": EDITABLE})


def test_revocation_between_read_and_result_does_not_return_source():
    tools = FixtureTools()
    tools.after_read = lambda: setattr(tools, "allowed", False)
    with pytest.raises(ToolFailure, match="AGENT_DENIED"):
        tools.execute("read_file", {"path": EDITABLE})


def test_proposal_and_test_use_backend_without_source_write_or_deployment():
    tools = FixtureTools()
    proposal = tools.execute("propose_change", {"content": "new source"})
    assert proposal["artifact_digest"]
    assert tools.execute("read_file", {"path": EDITABLE})["content"] == "new source"
    assert tools.execute("run_tests", {})["status"] == "passed"
    assert not any("workspace/" in path for path, _ in tools.requests)
    with pytest.raises(ToolFailure, match="TOOL_OR_ARGUMENTS_DENIED"):
        tools.execute("activate", {})


def test_three_revision_limit_is_enforced_by_host_tools():
    tools = FixtureTools()
    for _ in range(3):
        tools.execute("propose_change", {"content": "new"})
    with pytest.raises(ToolFailure, match="REVISION_LIMIT"):
        tools.execute("propose_change", {"content": "fourth"})
