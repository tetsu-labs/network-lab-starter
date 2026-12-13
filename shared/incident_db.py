"""Local SQLite store for evidence interchange. Never executes diagnostic payloads."""
import argparse
import json
import sqlite3
from pathlib import Path

try:
    from .evidence_bridge import envelope, load, MAX_BYTES
except ImportError:
    from evidence_bridge import envelope, load, MAX_BYTES


def connect(path):
    db = sqlite3.connect(path)
    db.execute("PRAGMA busy_timeout=5000")
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("""CREATE TABLE IF NOT EXISTS evidence (
        id TEXT PRIMARY KEY,
        source TEXT NOT NULL,
        kind TEXT NOT NULL,
        summary TEXT NOT NULL,
        observed_at TEXT NOT NULL,
        verification TEXT NOT NULL,
        json TEXT NOT NULL
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS idx_evidence_observed ON evidence(observed_at)")
    return db


def import_bundle(db_path, bundle):
    valid = envelope(bundle["records"])["records"]
    if len(json.dumps(bundle, ensure_ascii=False).encode("utf-8")) > MAX_BYTES:
        raise ValueError("bundle too large")
    with connect(db_path) as db:
        before = db.total_changes
        for row in valid:
            db.execute("""INSERT OR IGNORE INTO evidence
                       (id, source, kind, summary, observed_at, verification, json)
                       VALUES (?,?,?,?,?,?,?)""",
                       (row["id"], row["source"], row["kind"], row["summary"],
                        row["observed_at"], row["verification"], json.dumps(row, ensure_ascii=False)))
        return db.total_changes - before


def export_bundle(db_path, source=None):
    with connect(db_path) as db:
        if source is None:
            rows = db.execute("SELECT json FROM evidence ORDER BY observed_at,id LIMIT 2001").fetchall()
        else:
            rows = db.execute("SELECT json FROM evidence WHERE source=? ORDER BY observed_at,id LIMIT 2001", (source,)).fetchall()
    return envelope([json.loads(row[0]) for row in rows])


def main():
    p = argparse.ArgumentParser(description="Import/export versioned evidence without modifying source JSON")
    p.add_argument("mode", choices=["import", "export"])
    p.add_argument("db", type=Path)
    p.add_argument("json_file", type=Path)
    p.add_argument("--source", choices=["netlab", "infra-doctor"])
    args = p.parse_args()
    if args.db.resolve() == args.json_file.resolve():
        p.error("database and JSON files must differ")
    if args.mode == "import":
        count = import_bundle(args.db, load(args.json_file))
        print(f"Inserted {count} new records")
    else:
        args.json_file.write_text(json.dumps(export_bundle(args.db, args.source), ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        print(f"Exported evidence to {args.json_file}")


if __name__ == "__main__":
    main()
