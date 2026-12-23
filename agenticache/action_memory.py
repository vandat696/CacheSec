"""Compatibility import for the original exact-read prototype API."""

from agenticache.read_shadow import CacheEngine as ActionMemory
from agenticache.storage.read_decisions import ReadDecisionStore

__all__ = ["ActionMemory", "ReadDecisionStore"]
