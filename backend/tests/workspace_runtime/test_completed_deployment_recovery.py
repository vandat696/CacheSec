"""Real scoped PostgreSQL proofs; the host is a labelled restart double."""

from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID, uuid4

import psycopg
import pytest
from psycopg.types.json import Jsonb

from app.change_workflow.test_profiles import EDITABLE_PATH
from app.change_workflow.workflow_repository import WorkflowError, WorkflowStorageUnavailable
from app.identity.control_authority import ControlAccessDenied, RepositoryScope
from app.identity.control_authority import ControlCapability as Cap
from app.workspace_runtime.completed_deployment_recovery import CompletedDeploymentRecovery
from app.workspace_runtime.source_operations import TARGET_ID, SourceOperationsService
from tests.change_workflow.test_change_workflow_integration import TOKEN, grants, save
from tests.change_workflow.test_change_workflow_integration import workflow as workflow
from tests.workspace_runtime.test_workspace_runtime import ALL, approve, passed
from tests.workspace_runtime.test_workspace_runtime import local as local


@pytest.fixture
def completed(local):
    e = local
    revision = save(e)
    approval = approve(e, revision, passed(e, revision))
    queued = e.runtime.activate(TOKEN, UUID(approval["id"]), 0, str(uuid4()))
    claim = e.workspace_worker.claim(e.worker)
    e.workspace_worker.permit(UUID(queued["id"]), e.worker, claim["ticket"])
    e.workspace_worker.report(
        UUID(queued["id"]),
        e.worker,
        claim["ticket"],
        {
            "status": "succeeded",
            "reason": "COMPLETED",
            "container_name": "cachesec-local-" + UUID(queued["id"]).hex,
            "observed_artifact": revision["artifact_digest"],
        },
    )
    e.activation, e.approval, e.revision = queued["id"], approval["id"], revision
    e.host = SimpleNamespace(
        configuration_digest=lambda profile: e.target["config_digest"],
        resume=Mock(return_value={"started": ["test-only-container"]}),
    )
    with e.proposals.transactions.open() as session:
        session.snapshot.authority.lock_scope(e.scope)
        e.target = session.workspace.get(e.scope, TARGET_ID)
    e.recovery = CompletedDeploymentRecovery(e.operations, e.host)
    return e


def documents(e):
    with e.database.connection() as connection:
        return connection.execute(
            "SELECT operation_id,document FROM control.workspace_operations ORDER BY operation_id"
        ).fetchall()


def mutate(e, identifier, **values):
    with e.proposals.transactions.open() as session:
        session.snapshot.authority.lock_scope(e.scope)
        record = session.workspace.get(e.scope, UUID(str(identifier)))
        record.update(values)
        session.workspace.update(e.scope, record)


def test_resume_exact_archived_revision_with_expired_consumed_approval_without_control_writes(
    completed,
):
    e = completed
    mutate(e, e.approval, expires_at=0)
    e.proposals.save(TOKEN, None, "unapproved draft\n", str(uuid4()), e.revision["proposal_id"], 1)
    (e.root / EDITABLE_PATH).write_text("different working tree\n")
    before = documents(e)
    for _ in range(2):
        result = e.recovery.recover(TOKEN)
        assert result["activation_id"] == e.activation
        assert result["target_version"] == 1
        candidate = e.host.resume.call_args.args[2]
        assert (
            next(f.content for f in candidate.files if f.path == EDITABLE_PATH) == b"candidate\r\n"
        )
    assert documents(e) == before
    with pytest.raises(WorkflowError, match="STALE_REVISION"):
        e.runtime.activate(TOKEN, UUID(e.approval), 1, str(uuid4()))


@pytest.mark.parametrize(
    "kind,values",
    [
        ("target", {"pending_id": str(uuid4())}),
        ("target", {"active_artifact": "sha256:" + "f" * 64}),
        ("target", {"version": 2}),
        ("target", {"config_digest": "sha256:" + "f" * 64}),
        ("target", {"container_name": "unrelated-container"}),
        ("activation", {"status": "unknown"}),
        ("approval", {"consumed_by": str(uuid4())}),
        ("approval", {"revision": 2}),
    ],
)
def test_unverified_or_pending_deployment_never_reaches_host(completed, kind, values):
    e = completed
    e.host.configuration_digest = lambda profile: e.target["config_digest"]
    identifier = {"target": TARGET_ID, "activation": e.activation, "approval": e.approval}[kind]
    mutate(e, identifier, **values)
    with pytest.raises(WorkflowError):
        e.recovery.recover(TOKEN)
    e.host.resume.assert_not_called()


@pytest.mark.parametrize("cap", [Cap.DEPLOYMENT_ACTIVATE, Cap.CHANGE_REVIEW, Cap.DEPLOYMENT_READ])
def test_current_permissions_are_required_before_host_recovery(completed, cap):
    e = completed
    grants(e, ALL - {cap})
    with pytest.raises(ControlAccessDenied):
        e.recovery.recover(TOKEN)
    e.host.resume.assert_not_called()


def test_wrong_scope_never_reaches_host(completed):
    e = completed
    recovery = CompletedDeploymentRecovery(
        SourceOperationsService(e.proposals, RepositoryScope(uuid4(), uuid4())), e.host
    )
    with pytest.raises(WorkflowError, match="RECOVERY_SCOPE_MISMATCH"):
        recovery.recover(TOKEN)
    e.host.resume.assert_not_called()


def test_tampered_test_evidence_never_reaches_host(completed):
    e = completed
    with e.database.connection() as connection:
        connection.execute(
            "UPDATE control.technical_test_jobs SET result=%s",
            (Jsonb({"invented": True}),),
        )
    with pytest.raises(WorkflowError, match="EVIDENCE_INTEGRITY_UNVERIFIED"):
        e.recovery.recover(TOKEN)
    e.host.resume.assert_not_called()


def test_authority_lock_remains_held_during_host_restart(completed):
    e = completed

    def resume(*args):
        with e.database.connection() as other:
            other.execute("SET LOCAL lock_timeout = '50ms'")
            with pytest.raises(psycopg.errors.LockNotAvailable):
                other.execute("SELECT * FROM control.scope_authorities FOR UPDATE")
        return {}

    e.host.resume.side_effect = resume
    assert e.recovery.recover(TOKEN)["state"] == "active"


def test_commit_failure_is_not_reported_as_success(completed):
    e = completed
    original = e.proposals.transactions

    class FailCommit:
        @contextmanager
        def open(self):
            with original.open() as session:
                yield session
                raise WorkflowStorageUnavailable()

    e.proposals.transactions = FailCommit()
    with pytest.raises(WorkflowStorageUnavailable):
        e.recovery.recover(TOKEN)
    e.host.resume.assert_called_once()


def test_baseline_target_does_not_dispatch_host_recovery(local):
    host = Mock()
    assert CompletedDeploymentRecovery(local.operations, host).recover(TOKEN) == {
        "state": "baseline"
    }
    host.resume.assert_not_called()
