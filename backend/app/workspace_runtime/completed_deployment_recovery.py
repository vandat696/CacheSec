"""Resume one completed deployment, never dispatch a candidate or reuse an approval."""

import re
from typing import Protocol
from uuid import UUID

from app.change_workflow.test_profiles import TechnicalTestProfile
from app.change_workflow.workflow_repository import WorkflowError
from app.identity.control_authority import ControlCapability as Cap
from app.projects.snapshot_bundles import SnapshotBundle
from app.workspace_runtime.runtime_service import LocalRuntimeService
from app.workspace_runtime.source_operations import TARGET_ID, SourceOperationsService


class CompletedDeploymentHost(Protocol):
    def configuration_digest(self, profile: TechnicalTestProfile) -> str: ...

    def resume(
        self, operation: dict, profile: TechnicalTestProfile, candidate: SnapshotBundle
    ) -> dict: ...


class CompletedDeploymentRecovery:
    def __init__(self, operations: SourceOperationsService, host: CompletedDeploymentHost):
        self.operations, self.host = operations, host
        self.proposals = operations.proposals

    def recover(self, token: str) -> dict:
        # The same authority lock used by approve/activate/permit remains held through
        # host verification and restart. No target, operation or approval is written.
        with self.proposals.transactions.open() as session:
            caller, repository = self.proposals.authorize(session, token, Cap.DEPLOYMENT_READ)
            scope = self.operations.scope
            if caller.scope != scope:
                raise WorkflowError("RECOVERY_SCOPE_MISMATCH", 403)
            target = self.operations.resource(session, scope, TARGET_ID, "target")
            if target.get("pending_id") or type(target["version"]) is not int:
                raise WorkflowError("RUNTIME_TARGET_PENDING_OR_UNCONFIGURED")
            if target["version"] == 0:
                if target.get("active_artifact") or target.get("container_name"):
                    raise WorkflowError("RECOVERY_TARGET_MISMATCH")
                return {"state": "baseline"}
            self.proposals.authorizer.require(
                session.snapshot.authority,
                caller,
                scope,
                frozenset({Cap.REPOSITORY_READ, Cap.DEPLOYMENT_READ, Cap.DEPLOYMENT_ACTIVATE}),
            )
            name = target.get("container_name") or ""
            if not re.fullmatch(r"cachesec-local-[0-9a-f]{32}", name):
                raise WorkflowError("RECOVERY_TARGET_MISMATCH")
            operation = self.operations.resource(
                session, scope, UUID(hex=name.removeprefix("cachesec-local-")), "activation"
            )
            if (
                target["status"] != "running"
                or operation["status"] != "succeeded"
                or operation["reason"] != "COMPLETED"
                or operation.get("container_name") != name
                or operation["target_version"] + 1 != target["version"]
                or operation["artifact_digest"] != target.get("active_artifact")
                or operation["profile_digest"] != target["profile_digest"]
                or operation["profile_digest"] != self.proposals.profile.digest
                or self.host.configuration_digest(self.proposals.profile) != target["config_digest"]
                or operation.get("report")
                != {
                    "status": "succeeded",
                    "reason": "COMPLETED",
                    "container_name": name,
                    "observed_artifact": target["active_artifact"],
                }
            ):
                raise WorkflowError("RECOVERY_TARGET_MISMATCH")
            self.operations.actor(session, operation, Cap.DEPLOYMENT_ACTIVATE, Cap.DEPLOYMENT_READ)
            approval = self.operations.resource(
                session, scope, operation["approval_id"], "approval"
            )
            self.operations.actor(session, approval, Cap.CHANGE_REVIEW, Cap.DEPLOYMENT_READ)
            binding = (
                "proposal_id",
                "revision",
                "artifact_digest",
                "profile_digest",
                "job_id",
                "evidence_digest",
            )
            if (
                approval["status"] != "approved"
                or approval.get("consumed_by") != operation["id"]
                or approval["target_config_digest"] != target["config_digest"]
                or any(approval[key] != operation[key] for key in binding)
            ):
                raise WorkflowError("RECOVERY_APPROVAL_MISMATCH")
            # An expired, consumed approval is historical proof of this completed
            # deployment. It is never turned into a permit for another activation.
            record = session.workflow.get_revision(
                scope, UUID(operation["proposal_id"]), operation["revision"]
            )
            if record is None or any(
                str(record[key]) != str(operation[key]) for key in binding[:4]
            ):
                raise WorkflowError("RECOVERY_REVISION_MISMATCH")
            base, candidate = (
                self.proposals.snapshots.read_in_transaction(
                    session.snapshot, scope, record[key], repository.identity
                )
                for key in ("base_snapshot_id", "candidate_snapshot_id")
            )
            self.proposals.verify_revision(session, scope, record, base, candidate)
            evidence = LocalRuntimeService(self.operations).evidence(
                session, scope, record, UUID(operation["job_id"])
            )
            if evidence["evidence_digest"] != operation["evidence_digest"]:
                raise WorkflowError("RECOVERY_EVIDENCE_MISMATCH")
            changes = self.host.resume(operation, self.proposals.profile, candidate)
            result = {
                "state": "active",
                "activation_id": operation["id"],
                "artifact_digest": operation["artifact_digest"],
                "target_version": target["version"],
                **changes,
            }
        return result
