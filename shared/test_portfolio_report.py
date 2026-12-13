import unittest
from evidence_bridge import record, envelope
from portfolio_report import markdown

class PortfolioReportTests(unittest.TestCase):
    def test_simulation_not_presented_as_verified(self):
        r = record("netlab","training-result","INC-01","2026-12-13T10:00:00Z",{"passed":True},"SIMULATED")
        result = markdown(envelope([r]))
        self.assertIn("模擬演習", result)
        self.assertIn("証明しません", result)
        self.assertNotIn("実機合格", result)
    def test_empty_is_honest(self):
        self.assertIn("実績未確認", markdown(envelope([])))
    def test_table_escaping(self):
        r = record("infra-doctor","log-triage","bad|name\nnew","2026-12-13T10:00:00Z",{},"SELF_REPORTED")
        self.assertIn("bad\\|name new", markdown(envelope([r])))
if __name__ == "__main__":
    unittest.main()
