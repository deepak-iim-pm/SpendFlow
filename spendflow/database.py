"""SQLite document repository for the local demo workspace.

The browser owns demo business transitions; this repository makes the workspace
durable and prevents one stale tab from overwriting another tab's changes.
"""
from __future__ import annotations

import json
from contextlib import closing
from pathlib import Path
import sqlite3
from typing import Any

COLLECTIONS = ("requirements", "bids", "orders", "invoices", "payments", "audit")
MAX_RECORDS = 20_000

class WorkspaceConflict(Exception):
    """The client submitted changes based on an outdated revision."""

class InvalidWorkspace(ValueError):
    """The submitted data does not match the MVP snapshot format."""

def validate_workspace(workspace: Any) -> None:
    if not isinstance(workspace, dict) or set(workspace) != {"seq", *COLLECTIONS}:
        raise InvalidWorkspace("Invalid workspace document.")
    if type(workspace["seq"]) is not int or not 0 <= workspace["seq"] <= 2**53 - 1:
        raise InvalidWorkspace("Invalid record sequence.")
    for key in COLLECTIONS:
        records = workspace[key]
        if not isinstance(records, list) or len(records) > MAX_RECORDS:
            raise InvalidWorkspace(f"Invalid {key} collection.")
        if any(not isinstance(record, dict) for record in records):
            raise InvalidWorkspace(f"Invalid {key} record.")
        if key != "audit":
            ids = [record.get("id") for record in records]
            if any(not isinstance(item, str) or not item or len(item) > 100 for item in ids):
                raise InvalidWorkspace(f"Missing or invalid {key} record ID.")
            if len(set(ids)) != len(ids):
                raise InvalidWorkspace(f"Duplicate {key} record IDs.")

class WorkspaceRepository:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS workspace (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    revision INTEGER NOT NULL CHECK (revision >= 1),
                    payload TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)

    def _connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def load(self) -> dict:
        with closing(self._connect()) as db, db:
            row = db.execute("SELECT revision, payload FROM workspace WHERE id = 1").fetchone()
        if row is None:
            return {"revision": 0, "workspace": None}
        return {"revision": row[0], "workspace": json.loads(row[1])}

    def save(self, revision: int, workspace: dict) -> int:
        if type(revision) is not int or revision < 0:
            raise InvalidWorkspace("Invalid revision.")
        validate_workspace(workspace)
        payload = json.dumps(workspace, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT revision FROM workspace WHERE id = 1").fetchone()
            current_revision = row[0] if row else 0
            if revision != current_revision:
                raise WorkspaceConflict("The workspace changed in another tab. Reload to continue.")
            new_revision = current_revision + 1
            db.execute("""
                INSERT INTO workspace (id, revision, payload) VALUES (1, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    revision = excluded.revision,
                    payload = excluded.payload,
                    updated_at = CURRENT_TIMESTAMP
            """, (new_revision, payload))
        return new_revision
