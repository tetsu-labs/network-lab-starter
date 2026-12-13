import unittest
from evidence_bridge import record, envelope, merge, from_doctor_report, from_netlab_backup


class EvidenceContractTests(unittest.TestCase):
    def test_round_trip_and_deduplication(self):
        row = record("infra-doctor", "log-triage", "OSPF neighbor down",
                     "2026-12-13T10:00:00Z", {"host": "R1"}, "SELF_REPORTED")
        self.assertEqual(envelope([row])["schema"], "tetsu.evidence.v1")
        self.assertEqual(len(merge(envelope([row]), envelope([row]))["records"]), 1)

    def test_tampered_data_rejected(self):
        row = record("netlab", "training-result", "Test", "2026-12-13T10:00:00Z", {"passed": False}, "SIMULATED")
        row["payload"]["passed"] = True
        with self.assertRaisesRegex(ValueError, "digest"):
            envelope([row])

    def test_doctor_suggestions_not_verified(self):
        report = {"events": [{"timestamp": "2026-12-13T00:00:00Z", "category": "OSPF_NEIGHBOR_DOWN"}]}
        row = from_doctor_report(report)["records"][0]
        self.assertEqual(row["verification"], "SELF_REPORTED")

    def test_netlab_simulation_not_live(self):
        row = from_netlab_backup({"records": [{"timestamp": "2026-12-13T00:00:00Z", "labId": "INC-01", "passed": True}]})["records"][0]
        self.assertEqual(row["verification"], "SIMULATED")

    def test_reject_no_timestamp(self):
        with self.assertRaises(ValueError):
            from_netlab_backup({"records": [{"labId": "INC-01"}]})

    def test_reject_naive_timestamp(self):
        with self.assertRaises(ValueError):
            record("netlab", "training-result", "Test", "2026-12-13T10:00:00", {}, "SIMULATED")


if __name__ == "__main__":
    unittest.main()
