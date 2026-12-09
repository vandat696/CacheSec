"""Single-file IDE saves with source freshness, exclusive creation and atomic replace."""

import os
import stat
import tempfile
from pathlib import Path
from typing import Protocol

from app.artifacts.blob_models import content_digest
from app.execution.worker_lock import WorkerLock
from app.projects.snapshot_models import SourceChanged, SourceLimitExceeded


class ProjectWriteUnknown(Exception):
    pass


class WritableProjectSource(Protocol):
    def folder(self, project_id: str) -> Path: ...
    def write_path(self, project_id: str, path: str) -> Path: ...
    def verify(self, project_id: str, expected: dict) -> dict[str, bytes]: ...
    def capture(self, project_id: str) -> tuple[dict, dict[str, bytes]]: ...
    def read(self, expected: dict, file_id: str) -> dict: ...


def editor_bytes(text: str, previous: bytes | None = None) -> bytes:
    if not isinstance(text, str) or any(ord(c) < 32 and c not in "\n\r\t" for c in text):
        raise ValueError("UTF-8 text required")
    if previous is not None:
        previous.decode("utf-8")
        if b"\x00" in previous:
            raise ValueError("Binary editing is unavailable")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if previous is not None and b"\r\n" in previous:
        text = text.replace("\n", "\r\n")
    if (
        previous is not None
        and previous.startswith(b"\xef\xbb\xbf")
        and not text.startswith("\ufeff")
    ):
        text = "\ufeff" + text
    raw = text.encode("utf-8")
    if len(raw) > 1048576:
        raise SourceLimitExceeded("File byte limit exceeded")
    return raw


class LocalProjectWriter:
    def __init__(self, source: WritableProjectSource, lock_root: Path | None = None):
        self.source = source
        self.lock_root = lock_root or Path(__file__).resolve().parents[2] / ".local/project-locks"

    def write(self, expected: dict, path: str, text: str) -> dict:
        project_id = expected["project_id"]
        target = self.source.write_path(project_id, path)
        lock_id = content_digest(str(self.source.folder(project_id)).encode()).split(":")[1]
        lock = WorkerLock(self.lock_root / lock_id)
        try:
            contents = self.source.verify(project_id, expected)
            raw = editor_bytes(text, contents.get(path))
            total = sum(len(value) for key, value in contents.items() if key != path) + len(raw)
            if total > 20971520 or len(contents) + (path not in contents) > 256:
                raise SourceLimitExceeded("Project source limit exceeded")
            created_dirs = []
            pending = target.parent
            while not pending.exists():
                created_dirs.append(pending)
                pending = pending.parent
            temporary = None
            committed = False
            try:
                for directory in reversed(created_dirs):
                    directory.mkdir()
                descriptor, name = tempfile.mkstemp(prefix=".cachesec-save-", dir=target.parent)
                temporary = Path(name)
                with os.fdopen(descriptor, "wb") as stream:
                    stream.write(raw)
                    stream.flush()
                    os.fsync(stream.fileno())
                self.source.verify(project_id, expected)
                if self.source.write_path(project_id, path) != target:
                    raise SourceChanged("Source root changed before save")
                if path in contents:
                    if target.read_bytes() != contents[path]:
                        raise SourceChanged("File changed before save")
                    os.chmod(temporary, stat.S_IMODE(target.stat().st_mode))
                    os.replace(temporary, target)
                    committed = True
                else:
                    # Atomic exclusive publication; never overwrite a concurrently created file.
                    os.link(temporary, target)
                    committed = True
                    temporary.unlink()
                binding, after = self.source.capture(project_id)
                desired = {**contents, path: raw}
                if after != desired:
                    raise ProjectWriteUnknown("Saved bytes could not be verified")
                file = next(f for f in binding["snapshot"]["files"] if f["path"] == path)
                return {"binding": binding, "file": self.source.read(binding, file["file_id"])}
            except Exception as error:
                if committed:
                    raise ProjectWriteUnknown("Save outcome needs reconciliation") from error
                raise
            finally:
                if temporary is not None and temporary.exists():
                    temporary.unlink()
                if not committed:
                    for directory in created_dirs:
                        try:
                            directory.rmdir()
                        except OSError:
                            pass
        finally:
            lock.stream.close()
