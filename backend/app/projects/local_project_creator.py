"""Create one empty project beneath the host-owned projects root."""

import re
from pathlib import Path

from app.artifacts.blob_models import content_digest
from app.execution.worker_lock import WorkerLock
from app.projects.local_project_source import IGNORED, LocalProjectSource
from app.projects.project_catalog import _regular
from app.projects.snapshot_models import SourceLimitExceeded


class ProjectCreateUnknown(Exception):
    pass


class LocalProjectCreator:
    def __init__(self, source: LocalProjectSource, lock_root: Path | None = None):
        self.source = source
        self.lock_root = lock_root or Path(__file__).resolve().parents[2] / ".local/project-locks"

    def create(self, project_id: str) -> dict[str, str]:
        reserved = {"con", "prn", "aux", "nul"} | {
            f"{prefix}{number}" for prefix in ("com", "lpt") for number in range(1, 10)
        }
        if (
            not isinstance(project_id, str)
            or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}", project_id)
            or ".." in project_id
            or project_id.endswith(".")
            or project_id.casefold() in IGNORED
            or project_id.split(".")[0].casefold() in reserved
        ):
            raise ValueError("Invalid project name")
        root = self.source.root
        lock_id = content_digest(str(root).encode()).split(":")[1]
        lock = WorkerLock(self.lock_root / ("create-" + lock_id))
        try:
            _regular(root, True)
            if any(child.name.casefold() == project_id.casefold() for child in root.iterdir()):
                raise FileExistsError("Project already exists")
            if len(self.source.list()) >= 256:
                raise SourceLimitExceeded("Too many projects")
            target = root / project_id
            if target.parent.resolve() != root.resolve():
                raise ValueError("Project outside root")
            target.mkdir(mode=0o700)  # Exclusive publication; never replace an existing path.
            try:
                _regular(root, True)
                if self.source.folder(project_id) != target:
                    raise ValueError("Project binding changed")
            except Exception as error:
                # Do not delete a published folder: another process may have already added files.
                raise ProjectCreateUnknown("Project publication not verified") from error
            return {"id": project_id, "name": project_id}
        finally:
            lock.stream.close()
