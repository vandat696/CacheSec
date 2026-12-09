"""Stable path for a transient Codex profile, with an exclusive cross-process lease."""

import os
import re
import shutil
from pathlib import Path


class ManagedCodexProfile:
    def __init__(self, root: Path, key: str):
        if not re.fullmatch(r"[a-f0-9]{64}", key):
            raise ValueError("INVALID_CODEX_PROFILE")
        self.root = (root / "managed-profiles").resolve()
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        # The web host already supports one active Codex; one lease avoids per-source lock files.
        self.stream = (self.root / "host.lock").open("a+b")
        try:
            self.stream.seek(0)
            if os.name == "nt":
                import msvcrt

                if self.stream.read(1) == b"":
                    self.stream.write(b"0")
                    self.stream.flush()
                self.stream.seek(0)
                msvcrt.locking(self.stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.path = self.root / key
            self.name = str(self.path)
            self.key = key
            if self.path.exists():
                self._remove_owned()
            self.path.mkdir(mode=0o700)
            (self.path / ".cachesec-managed-profile").write_text(key, encoding="ascii")
        except Exception:
            self.stream.close()
            raise

    def _remove_owned(self):
        # Never recursively remove a computed target until its resolved scope and marker agree.
        if (
            self.path.is_symlink()
            or self.path.is_junction()
            or self.path.resolve() != self.root / self.key
            or self.path.resolve().parent != self.root
        ):
            raise ValueError("CODEX_PROFILE_SCOPE")
        marker = self.path / ".cachesec-managed-profile"
        if (
            marker.is_symlink()
            or not marker.is_file()
            or marker.read_text(encoding="ascii") != self.key
        ):
            raise ValueError("CODEX_PROFILE_UNOWNED")
        shutil.rmtree(self.path)

    def cleanup(self):
        if self.stream.closed:
            return
        try:
            if self.path.exists():
                self._remove_owned()
        finally:
            self.stream.close()
