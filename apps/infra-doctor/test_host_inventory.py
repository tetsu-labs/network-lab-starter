import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from host_inventory import environment, collect, parse_resolv

class InventoryTests(unittest.TestCase):
    def test_environment(self):
        self.assertEqual(environment("Windows", "10"), "windows")
        self.assertEqual(environment("Linux", "5.15-microsoft-standard-WSL2"), "wsl")
        self.assertEqual(environment("Linux", "6.8-generic"), "linux")
        self.assertEqual(environment("Darwin", "24"), "unsupported")

    def test_resolver(self):
        self.assertEqual(parse_resolv("# comment\nnameserver 127.0.0.53\nnameserver ::1\nnameserver bad\nnameserver ::1"), ["127.0.0.53", "::1"])

    def test_windows(self):
        cmd = Mock(side_effect=[
            {"status":"OK","detail":json.dumps([{"ServerAddresses":["192.168.1.1","::1"]}])},
            {"status":"OK","detail":json.dumps({"DestinationPrefix":"0.0.0.0/0","NextHop":"192.168.1.1","InterfaceIndex":3,"RouteMetric":10})}])
        report = collect(cmd, "windows")
        self.assertEqual(report["dns_servers"]["values"], ["192.168.1.1","::1"])
        self.assertEqual(report["default_routes"]["values"][0]["gateway"], "192.168.1.1")

    def test_wsl(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "resolv.conf"
            path.write_text("nameserver 172.20.0.1\n", encoding="utf-8")
            cmd = Mock(side_effect=[{"status":"OK","detail":'[{"dst":"default","gateway":"172.20.0.1","dev":"eth0"}]'},
                                    {"status":"OK","detail":"[]"}])
            report = collect(cmd, "wsl", path)
            self.assertEqual(report["environment"], "wsl")
            self.assertEqual(report["default_routes"]["values"][0]["interface"], "eth0")

    def test_missing_commands(self):
        report = collect(Mock(return_value={"status":"UNKNOWN"}), "windows")
        self.assertEqual(report["dns_servers"]["status"], "UNKNOWN")
        self.assertEqual(report["default_routes"]["status"], "UNKNOWN")

    def test_invalid_json(self):
        report = collect(Mock(return_value={"status":"OK","detail":"not json"}), "windows")
        self.assertEqual(report["default_routes"]["status"], "UNKNOWN")
