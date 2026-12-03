"""Compatibility import for the original exact-read prototype API."""

from cachesec.engine import CacheEngine as ActionMemory
from cachesec.storage.read_decisions import ReadDecisionStore as ReadDecisionStore

__all__ = ["ActionMemory", "ReadDecisionStore"]
