"""Docker is a stateful command double; no real containers are changed here."""

import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.execution.docker_commands import DockerFailure
from app.execution.workspace import docker_completed_deployment, docker_runtime
from app.execution.workspace.docker_completed_deployment import DockerCompletedDeployment
from app.execution.workspace.docker_runtime import DockerLocalRuntime

IMAGE = "sha256:" + "a" * 64
BASELINE = "sha256:" + "b" * 64


@pytest.fixture
def host(tmp_path, monkeypatch):
    environment = tmp_path / "runtime.env"
    environment.write_text("QUOTATION_REFERENCE_DATE=2026-11-07\n")
    runtime = DockerLocalRuntime(
        tmp_path,
        uuid4(),
        {
            "network": "test-internal",
            "port": 8001,
            "environment_file": str(environment),
            "baseline_image": BASELINE,
        },
    )
    operation = {
        "id": str(uuid4()),
        "worker_id": str(runtime.worker_id),
        "artifact_digest": "sha256:" + "c" * 64,
        "profile_digest": "test-profile",
        "evidence_digest": "test-evidence",
        "approval_id": str(uuid4()),
        "permit_id": str(uuid4()),
    }
    name = runtime.name(operation)
    script = (
        Path(docker_runtime.__file__).with_name("quotation_gateway.py").read_text(encoding="utf-8")
    )
    app = {
        "State": {"Status": "exited", "Running": False},
        "Config": {"Env": ["QUOTATION_REFERENCE_DATE=2026-11-07"]},
    }
    ingress = {
        "Image": IMAGE,
        "Mounts": [],
        "State": {"Status": "exited", "Running": False},
        "Config": {
            "User": "10001:10001",
            "Entrypoint": ["python"],
            "Cmd": ["-c", script],
            "Labels": {
                "cachesec.local-operation": operation["id"],
                "cachesec.local-role": "gateway",
            },
            "Env": ["QUOTATION_GATEWAY_TARGET=" + name],
        },
        "NetworkSettings": {"Networks": {runtime.network: {}}},
        "HostConfig": {
            "ReadonlyRootfs": True,
            "Privileged": False,
            "CapDrop": ["ALL"],
            "SecurityOpt": ["no-new-privileges"],
            "Memory": 512 * 1024**2,
            "NanoCpus": 10**9,
            "PidsLimit": 128,
            "PortBindings": {"8001/tcp": [{"HostIp": "127.0.0.1", "HostPort": "8001"}]},
        },
    }
    baseline = {
        "Image": BASELINE,
        "Mounts": [],
        "State": {"Status": "running", "Running": True},
        "Config": {
            "Labels": {
                "com.docker.compose.project": "cachesec-quotation-dev",
                "com.docker.compose.service": "quotation",
            }
        },
        "HostConfig": {"PortBindings": deepcopy(ingress["HostConfig"]["PortBindings"])},
    }
    containers = {name: app, name + "-gateway": ingress, "test-baseline": baseline}
    receipt = {
        "id": operation["id"],
        "permit": operation,
        "prepared_directory": str(tmp_path / "snapshot-test"),
    }
    receipt_path = tmp_path / ("operation-" + operation["id"].replace("-", "") + ".json")
    receipt_path.write_text(json.dumps(receipt))
    commands = []
    state = SimpleNamespace(
        runtime=runtime,
        operation=operation,
        profile=SimpleNamespace(runtime_image=IMAGE),
        candidate=SimpleNamespace(snapshot=object()),
        containers=containers,
        name=name,
        commands=commands,
        receipt_path=receipt_path,
        extra_artifact=False,
        port_conflict=False,
        internal=True,
        bad_app=False,
        health_calls=[],
    )

    def docker(args):
        commands.append(args)
        if args[:2] == ["network", "inspect"]:
            return json.dumps([{"Internal": state.internal}]).encode()
        if args[0] == "ps":
            if any("compose.project=" in arg for arg in args):
                return b"test-baseline\n" if "test-baseline" in containers else b""
            if any("publish=" in arg for arg in args):
                if state.port_conflict:
                    return b"unrelated-service\n"
                return (
                    b"test-baseline\n"
                    if "test-baseline" in containers
                    else (name + "-gateway\n").encode()
                )
            return (name + ("\nother-app" if state.extra_artifact else "") + "\n").encode()
        if args[0] in {"start", "stop"}:
            running = args[0] == "start"
            containers[args[-1]]["State"].update(
                Running=running, Status="running" if running else "exited"
            )
            return b""
        if args[:2] == ["network", "connect"]:
            ingress["NetworkSettings"]["Networks"]["bridge"] = {}
            return b""
        raise AssertionError(args)

    def verify(*args):
        if state.bad_app:
            raise DockerFailure("TARGET_MISMATCH")

    monkeypatch.setattr(docker_completed_deployment, "docker", docker)
    monkeypatch.setattr(docker_runtime, "docker", docker)
    monkeypatch.setattr(runtime, "inspect", lambda container: deepcopy(containers.get(container)))
    monkeypatch.setattr(runtime, "verify", verify)
    monkeypatch.setattr(runtime, "health", lambda: state.health_calls.append(True))
    return state


