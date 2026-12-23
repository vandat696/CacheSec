"""Existing launcher module names continue to dispatch without starting a real host."""

import runpy
from pathlib import Path
from unittest.mock import Mock

import pytest


@pytest.mark.parametrize(
    "entrypoint,implementation",
    [
        ("app.codex_agent.host", "app.agents.codex.host"),
        ("app.testing.test_worker", "app.execution.test_worker"),
    ],
)
def test_existing_host_entrypoints_dispatch_the_implementation(
    monkeypatch, entrypoint, implementation
):
    import importlib

    target = importlib.import_module(implementation)
    main = Mock()
    monkeypatch.setattr(target, "main", main)
    # pytest's assertion-rewriting loader does not implement runpy's get_code.
    spec = importlib.util.find_spec(entrypoint)
    assert spec is not None and spec.origin is not None
    runpy.run_path(spec.origin, run_name="__main__")
    main.assert_called_once_with()


def test_codex_host_keeps_the_frontend_private_root_after_package_move(monkeypatch):
    from app.agents.codex import host

    server = Mock()
    monkeypatch.setattr(host, "AppServer", server)
    tools = Mock(local_project=False, sequence_workspace=False, snapshot={"files": []})
    monkeypatch.setattr(host, "ControlTools", Mock(return_value=tools))
    monkeypatch.setattr(host.CodexHost, "cache_namespace", lambda self: "fixture")
    gateway = Mock()
    monkeypatch.setattr(host, "ModelGateway", gateway)
    monkeypatch.setattr(host.CodexHost, "initialize", lambda self: None)
    monkeypatch.setattr(host.threading.Thread, "start", lambda self: None)
    monkeypatch.setattr(Path, "mkdir", lambda *args, **kwargs: None)
    host.CodexHost({"token": "test-only", "snapshot_id": "test-only"})
    assert isinstance(gateway.call_args.kwargs["cache"], host.MemoryActionDecisionStore)
    backend = Path(__file__).resolve().parents[2]
    assert server.call_args.args[0] == backend / ".local/codex-agent"
