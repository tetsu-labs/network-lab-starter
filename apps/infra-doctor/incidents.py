"""Explicitly persist triage reports and incident status changes in SQLite."""
import json
import sqlite3
from contextlib import closing


STATES = ("OPEN", "INVESTIGATING", "RESOLVED")


def record(database, report):
    payload = json.dumps(report, ensure_ascii=False, allow_nan=False)
    with closing(sqlite3.connect(database)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY,
                digest TEXT UNIQUE NOT NULL,
                report TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'OPEN'
                    CHECK (status IN ('OPEN', 'INVESTIGATING', 'RESOLVED')),
                created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incident_history (
                id INTEGER PRIMARY KEY,
                incident_id INTEGER NOT NULL REFERENCES incidents(id),
                status TEXT NOT NULL,
                changed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
            )
        """)
        connection.execute("INSERT INTO incidents (digest, report) VALUES (?, ?) "
                           "ON CONFLICT(digest) DO NOTHING", (report["sha256"], payload))
        return _summary(connection.execute(
            "SELECT id, digest, status, created_at FROM incidents WHERE digest = ?",
            (report["sha256"],)).fetchone())


def _summary(row):
    return dict(zip(("id", "sha256", "status", "created_at"), row))


def read(database, incident_id=None, limit=100):
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        if incident_id is None:
            return [_summary(row) for row in connection.execute(
                "SELECT id, digest, status, created_at FROM incidents ORDER BY id DESC LIMIT ?",
                (limit,))]
        row = connection.execute("SELECT id, digest, status, created_at, report "
                                 "FROM incidents WHERE id = ?", (incident_id,)).fetchone()
        if row is None:
            raise ValueError("incident not found")
        history = [{"status": status, "changed_at": timestamp} for status, timestamp in
                   connection.execute("SELECT status, changed_at FROM incident_history "
                                      "WHERE incident_id = ? ORDER BY id", (incident_id,))]
        return {**_summary(row[:4]), "report": json.loads(row[4]), "history": history}


def set_status(database, incident_id, status):
    if status not in STATES:
        raise ValueError("invalid incident status")
    uri = database.resolve().as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True)) as connection, connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT status FROM incidents WHERE id = ?", (incident_id,)).fetchone()
        if row is None:
            raise ValueError("incident not found")
        if row[0] != status:
            connection.execute("UPDATE incidents SET status = ? WHERE id = ?", (status, incident_id))
            connection.execute("INSERT INTO incident_history (incident_id, status) VALUES (?, ?)",
                               (incident_id, status))
    return {"id": incident_id, "status": status}
