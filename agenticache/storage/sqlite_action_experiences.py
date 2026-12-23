"""Versioned historical evidence in the private cache database; no source or prompt payload."""

import hashlib
import json
import os
import sqlite3
import time
from contextlib import closing, contextmanager
from dataclasses import asdict
from pathlib import Path

from agenticache.contracts import ActionExperience, ExperienceContext, ExperienceTotals, ToolAction
from agenticache.experience.consolidation import completed_groups


class SqliteActionExperienceStore:
    def __init__(self, database: Path, capacity=100, *, clock=time.time):
        if not 1 <= capacity <= 100:
            raise ValueError("INVALID_EXPERIENCE_CAPACITY")
        self.database, self.capacity, self.clock = database, capacity, clock
        database.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.connection() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS action_experiences_v3 (
                evidence_id TEXT PRIMARY KEY, scope TEXT NOT NULL,
                payload TEXT NOT NULL, checksum TEXT NOT NULL,
                expires_at REAL, touched INTEGER NOT NULL)""")
        os.chmod(database, 0o600)

    @contextmanager
    def connection(self):
        with closing(sqlite3.connect(self.database, timeout=5)) as db, db:
            yield db

    @staticmethod
    def checksum(evidence_id, scope, payload):
        return hashlib.sha256((evidence_id + "\0" + scope + "\0" + payload).encode()).hexdigest()

    def put(self, evidence: ActionExperience, *, update_only: bool = False) -> bool:
        if not evidence.unexpired(self.clock()):
            return False
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            return self._put(db, evidence, update_only=update_only)

    def _put(self, db, evidence, *, update_only=False):
        payload = json.dumps(
            asdict(evidence), sort_keys=True, separators=(",", ":"), allow_nan=False
        )
        if len(payload.encode()) > 16384:
            return False
        scope = evidence.context.scope
        previous = db.execute(
            "SELECT scope,payload FROM action_experiences_v3 WHERE evidence_id=?",
            (evidence.evidence_id,),
        ).fetchone()
        if previous and previous[0] != scope:
            raise ValueError("EXPERIENCE_SCOPE_CHANGED")
        if (update_only and not previous) or (previous and json.loads(previous[1]).get("totals")):
            return False
        db.execute("DELETE FROM action_experiences_v3 WHERE expires_at<=?", (self.clock(),))
        db.execute(
            "INSERT OR REPLACE INTO action_experiences_v3 VALUES (?,?,?,?,?,?)",
            (
                evidence.evidence_id,
                scope,
                payload,
                self.checksum(evidence.evidence_id, scope, payload),
                evidence.expires_at,
                time.time_ns(),
            ),
        )
        db.execute(
            "DELETE FROM action_experiences_v3 WHERE rowid IN (SELECT rowid FROM "
            "action_experiences_v3 ORDER BY touched DESC, rowid DESC LIMIT -1 OFFSET ?)",
            (self.capacity,),
        )
        return True

    def list(self, scope: str) -> tuple[ActionExperience, ...]:
        with self.connection() as db:
            return self._list(db, scope)

    def consolidate(self, scope: str, turn_key: str) -> None:
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            for ids, summary in completed_groups(self._list(db, scope), turn_key):
                db.execute("SAVEPOINT compact_group")
                db.executemany(
                    "DELETE FROM action_experiences_v3 WHERE evidence_id=?", [(key,) for key in ids]
                )
                if not self._put(db, summary):
                    db.execute("ROLLBACK TO compact_group")
                db.execute("RELEASE compact_group")

    def _list(self, db, scope):
        result = []
        rows = db.execute(
            "SELECT evidence_id,payload,checksum,expires_at FROM "
            "action_experiences_v3 WHERE scope=? AND (expires_at IS NULL OR expires_at>?) "
            "ORDER BY touched,rowid",
            (scope, self.clock()),
        ).fetchall()
        for evidence_id, payload, checksum, expiry in rows:
            if len(payload.encode()) > 16384 or checksum != self.checksum(
                evidence_id, scope, payload
            ):
                raise ValueError("EXPERIENCE_INTEGRITY")
            value = json.loads(payload)
            context = value.pop("context")
            context["task_terms"] = tuple(context["task_terms"])
            if stats := value.get("totals"):
                stats["recent_ids"] = tuple(stats["recent_ids"])
                value["totals"] = ExperienceTotals(**stats)
            evidence = ActionExperience(
                context=ExperienceContext(**context),
                action=ToolAction(**value.pop("action")),
                **value,
            )
            if (
                evidence.evidence_id != evidence_id
                or evidence.context.scope != scope
                or evidence.expires_at != expiry
            ):
                raise ValueError("EXPERIENCE_INTEGRITY")
            result.append(evidence)
        return tuple(result)
