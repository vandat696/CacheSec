"""Trusted host recovery of existing app/ingress containers after Docker restarts."""

import json
from pathlib import Path
from uuid import UUID

from dotenv import dotenv_values

from app.artifacts.metadata_encoding import metadata_digest
from app.execution.docker_commands import DockerFailure, docker
from app.execution.workspace.docker_runtime import DockerLocalRuntime, runtime_configuration
from app.projects.filesystem_snapshot_workspace import PreparedSnapshot


class DockerCompletedDeployment:
    def __init__(self, runtime: DockerLocalRuntime, *, check_only: bool = False):
        self.runtime, self.check_only = runtime, check_only

    def configuration_digest(self, profile):
        return metadata_digest(runtime_configuration(self.runtime.configuration, profile))

    def resume(self, operation, profile, candidate):
        runtime = self.runtime
        name = runtime.name(operation)
        if operation["worker_id"] != str(runtime.worker_id):
            raise DockerFailure("TARGET_MISMATCH")
        receipt = json.loads(
            (runtime.root / ("operation-" + UUID(operation["id"]).hex + ".json")).read_text(
                encoding="utf-8"
            )
        )
        if receipt["id"] != operation["id"] or any(
            receipt["permit"][key] != operation[key]
            for key in (
                "artifact_digest",
                "profile_digest",
                "evidence_digest",
                "approval_id",
                "permit_id",
            )
        ):
            raise DockerFailure("TARGET_MISMATCH")
        prepared = PreparedSnapshot(Path(receipt["prepared_directory"]), candidate.snapshot)
        app = runtime.inspect(name)
        if app is None:
            raise DockerFailure("REGISTERED_RUNTIME_MISSING")
        runtime.verify(app, operation, profile, prepared)
        # Only the known lost default-bridge attachment may be repaired. Every
        # other ingress field must already match before any stop/connect/start.
        runtime.verify_ingress(operation, profile, allow_detached_bridge=True)
        ingress = runtime.inspect(name + "-gateway")
        for info in (app, ingress):
            if info["State"]["Status"] not in {"running", "exited", "created"}:
                raise DockerFailure("TARGET_MISMATCH")
        network = json.loads(docker(["network", "inspect", runtime.network]))[0]
        if not network["Internal"]:
            raise DockerFailure("TARGET_MISMATCH")
        environment = dict(item.split("=", 1) for item in app["Config"]["Env"])
        if any(
            environment.get(key) != value
            for key, value in dotenv_values(runtime.configuration["environment_file"]).items()
        ):
            raise DockerFailure("TARGET_MISMATCH")
        names = (
            docker(
                [
                    "ps",
                    "-a",
                    "--filter",
                    "label=cachesec.local-target=quotations",
                    "--filter",
                    "label=cachesec.local-artifact=" + operation["artifact_digest"],
                    "--format",
                    "{{.Names}}",
                ]
            )
            .decode("ascii")
            .splitlines()
        )
        if names != [name]:
            raise DockerFailure("REGISTERED_RUNTIME_AMBIGUOUS")
        baseline = runtime.previous({"version": 0}, profile)
        baseline_info = runtime.inspect(baseline) if baseline else None
        if baseline_info and (
            baseline_info["Config"]["Labels"].get("com.docker.compose.project")
            != "cachesec-quotation-dev"
            or baseline_info["Config"]["Labels"].get("com.docker.compose.service") != "quotation"
            or baseline_info["HostConfig"]["PortBindings"]
            != {"8001/tcp": [{"HostIp": "127.0.0.1", "HostPort": str(runtime.port)}]}
        ):
            raise DockerFailure("TARGET_MISMATCH")
        owners = (
            docker(["ps", "--filter", "publish=" + str(runtime.port), "--format", "{{.Names}}"])
            .decode("ascii")
            .splitlines()
        )
        if set(owners) - {name + "-gateway", baseline}:
            raise DockerFailure("RUNTIME_PORT_CONFLICT")
        if self.check_only:
            return {
                "checked_only": True,
                "app_stopped": not app["State"]["Running"],
                "gateway_stopped": not ingress["State"]["Running"],
                "bridge_missing": "bridge" not in ingress["NetworkSettings"]["Networks"],
                "baseline_running": bool(baseline_info and baseline_info["State"]["Running"]),
            }
        changes = {"started": [], "bridge_restored": False, "baseline_stopped": False}
        if baseline_info and baseline_info["State"]["Running"]:
            docker(["stop", "--time", "5", baseline])
            changes["baseline_stopped"] = True
        if not app["State"]["Running"]:
            docker(["start", name])
            changes["started"].append(name)
        if "bridge" not in ingress["NetworkSettings"]["Networks"]:
            docker(["network", "connect", "bridge", name + "-gateway"])
            changes["bridge_restored"] = True
        if not ingress["State"]["Running"]:
            docker(["start", name + "-gateway"])
            changes["started"].append(name + "-gateway")
        runtime.verify(runtime.inspect(name), operation, profile, prepared)
        runtime.verify_ingress(operation, profile)
        if not all(runtime.inspect(n)["State"]["Running"] for n in (name, name + "-gateway")):
            raise DockerFailure("RUNTIME_UNAVAILABLE")
        runtime.health()
        return changes
