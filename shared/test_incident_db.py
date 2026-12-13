import json
import tempfile
import unittest
from pathlib import Path
from evidence_bridge import record, envelope
from incident_db import import_bundle, export_bundle

class DatabaseTests(unittest.TestCase):
    def test_round_trip_idempotent_and_original_unchanged(self):
        row = record("netlab","training-result","VLAN practice",
                     "2026-12-13T10:00:00Z",{"passed": True},"SIMULATED")
        bundle = envelope([row])
        snapshot = json.dumps(bundle)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp)/"evidence.sqlite"
            self.assertEqual(import_bundle(db,bundle),1)
            self.assertEqual(import_bundle(db,bundle),0)
            self.assertEqual(export_bundle(db),bundle)
            self.assertEqual(export_bundle(db,"infra-doctor")["records"],[])
            self.assertEqual(snapshot,json.dumps(bundle))

    def test_reject_tampering_before_transaction(self):
        row = record("infra-doctor","log-triage","OSPF",
                     "2026-12-13T10:00:00Z",{"severity":"CRITICAL"})
        row["payload"]["severity"]="INFO"
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"evidence.sqlite"
            with self.assertRaises(ValueError):
                import_bundle(db,{"schema":"tetsu.evidence.v1","records":[row]})
            self.assertFalse(db.exists())

if __name__=="__main__":
    unittest.main()
