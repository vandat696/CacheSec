"""Local launcher composition for resuming the exact completed deployment."""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))


def ensure_runtime(root: Path, *, check_only: bool = False) -> dict:
    from uuid import UUID

    from app.artifacts.filesystem_blob_store import FileSystemBlobStore
    from app.change_workflow.postgres_workflow_transactions import PostgresWorkflowTransactions
    from app.change_workflow.proposal_service import ProposalService
    from app.change_workflow.test_profiles import load_test_profile
    from app.control.control_settings import Settings
    from app.control.control_snapshots import create_repository_snapshot_service
    from app.execution.workspace.docker_completed_deployment import DockerCompletedDeployment
    from app.execution.workspace.docker_runtime import DockerLocalRuntime
    from app.projects.repository_configuration import load_repository_binding
    from app.shared.postgres_connection import PostgresDatabase
    from app.workspace_runtime.completed_deployment_recovery import CompletedDeploymentRecovery
    from app.workspace_runtime.source_operations import SourceOperationsService

    local = root / "backend/.local"
    worker = json.loads((local / "config/worker/worker.json").read_text(encoding="utf-8"))
    if not worker.get("runtime"):
        return {"state": "baseline"}
    configuration = Settings(
        _env_file=root / "backend/.env",
        control_repository_config=local / "config/repository/host.json",
        control_artifact_root=local / "control-store",
    )
    binding = load_repository_binding(configuration.control_repository_config)
    if (
        binding.root != Path(worker["source_root"])
        or binding.source_prefix != worker.get("source_prefix", "")
    ):
        raise ValueError("Local repository root mismatch")
    database = PostgresDatabase(
        configuration.database_url,
        connect_timeout_seconds=configuration.database_connect_timeout_seconds,
        statement_timeout_ms=configuration.database_statement_timeout_ms,
    )
    proposals = ProposalService(
        PostgresWorkflowTransactions(database),
        create_repository_snapshot_service(configuration, (binding,)),
        FileSystemBlobStore(configuration.control_artifact_root),
        load_test_profile(local / "config/worker/test-profile.json"),
    )
    runtime = DockerLocalRuntime(
        Path(worker["workspace_root"]), UUID(worker["worker_id"]), worker["runtime"]
    )
    token = dotenv_values(local / "config/control/access.env")["CONTROL_REPOSITORY_READ_TOKEN"]
    return CompletedDeploymentRecovery(
        SourceOperationsService(proposals, binding.profile.scope),
        DockerCompletedDeployment(runtime, check_only=check_only),
    ).recover(token)


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Verify and report without host changes"
    )
    args = parser.parse_args()
    try:
        result = ensure_runtime(ROOT, check_only=args.check)
        if args.check:
            print(json.dumps(result))
            return 0
        report = ROOT / "backend/.local/launcher/runtime-startup.json"
        temporary = report.with_suffix(".tmp")
        temporary.write_text(
            json.dumps({"checked_at": datetime.now(timezone.utc).isoformat(), **result}) + "\n",
            encoding="utf-8",
        )
        temporary.replace(report)
        print(result["state"])
        return 0
    except Exception as error:
        from app.change_workflow.workflow_repository import WorkflowError
        from app.execution.docker_commands import DockerFailure

        reason = (
            error.code
            if isinstance(error, WorkflowError)
            else error.reason
            if isinstance(error, DockerFailure)
            else type(error).__name__
        )
        print("Local runtime recovery blocked: " + reason, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
