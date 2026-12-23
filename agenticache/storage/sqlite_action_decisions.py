"""Private versioned action entries. SQLite is an adapter, not an authorization service."""

import hashlib
import json
import os
import sqlite3
import time
from contextlib import closing, contextmanager
from dataclasses import asdict
from pathlib import Path

from agenticache.contracts import ActionEntry, ActionKey, DecisionQuery, ToolAction


class SqliteActionDecisionStore:
    def __init__(self, database: Path, capacity: int = 100, *, clock=time.time):
        if not 1 <= capacity <= 100:
            raise ValueError("Invalid action store capacity")
        self.database, self.capacity, self.clock = database, capacity, clock
        database.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.connection() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS action_entries_v1 (
                namespace TEXT NOT NULL, request_digest TEXT NOT NULL,
                payload TEXT NOT NULL, checksum TEXT NOT NULL,
                expires_at REAL NOT NULL, touched INTEGER NOT NULL,
                PRIMARY KEY (namespace, request_digest))""")
        os.chmod(database, 0o600)

    @contextmanager
    def connection(self):
        with closing(sqlite3.connect(self.database, timeout=5)) as db, db:
            yield db

    def get(self, key: ActionKey) -> ActionEntry | None:
        with self.connection() as db:
            row = db.execute(
                "SELECT payload, checksum, expires_at FROM action_entries_v1 "
                "WHERE namespace=? AND request_digest=?",
                (key.namespace, key.request_digest),
            ).fetchone()
            if row is None:
                return None
            payload, checksum, expiry = row
            if expiry <= self.clock():
                db.execute(
                    "DELETE FROM action_entries_v1 WHERE namespace=? AND request_digest=?",
                    (key.namespace, key.request_digest),
                )
                return None
            expected = hashlib.sha256(
                (key.namespace + "\0" + key.request_digest + "\0" + payload).encode()
            ).hexdigest()
            if len(payload.encode()) > 16384 or expected != checksum:
                raise ValueError("CACHE_ENTRY_INTEGRITY")
            value = json.loads(payload)
            action = value.pop("action")
            if value.get("decision") is not None:
                query = value["decision"]
                query["dependencies"] = tuple(tuple(pair) for pair in query["dependencies"])
                value["decision"] = DecisionQuery(**query)
            entry = ActionEntry(action=ToolAction(**action), **value)
            if entry.schema_version not in (1, 2) or entry.expires_at != expiry:
                raise ValueError("CACHE_ENTRY_VERSION")
            db.execute(
                "UPDATE action_entries_v1 SET touched=? WHERE namespace=? AND request_digest=?",
                (time.time_ns(), key.namespace, key.request_digest),
            )
            return entry

    def put(self, key: ActionKey, entry: ActionEntry) -> bool:
        if entry.schema_version not in (1, 2) or entry.expires_at <= self.clock():
            return False
        payload = json.dumps(asdict(entry), sort_keys=True, separators=(",", ":"), allow_nan=False)
        if len(payload.encode()) > 16384:
            return False
        checksum = hashlib.sha256(
            (key.namespace + "\0" + key.request_digest + "\0" + payload).encode()
        ).hexdigest()
        with self.connection() as db:
            db.execute("DELETE FROM action_entries_v1 WHERE expires_at<=?", (self.clock(),))
            db.execute(
                "INSERT OR REPLACE INTO action_entries_v1 VALUES (?,?,?,?,?,?)",
                (
                    key.namespace,
                    key.request_digest,
                    payload,
                    checksum,
                    entry.expires_at,
                    time.time_ns(),
                ),
            )
            db.execute(
                "DELETE FROM action_entries_v1 WHERE rowid IN (SELECT rowid FROM "
                "action_entries_v1 ORDER BY touched DESC, rowid DESC LIMIT -1 OFFSET ?)",
                (self.capacity,),
            )
        return True

    def count(self, namespace: str) -> int:
        with self.connection() as db:
            return db.execute(
                "SELECT count(*) FROM action_entries_v1 WHERE namespace=? AND expires_at>?",
                (namespace, self.clock()),
            ).fetchone()[0]
