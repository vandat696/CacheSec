"""SQLite storage preserving the existing read_unique_v1 table and keys."""

import sqlite3
from dataclasses import astuple
from pathlib import Path

from agenticache.contracts import DecisionState


class SqliteReadDecisionStore:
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

    def record(self, state: DecisionState) -> None:
        with sqlite3.connect(self.database) as db:
            db.execute(
                "INSERT OR IGNORE INTO read_unique_v1 VALUES (?,?,?,?,?,?)",
                astuple(state),
            )

    def contains(self, state: DecisionState) -> bool:
        with sqlite3.connect(self.database) as db:
            found = db.execute(
                """
                SELECT 1 FROM read_unique_v1 WHERE scope=? AND repository=? AND snapshot=?
                AND intent=? AND tool_contract=? AND symbol=?
            """,
                astuple(state),
            ).fetchone()
        return found is not None
