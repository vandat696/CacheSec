"""Owner-bound paired working copies, materialized from one verified project snapshot."""

import json
import os
from pathlib import Path
from uuid import UUID, uuid4

from app.artifacts.blob_models import content_digest
from app.execution.worker_lock import WorkerLock
from app.projects.project_catalog import _regular
from app.projects.snapshot_models import SourceChanged
from app.projects.source_profiles import require_source_path

BRANCH_FOLDERS = {"off": "no-cache", "verified": "cache"}


class LocalSequenceWorkspace:
    def __init__(self, source, project_id, sequence_id, owner):
        self.source, self.project_id, self.owner = source, project_id, owner
        self.id = str(UUID(sequence_id))
        if self.id != sequence_id:
            raise ValueError("Canonical sequence ID required")
        folder = source.folder(project_id)
        self.root = folder / ".cachesec" / "experiments" / self.id
        self.metadata_path = self.root / "sequence.json"
        self.data = None

    @classmethod
    def create(cls, source, binding, sequence_id, owner):
        workspace = cls(source, binding["project_id"], sequence_id, owner)
        folder = source.folder(binding["project_id"])
        lock_root = Path(__file__).resolve().parents[2] / ".local/project-locks"
        lock_id = content_digest(str(folder).encode()).split(":")[1]
        lock = WorkerLock(lock_root / lock_id)
        try:
            contents = source.verify(binding["project_id"], binding)
            for directory in (folder / ".cachesec", folder / ".cachesec/experiments"):
                if not directory.exists():
                    directory.mkdir()
                _regular(directory, True)
            workspace.root.mkdir()  # A new sequence never overwrites an older sequence.
            workspace.data = {
                "schema_version": 1,
                "id": workspace.id,
                "owner": owner,
                "project_id": binding["project_id"],
                "baseline": binding,
                "branches": {},
            }
            for branch, name in BRANCH_FOLDERS.items():
                target = workspace.root / name
                target.mkdir()
                for relative, raw in contents.items():
                    require_source_path(relative)
                    path = target / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    with path.open("xb") as stream:
                        stream.write(raw)
                branch_source = workspace.branch_source(branch)
                captured, copied = branch_source.capture(workspace.project_id)
                if copied != contents:
                    raise SourceChanged("Working copy differs from baseline")
                workspace.data["branches"][branch] = captured
            source.verify(binding["project_id"], binding)
            workspace._save(first=True)
            return workspace
        finally:
            lock.stream.close()

    @classmethod
    def load(cls, source, project_id, sequence_id, owner):
        workspace = cls(source, project_id, sequence_id, owner)
        for path in (workspace.root.parent.parent, workspace.root.parent, workspace.root):
            _regular(path, True)
        _regular(workspace.metadata_path, False)
        if workspace.metadata_path.stat().st_size > 1_000_000:
            raise ValueError("Sequence metadata limit")
        data = json.loads(workspace.metadata_path.read_text(encoding="utf-8"))
        if (
            data.get("schema_version") != 1
            or data.get("id") != workspace.id
            or data.get("owner") != owner
            or data.get("project_id") != project_id
            or data.get("baseline", {}).get("project_id") != project_id
            or set(data.get("branches", {})) != set(BRANCH_FOLDERS)
        ):
            raise ValueError("Sequence unavailable")
        workspace.data = data
        workspace.verify_baseline()
        return workspace

    @property
    def baseline(self):
        return self.data["baseline"]

    def verify_baseline(self):
        self.source.verify(self.project_id, self.baseline)

    def branch_source(self, branch):
        from app.projects.local_sequence_source import LocalSequenceSource

        if branch not in BRANCH_FOLDERS:
            raise ValueError("Unknown sequence branch")
        return LocalSequenceSource(self, branch)

    def binding(self, branch):
        if branch not in BRANCH_FOLDERS:
            raise ValueError("Unknown sequence branch")
        binding = self.data["branches"][branch]
        self.branch_source(branch).verify(self.project_id, binding)
        return binding

    def update(self, branch, binding):
        self.branch_source(branch).verify(self.project_id, binding)
        self.data["branches"][branch] = binding
        self._save()

    def location(self, branch):
        return (self.root / BRANCH_FOLDERS[branch]).relative_to(self.source.root).as_posix()

    def _save(self, *, first=False):
        raw = json.dumps(self.data, ensure_ascii=False).encode("utf-8")
        if first:
            with self.metadata_path.open("xb") as stream:
                stream.write(raw)
            return
        _regular(self.root, True)
        _regular(self.metadata_path, False)
        temporary = self.root / (".sequence-" + str(uuid4()))
        try:
            with temporary.open("xb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.metadata_path)
        finally:
            if temporary.exists():
                temporary.unlink()
