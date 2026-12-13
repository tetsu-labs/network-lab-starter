import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
loader = importlib.util.spec_from_file_location("export_portfolio", ROOT / "export_portfolio.py")
module = importlib.util.module_from_spec(loader)
loader.loader.exec_module(module)
import lab

class PortfolioExportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.session = Path(self.temp.name) / "session"
        lab.init(self.session)

    def test_empty_session_is_not_live_or_completed(self):
        bundle = module.convert(self.session)
        row = bundle["records"][0]
        self.assertEqual(bundle["schema"], "tetsu.evidence.v1")
        self.assertEqual(row["verification"], "SIMULATED")
        self.assertEqual(row["payload"]["result"], "INCOMPLETE")
        self.assertEqual(row["payload"]["self_reported_passed"], 0)
        self.assertFalse(row["payload"]["execution_verified_by_tool"])

    def test_empty_session_keeps_source_files_unchanged(self):
        original = (self.session / "session.json").read_bytes()
        module.convert(self.session)
        self.assertEqual((self.session / "session.json").read_bytes(), original)

    def test_fixture_complete_is_still_self_reported(self):
        data = lab.load(self.session)
        data.update(operator="SYNTHETIC FIXTURE", software_version="fixture",
            started_at="2026-11-25T10:00:00+09:00",
            finished_at="2026-11-25T10:05:00+09:00",
            cause="synthetic", recovery_steps="synthetic",
            rollback_condition="synthetic", outage_observation="synthetic")
        for spec, item in zip(lab.SPECS, data["checks"]):
            item.update(status="PASS", note="SYNTHETIC TEST; not live")
            text="SYNTHETIC TEST\\n" + spec["command"] + "\\n" + "sample output"
            if "neighbors-" in spec["id"]:
                ids=[v for k,v in lab.RID.items() if k!=spec["device"]]
                if spec["stage"] == "fault": ids=["1.1.1.1"]
                if spec["stage"] == "failover": ids=["3.3.3.3"]
                text += "\\n" + "\\n".join(
                    f"{ip} 1 FULL/DR 00:00:31 10.0.0.1 Gi0/1" for ip in ids)
            path=lab.inside(self.session,spec["file"])
            path.write_text(text,encoding="utf-8")
        (self.session/"topology.pkt").write_bytes(b"SYNTHETIC NOT A PACKET TRACER FILE")
        (self.session/"session.json").write_text(json.dumps(data),encoding="utf-8")
        bundle=module.convert(self.session)
        row=bundle["records"][0]
        self.assertEqual(row["verification"], "SELF_REPORTED")
        self.assertFalse(row["payload"]["independent_verification"])
        self.assertEqual(row["payload"]["self_reported_passed"], len(lab.SPECS))
        self.assertEqual(row["payload"]["result"], "SELF_REPORTED_COMPLETE")

if __name__=="__main__":
    unittest.main()
