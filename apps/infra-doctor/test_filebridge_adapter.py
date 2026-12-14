import json
import tempfile
import unittest
from pathlib import Path
from filebridge_adapter import parse_snapshot, import_snapshot, MAX_BYTES

def snapshot(**changes):
    data={"scheme":"https","localTCP":"OK","interfaces":[{"name":"private","up":True,"addresses":["192.168.1.2/24"]}],
          "windows":{"firewallProfiles":[{"Name":"Private","Enabled":True}]},"lanURLs":["https://private/?code=SECRET"]}
    data.update(changes)
    return data

class FileBridgeAdapterTests(unittest.TestCase):
    def test_clean_snapshot_not_live_verified(self):
        r=parse_snapshot(snapshot())
        self.assertEqual(r["source"],"imported-filebridge")
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertEqual(r["local_tcp"],"OK")

    def test_privacy(self):
        r=parse_snapshot(snapshot(localTCP="private error SECRET"))
        self.assertNotIn("SECRET",json.dumps(r))
        self.assertNotIn("private",json.dumps(r))
        self.assertNotIn("192.168.1.2",json.dumps(r))

    def test_warning(self):
        r=parse_snapshot(snapshot(scheme="http",localTCP="refused",interfaces=[]))
        self.assertEqual(r["status"],"WARN")
        self.assertEqual(len(r["findings"]),3)

    def test_disabled_firewall(self):
        r=parse_snapshot(snapshot(windows={"firewallProfiles":[{"Enabled":False}]}))
        self.assertIn("FIREWALL_PROFILE_DISABLED_REPORTED",r["findings"])

    def test_missing_windows(self):
        self.assertIsNone(parse_snapshot(snapshot(windows=None))["firewall_profiles"])

    def test_invalid_schema(self):
        for data in ([],{},snapshot(interfaces=[{"up":"true"}]),snapshot(scheme="ftp")):
            with self.assertRaises(ValueError):
                parse_snapshot(data)

    def test_file_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"snapshot.json"
            p.write_text(json.dumps(snapshot()),encoding="utf-8")
            self.assertEqual(import_snapshot(p)["local_tcp"],"OK")
            p.write_bytes(b"x"*(MAX_BYTES+1))
            with self.assertRaises(ValueError):
                import_snapshot(p)
            p.write_bytes(b"{")
            with self.assertRaises(ValueError):
                import_snapshot(p)