def mutations(host):
    return [
        args
        for args in host.commands
        if args[0] in {"start", "stop", "create", "rm", "update"}
        or args[:2] == ["network", "connect"]
    ]


def test_stopped_deployment_with_baseline_port_and_lost_bridge_is_restored_in_order(host):
    result = DockerCompletedDeployment(host.runtime).resume(
        host.operation, host.profile, host.candidate
    )
    assert mutations(host) == [
        ["stop", "--time", "5", "test-baseline"],
        ["start", host.name],
        ["network", "connect", "bridge", host.name + "-gateway"],
        ["start", host.name + "-gateway"],
    ]
    assert result["baseline_stopped"] and result["bridge_restored"]
    assert len(result["started"]) == 2
    assert host.health_calls == [True]


def test_running_deployment_is_verified_without_side_effects(host):
    del host.containers["test-baseline"]
    host.containers[host.name]["State"].update(Running=True, Status="running")
    ingress = host.containers[host.name + "-gateway"]
    ingress["State"].update(Running=True, Status="running")
    ingress["NetworkSettings"]["Networks"]["bridge"] = {}
    result = DockerCompletedDeployment(host.runtime).resume(
        host.operation, host.profile, host.candidate
    )
    assert not mutations(host)
    assert result == {"started": [], "bridge_restored": False, "baseline_stopped": False}


def test_check_only_reports_required_changes_without_stopping_or_starting(host):
    result = DockerCompletedDeployment(host.runtime, check_only=True).resume(
        host.operation, host.profile, host.candidate
    )
    assert result["checked_only"] and result["bridge_missing"] and result["baseline_running"]
    assert not mutations(host)
    assert not host.health_calls


@pytest.mark.parametrize(
    "fault",
    [
        "source_or_mount",
        "environment",
        "baseline_image",
        "baseline_mount",
        "baseline_port",
        "gateway_script",
        "gateway_extra_network",
        "gateway_missing",
        "app_missing",
        "receipt",
        "worker",
        "duplicate",
        "port_conflict",
        "non_internal_network",
    ],
)
def test_every_preflight_failure_blocks_all_host_mutations(host, fault):
    app, gateway, baseline = (
        host.containers[key] for key in (host.name, host.name + "-gateway", "test-baseline")
    )
    if fault == "source_or_mount":
        host.bad_app = True
    elif fault == "environment":
        app["Config"]["Env"] = ["QUOTATION_REFERENCE_DATE=wrong"]
    elif fault == "baseline_image":
        baseline["Image"] = IMAGE
    elif fault == "baseline_mount":
        baseline["Mounts"] = [{}]
    elif fault == "baseline_port":
        baseline["HostConfig"]["PortBindings"] = {}
    elif fault == "gateway_script":
        gateway["Config"]["Cmd"] = ["-c", "untrusted"]
    elif fault == "gateway_extra_network":
        gateway["NetworkSettings"]["Networks"]["other-network"] = {}
    elif fault == "gateway_missing":
        del host.containers[host.name + "-gateway"]
    elif fault == "app_missing":
        del host.containers[host.name]
    elif fault == "receipt":
        receipt = json.loads(host.receipt_path.read_text())
        receipt["permit"]["permit_id"] = str(uuid4())
        host.receipt_path.write_text(json.dumps(receipt))
    elif fault == "worker":
        host.operation["worker_id"] = str(uuid4())
    elif fault == "duplicate":
        host.extra_artifact = True
    elif fault == "port_conflict":
        host.port_conflict = True
    elif fault == "non_internal_network":
        host.internal = False
    with pytest.raises(DockerFailure):
        DockerCompletedDeployment(host.runtime).resume(host.operation, host.profile, host.candidate)
    assert not mutations(host)


def test_detached_bridge_is_repairable_only_in_explicit_recovery_preflight(host):
    with pytest.raises(DockerFailure, match="TARGET_MISMATCH"):
        host.runtime.verify_ingress(host.operation, host.profile)
    host.runtime.verify_ingress(host.operation, host.profile, allow_detached_bridge=True)
