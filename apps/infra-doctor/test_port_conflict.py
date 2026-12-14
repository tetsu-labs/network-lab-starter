import unittest
from unittest.mock import patch

from peer_diagnostics import port_conflict


class PortConflictTests(unittest.TestCase):
    @patch("peer_diagnostics.listeners")
    def test_listener_overlap_and_uncertainty(self, listeners):
        for listener, target, status, expected in (
            ("0.0.0.0", "127.0.0.1", "OK", "OVERLAP"),
            ("127.0.0.1", "0.0.0.0", "OK", "OVERLAP"),
            ("127.0.0.1", "127.0.0.2", "OK", "NO_LISTENER_OVERLAP_OBSERVED"),
            ("[::]", "127.0.0.1", "OK", "UNKNOWN"),
            ("*", "::1", "OK", "UNKNOWN"),
            (None, "127.0.0.1", "UNKNOWN", "UNKNOWN"),
        ):
            with self.subTest(listener=listener, target=target):
                listeners.return_value = {
                    "status": status, "listeners": [{"address": listener}] if listener else [],
                }
                self.assertEqual(port_conflict(443, target, "linux", None)["assessment"], expected)

    def test_invalid_target(self):
        for target in ("example.com", "224.0.0.1"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                port_conflict(443, target, "linux", None)
