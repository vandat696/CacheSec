"""Evidence storage port owned by the experience ranking use case."""

from typing import Protocol

from agenticache.contracts import ActionExperience


class ActionExperienceStore(Protocol):
    def put(self, evidence: ActionExperience, *, update_only: bool = False) -> bool: ...

    def consolidate(self, scope: str, turn_key: str) -> None: ...

    def list(self, scope: str) -> tuple[ActionExperience, ...]: ...
