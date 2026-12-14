import unittest
from pathlib import Path
from unittest.mock import Mock

from doctor_gui import operations, run_operation


class GuiDispatchTests(unittest.TestCase):
    def test_gui_reuses_target_diagnostic(self):
        diagnose = Mock(return_value={"source": "live-local"})
        registry = operations(None, diagnose, None, None)
        result = run_operation(registry["宛先のDNS・TCP"], {"host": " example.test ", "port": "443"})
        diagnose.assert_called_once_with("example.test", 443)
        self.assertEqual(result["source"], "live-local")

    def test_files_and_validation(self):
        analyze = Mock()
        registry = operations(None, None, analyze, None)
        run_operation(registry["障害ログの分類"], {"file": "events.jsonl"})
        analyze.assert_called_once_with(Path("events.jsonl"))
        with self.assertRaises(ValueError):
            run_operation(registry["TCPリスナー"], {"port": "65536"})
