"""Exact, local experience matching. A prediction carries no execution authority."""

import sqlite3
from dataclasses import astuple, dataclass
from pathlib import Path


@dataclass(frozen=True)
class DecisionState:
    scope: str
    repository: str
    snapshot: str
    intent: str
    tool_contract: str
    symbol: str


@dataclass(frozen=True)
class ReadOpportunity:
    state: DecisionState
    matches: tuple[str, ...]
    observed: frozenset[str]
    permitted: frozenset[str]

    def target(self) -> str | None:
        if len(self.matches) != 1:
            return None
        path = self.matches[0]
        return path if path in self.permitted and path not in self.observed else None


class ActionMemory:
    """Remember the decision to read the unique match, without persisting source or paths."""

    def __init__(self, database: Path):
        self.database = database
        with sqlite3.connect(database) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS read_unique_v1 (
                    scope TEXT, repository TEXT, snapshot TEXT, intent TEXT,
                    tool_contract TEXT, symbol TEXT,
                    PRIMARY KEY(scope, repository, snapshot, intent, tool_contract, symbol)
                ) WITHOUT ROWID
            """)

    def record(self, opportunity: ReadOpportunity, successful_read: str) -> None:
        if successful_read != opportunity.target():
            return
        with sqlite3.connect(self.database) as db:
            db.execute(
                "INSERT OR IGNORE INTO read_unique_v1 VALUES (?,?,?,?,?,?)",
                astuple(opportunity.state),
            )

    def predict(self, opportunity: ReadOpportunity) -> str | None:
        target = opportunity.target()
        if target is None:
            return None
        with sqlite3.connect(self.database) as db:
            found = db.execute(
                """
                SELECT 1 FROM read_unique_v1 WHERE scope=? AND repository=? AND snapshot=?
                AND intent=? AND tool_contract=? AND symbol=?
            """,
                astuple(opportunity.state),
            ).fetchone()
        return target if found else None
