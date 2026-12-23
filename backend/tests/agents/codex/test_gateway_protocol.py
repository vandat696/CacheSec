"""Opt-in integration: real pinned Codex + fixture model, no login/provider/DB.

CACHESEC_TEST_CODEX_PROTOCOL=1 pytest backend/tests/agents/codex/test_gateway_protocol.py
"""

import json
import os
import subprocess
import threading
import time

import pytest

from agenticache.contracts import ToolAction
from agenticache.storage.sqlite_action_experiences import SqliteActionExperienceStore
from app.agents.codex import comparison_host, host, sequence_host
from app.agents.codex.app_server import AppServer, executable
from app.agents.codex.control_tools import EDITABLE, ToolFailure
from app.agents.codex.responses_wire import action_response, canonical, response_sse

pytestmark = pytest.mark.skipif(
    os.environ.get("CACHESEC_TEST_CODEX_PROTOCOL") != "1", reason="opt-in real Codex protocol check"
)


@pytest.mark.parametrize("wire", ["function", "code"])
@pytest.mark.parametrize(
    "local_folder",
    [False, True, "durable-restart", "sequence", "advice-sequence", "range-sequence", "quota"],
)
def test_real_codex_cache_learns_from_prompts_and_continues(
    monkeypatch, tmp_path, wire, local_folder
):
    executions, events, requests = [], [], []
    quota = local_folder == "quota"
    sequence = local_folder in ("sequence", "advice-sequence", "range-sequence", "quota")
    ranged = local_folder == "range-sequence"
    advice = local_folder == "advice-sequence"
    read_path = "example.py" if local_folder else EDITABLE

    class FixtureTools:
        def __init__(self, token, snapshot_id, emit, cancelled):
            self.repository = {"repository_identity": "offline-fixture", "authority_epoch": 1}
            self.snapshot_id = snapshot_id
            self.config = {"test_profile": "fixture-profile-v1", "can_propose": False}
            self.snapshot = {
                "manifest_digest": "fixture-source-digest",
                "files": [{"path": EDITABLE}],
            }
            self.cancelled, self.tool_lock, self.edits = cancelled, threading.Lock(), 0

        def check(self, **kwargs):
            if self.cancelled.is_set():
                raise ToolFailure("INTERRUPTED")

        def execute(self, name, args):
            self.check()
            assert name == "read_file" and args == {"path": EDITABLE}
            executions.append((name, args))
            return {"path": EDITABLE, "content": "fixture-source-bytes"}

    def model(body, headers):
        assert headers.get("Authorization") == "Bearer fixture-only-not-real-api-key"
        request = json.loads(body)
        requests.append(request)
        if quota:
            return 429, b'{"error":{"type":"usage_limit_reached","message":"PRIVATE"}}', None
        inputs = request["input"]
        if sequence:
            last_user = max(i for i, item in enumerate(inputs) if item.get("role") == "user")
            inputs = inputs[last_user:]
        tool_outputs = [
            item
            for item in inputs
            if item.get("type") in {"function_call_output", "custom_tool_call_output"}
        ]
        outputs = [item for item in tool_outputs if "fixture-source-bytes" in str(item)]
        action = None
        if advice and not any("recommendations" in str(item) for item in tool_outputs):
            action = ToolAction("recall_actions", "{}")
        elif not outputs:
            action = ToolAction(
                "read_file",
                canonical(
                    {"path": read_path, **({"start_line": 1, "end_line": 1} if ranged else {})}
                ),
            )
        elif (
            sequence
            and "P2" in str(inputs[0])
            and not any("model-created" in str(item) for item in tool_outputs)
        ):
            action = ToolAction("read_file", canonical({"path": "created.py"}))
        elif local_folder and not any(
            ("saved" if sequence else "draft") in str(item) for item in tool_outputs
        ):
            action = ToolAction(
                "write_file",
                canonical(
                    {
                        "path": "created.py",
                        "content": "model-created"
                        + (" P2" if sequence and "P2" in str(inputs[0]) else ""),
                    }
                ),
            )
        elif local_folder and not any("model-created" in str(item) for item in tool_outputs):
            action = ToolAction("read_file", canonical({"path": "created.py"}))
        if action:
            if wire == "code":
                action = ToolAction(
                    "exec",
                    canonical(
                        {
                            "input": (
                                f"const r = await tools.{action.name}("
                                f"{action.arguments_json}); "
                                + (
                                    "text(JSON.parse(r).content);\n"
                                    if ranged and action.name == "read_file"
                                    else "text(r);\n"
                                )
                            ),
                        }
                    ),
                )
            response = action_response(action)
        else:
            assert "fixture-source-bytes" in str(outputs), (
                "Live tool result must reach next request"
            )
            response = {
                "id": "resp_final",
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "id": "msg_final",
                        "role": "assistant",
                        "content": [{"type": "output_text", "text": "Finished reading."}],
                    }
                ],
                "usage": {"input_tokens": 10, "output_tokens": 2, "total_tokens": 12},
            }
        return 200, response_sse(response), None

    class FixtureServer(AppServer):
        def __init__(self, _private_root, *args, **kwargs):
            # Never contend with or clean the live web host's managed profile/lease.
            private = tmp_path / "codex-runtime"
            private.mkdir(exist_ok=True)
            super().__init__(private, *args, **kwargs)

        def _launch(self):
            from pathlib import Path

            home = Path(self.directory.name)
            (home / "auth.json").write_text(
                json.dumps({"OPENAI_API_KEY": "fixture-only-not-real-api-key"}), encoding="utf-8"
            )
            (home / "config.toml").write_text(
                "model = "
                + json.dumps("gpt-6.1-terra" if wire == "code" else "fixture-model")
                + "\n"
                'model_provider = "cachesec_boundary"\n'
                'web_search = "disabled"\n[model_providers.cachesec_boundary]\n'
                'name = "Fixture"\nwire_api = "responses"\nrequires_openai_auth = true\n'
                "request_max_retries = 0\n"
                "stream_max_retries = 0\nbase_url = " + json.dumps(self.gateway.base_url) + "\n",
                encoding="utf-8",
            )
            work = home / "workspace"
            work.mkdir()
            self.cwd = str(work)
            env = {
                key: value
                for key, value in os.environ.items()
                if not any(marker in key.upper() for marker in ("TOKEN", "API_KEY", "SECRET"))
            }
            env["CODEX_HOME"] = str(home)
            flags = [
                arg
                for flag in (
                    "enable_request_compression",
                    "shell_tool",
                    "hooks",
                    "apps",
                    "plugins",
                )
                for arg in ("--disable", flag)
            ]
            if wire == "code":
                flags.extend(("--enable", "code_mode"))
            else:
                flags.extend(("--disable", "code_mode"))
            self.process = subprocess.Popen(
                [executable(), "app-server", *flags],
                cwd=work,
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                encoding="utf-8",
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            threading.Thread(target=self._read, daemon=True).start()

        def call(self, method, params):
            if method == "model/list":
                return {
                    "data": [
                        {
                            "model": "gpt-6.1-terra" if wire == "code" else "fixture-model",
                            "isDefault": True,
                        }
                    ]
                }
            return super().call(method, params)

    monkeypatch.setattr(host, "ControlTools", FixtureTools)
    monkeypatch.setattr(
        host,
        "create_experience_store",
        lambda *_: SqliteActionExperienceStore(tmp_path / "action-cache.sqlite3"),
    )
    durable = local_folder == "durable-restart"
    binding = None
    if local_folder:
        from app.agents.codex.local_project_tools import LocalProjectTools
        from app.projects.local_project_source import LocalProjectSource

        root = tmp_path / "projects"
        (root / "selected").mkdir(parents=True)
        (root / "selected/example.py").write_bytes(b"fixture-source-bytes")
        monkeypatch.setenv("CACHESEC_PROJECTS_ROOT", str(root))
        binding, _ = LocalProjectSource(root).capture("selected")
        monkeypatch.setattr(
            LocalProjectTools,
            "request",
            lambda _, path: (
                {"repository_identity": "fixture-authority", "authority_epoch": 1}
                if path == "/repository"
                else {"automation": {"can_start": True}}
            ),
        )
        execute = LocalProjectTools.execute

        def read_live(self, name, args):
            result = execute(self, name, args)
            executions.append((name, args))
            return result

        monkeypatch.setattr(LocalProjectTools, "execute", read_live)
    monkeypatch.setattr(host, "uses_chatgpt_login", lambda: True)
    monkeypatch.setattr(host, "OpenAIResponsesUpstream", lambda **kwargs: model)
    monkeypatch.setattr(host, "AppServer", FixtureServer)
    # The same production coordinator/host/gateway is used, not a reimplemented loop.
    monkeypatch.setattr(
        comparison_host.CodexComparisonHost, "emit", lambda _, *event: events.append(event)
    )
    monkeypatch.setattr(
        sequence_host.CodexSequenceHost, "emit", lambda _, *event: events.append(event)
    )
    setup = {
        "token": "fixture-only",
        "snapshot_id": "fixture-snapshot",
        "cache_mode": "compare",
        **({"local_project": binding} if binding else {}),
    }
    if sequence:
        from uuid import uuid4

        setup.update(sequence_id=str(uuid4()), owner="fixture-owner")
    coordinator = (
        sequence_host.CodexSequenceHost if sequence else comparison_host.CodexComparisonHost
    )
    instance = coordinator(setup)
    try:
        for index in range(2):
            prompt = (
                f"P{index + 1}: read and update created.py."
                if sequence
                else "Read the validation file and finish."
            )
            instance.command({"action": "send", "prompt": prompt})
            deadline = time.monotonic() + 15
            while instance.active.is_alive() and time.monotonic() < deadline:
                instance.active.join(timeout=0.2)
            summaries = [data for kind, data in events if kind == "comparison_summary"]
            if quota:
                assert not instance.active.is_alive()
                assert summaries[-1]["status"] == "failed"
                assert instance.blocked
                assert any(
                    kind == "error" and data["code"] == "CODEX_QUOTA_EXCEEDED"
                    for kind, data in events
                )
                assert not executions
                assert "PRIVATE" not in str(events)
                assert (root / "selected/example.py").read_bytes() == b"fixture-source-bytes"
                return
            assert len(summaries) == index + 1 and summaries[-1]["status"] == "completed", {
                "requests": len(requests),
                "executions": len(executions),
                "recent_events": [kind for kind, _ in events[-15:]],
            }
            branches = {branch["branch"]: branch for branch in summaries[-1]["branches"]}
            assert list(branches) == ["off", "verified"]
            if local_folder:
                verified = branches["verified"]
                assert verified["cache_strategy"] == "experience"
                assert instance.host.gateway.cache is None
                assert "no_exact_entry" not in verified["cache_reasons"]
                assert verified["inference_bypassed"] == verified["admitted"] == 0
                assert verified["cache_entries_at_start"] is None
                assert verified["model_requests"] == verified["request_attempts"]
                assert not any(kind == "cache_admission" for kind, _ in events)
                assert not any(
                    kind == "model_request" and data["cache_outcome"] in {"hit", "miss"}
                    for kind, data in events
                )
            if sequence:
                assert summaries[-1]["sequence_initial_conditions_match"] is True
                assert branches["off"]["model_requests"] == (5 if advice else 4)
                if advice:
                    assert branches["verified"]["inference_bypassed"] == 0
                    assert branches["verified"]["model_requests"] == 5
                assert all(branch["test_status"] is None for branch in branches.values())
                assert all(branch["status"] == "completed" for branch in branches.values())
                continue
            steps = 4 if local_folder else 2
            assert branches["off"]["model_requests"] == steps
            assert branches["off"]["inference_bypassed"] == 0
            assert branches["off"]["admitted"] == 0
            assert summaries[-1]["initial_conditions_match"] is True
            exact_bypass = 0 if local_folder else index
            assert branches["verified"]["model_requests"] == steps - exact_bypass
            assert branches["verified"]["inference_bypassed"] == exact_bypass
            assert branches["verified"]["admitted"] == (0 if local_folder or exact_bypass else 1)
            assert branches["verified"]["cached_tools_succeeded"] == exact_bypass
            assert branches["verified"]["cached_tools_failed"] == 0
            if not local_folder:
                assert branches["verified"]["cache_entries_at_start"] == index
            assert all(branch["test_status"] is None for branch in branches.values())
            if durable and index == 0:
                instance.close()
                refreshed, _ = LocalProjectSource(root).capture("selected")
                assert refreshed["snapshot"]["snapshot_id"] != binding["snapshot"]["snapshot_id"]
                setup["local_project"] = refreshed
                setup["snapshot_id"] = refreshed["snapshot"]["snapshot_id"]
                instance = comparison_host.CodexComparisonHost(setup)
        if sequence:
            assert len(set(instance.threads.values())) == 2
            assert len(executions) == 12
            if ranged:
                assert any(
                    kind == "model_source_context"
                    and any(
                        span["path"] == read_path and tuple(span["ranges"]) == ((1, 1),)
                        for span in data["source_spans"]
                    )
                    for kind, data in events
                )
                assert any(
                    "current_source_spans" in str(item) and read_path in str(item)
                    for request in requests
                    for item in request["input"][1:]
                )
                assert any(
                    kind == "action_advice" and data.get("delivery") == "upstream_request"
                    for kind, data in events
                )
            if advice:
                recommendations = [
                    data["recommendations"]
                    for kind, data in events
                    if kind == "action_advice" and data.get("recommendations")
                ]
                assert recommendations, (
                    "Learned advice must travel through the real CLI tool output"
                )
                assert any("evidence_ids" in str(request["input"]) for request in requests)
            for name in ("cache", "no-cache"):
                assert (
                    instance.workspace.root / name / "created.py"
                ).read_text() == "model-created P2"
            assert not (root / "selected/created.py").exists()
            assert len([kind for kind, _ in events if kind == "workspace_saved"]) == 4
            return
        assert len(executions) == (12 if local_folder else 4)
        assert len(requests) == (16 if local_folder else 7)
        if local_folder:
            assert not (root / "selected/created.py").exists()
            assert (root / "selected/example.py").read_bytes() == b"fixture-source-bytes"
            assert len([kind for kind, _ in events if kind == "local_change"]) == 4
        if not local_folder:
            assert any(
                kind == "tool_start" and data["decision_source"] == "cache" for kind, data in events
            )
        else:
            assert any(
                kind == "action_advice" and data.get("delivery") == "upstream_request"
                for kind, data in events
            )
    finally:
        instance.close()
