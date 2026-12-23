"""Per-turn file associations. The host supplies successful events and verified versions."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from agenticache.contracts import ActionExperience


@dataclass(frozen=True)
class FileProgress:
    evidence: ActionExperience
    usefulness: Literal["followed_by_read", "followed_by_edit"]
    steps: int


class FileProgressTracker:
    """Track discovery -> read and read -> edit without storing file contents."""

    def __init__(self) -> None:
        self.discovery: tuple[ActionExperience, frozenset[str], int] | None = None
        self.reads: dict[str, tuple[ActionExperience, str | None, int]] = {}

    def remember_discovery(
        self, evidence: ActionExperience, paths: frozenset[str], step: int
    ) -> None:
        self.discovery = (evidence, paths, step)

    def remember_read(
        self, evidence: ActionExperience, path: str, content_digest: str | None, step: int
    ) -> None:
        self.reads[path] = (evidence, content_digest, step)

    def after_read(self, path: str, source_digest: str, step: int) -> FileProgress | None:
        if self.discovery is None:
            return None
        evidence, paths, start = self.discovery
        if path not in paths or source_digest != evidence.source_digest:
            return None
        self.discovery = None
        return FileProgress(evidence, "followed_by_read", step - start)

    def after_write(
        self, path: str, previous: str | None, current: Callable[[], str | None], step: int
    ) -> FileProgress | None:
        self.discovery = None
        prior = self.reads.pop(path, None)
        if prior is None:
            return None
        evidence, version, start = prior
        if version is None or version != previous or current() == previous:
            return None
        return FileProgress(evidence, "followed_by_edit", step - start)
