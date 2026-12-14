import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import incidents
from incident_triage import build_report


class IncidentTests(unittest.TestCase):
    def test_persist_deduplicate_and_audit_status(self):
        report = build_report([{"timestamp": "2026-12-14T12:00:00Z", "host": "switch-1",
                                "severity": "WARNING", "message": "interface down"}])
        with TemporaryDirectory() as directory:
            db = Path(directory) / "incidents.db"
            first = incidents.record(db, report)
            self.assertEqual(incidents.record(db, report), first)
            self.assertEqual(incidents.read(db), [first])
            incident_id = first["id"]
            incidents.set_status(db, incident_id, "INVESTIGATING")
            incidents.set_status(db, incident_id, "INVESTIGATING")
            incidents.set_status(db, incident_id, "RESOLVED")
            saved = incidents.read(db, incident_id)
            self.assertEqual(saved["report"], report)
            self.assertEqual(saved["status"], "RESOLVED")
            self.assertEqual([row["status"] for row in saved["history"]],
                             ["INVESTIGATING", "RESOLVED"])
            with self.assertRaises(ValueError):
                incidents.set_status(db, incident_id + 1, "RESOLVED")

    def test_read_and_update_do_not_create_database(self):
        with TemporaryDirectory() as directory:
            db = Path(directory) / "absent.db"
            with self.assertRaises(sqlite3.Error):
                incidents.read(db)
            with self.assertRaises(sqlite3.Error):
                incidents.set_status(db, 1, "OPEN")
            self.assertFalse(db.exists())
