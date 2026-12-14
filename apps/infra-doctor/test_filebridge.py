import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from filebridge import MAX_BYTES, import_diagnostics


class FileBridgeTests(unittest.TestCase):
    def test_diagnostics_contract(self):
        body = {"time": "2026-12-14T12:00:00.123456789Z", "os": "windows",
                "scheme": "https", "interfaces": [
                    {"name": "Ethernet", "up": True, "addresses": ["192.0.2.5/24", "fe80::1/64"]},
                ], "localTCP": "OK", "windows": {}, "windowsError": "", "lanURLs": []}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.json"
            path.write_text(json.dumps(body), encoding="utf-8-sig")
            result = import_diagnostics(path)
            self.assertEqual(result["source"], "imported-filebridge")
            self.assertEqual(result["observed_at"], body["time"])
            self.assertEqual(result["local_tcp"], "OK")
            self.assertEqual(result["interfaces"], body["interfaces"])
            body["localTCP"] = "connection refused on private address"
            path.write_text(json.dumps(body), encoding="utf-8")
            result = import_diagnostics(path)
            self.assertEqual(result["local_tcp"], "UNKNOWN")

    def test_rejects_unrelated_or_oversized_payload(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.json"
            for raw in (b'{"scheme":"https"}', b'[]', b' ' * (MAX_BYTES + 1)):
                with self.subTest(size=len(raw)):
                    path.write_bytes(raw)
                    with self.assertRaises(ValueError):
                        import_diagnostics(path)
