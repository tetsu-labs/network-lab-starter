import unittest
from unittest.mock import patch
import socket
import json
import os
import subprocess
import sys
import doctor
from incident_triage import build_report

class Integration(unittest.TestCase):
    def test_labs(self):
        rows=doctor.labs()
        self.assertEqual(len(rows),10)
        self.assertEqual(len({r["id"] for r in rows}),10)
        self.assertTrue(all(r["source"]=="simulation" for r in rows))
    def test_log_contract(self):
        r=build_report([{"timestamp":"2026-12-11T00:00:00Z","host":"R1","severity":"CRITICAL","message":"OSPF neighbor down"}])
        self.assertEqual(r["events"][0]["category"],"OSPF_NEIGHBOR_DOWN")
        self.assertEqual(r["events"][0]["status"],"UNVERIFIED")
    @patch("doctor.command",return_value={"status":"UNKNOWN"})
    @patch("doctor.socket.getaddrinfo",side_effect=socket.gaierror("test"))
    def test_dns_failure(self,dns,cmd):
        r=doctor.diagnose("example.invalid",443)
        self.assertEqual(r["dns"]["status"],"FAIL")
        self.assertEqual(r["tcp"]["status"],"UNKNOWN")
    @patch("doctor.command",return_value={"status":"OK"})
    @patch("doctor.socket.getaddrinfo",return_value=[(2,1,6,"",("127.0.0.1",443))])
    @patch("doctor.socket.socket")
    def test_tcp_failure(self,conn,dns,cmd):
        conn.return_value.__enter__.return_value.connect.side_effect = ConnectionRefusedError("test")
        self.assertEqual(doctor.diagnose("localhost",443)["tcp"]["status"],"FAIL")
        dns.assert_called_once()
    @patch("doctor.command")
    def test_invalid_ports(self, cmd):
        for port in (0, -1, 65536, True, "443", 1.5):
            with self.subTest(port=port), self.assertRaises(ValueError):
                doctor.diagnose("localhost", port)
        cmd.assert_not_called()

    @patch("doctor.command", return_value={"status":"OK"})
    @patch("doctor.socket.getaddrinfo", return_value=[(2,1,6,"",("127.0.0.1",443))])
    @patch("doctor.socket.socket")
    def test_tcp_success(self, conn, dns, cmd):
        r = doctor.diagnose("localhost",443)
        self.assertEqual(r["dns"]["status"],"OK")
        self.assertEqual(r["tcp"]["status"],"OK")
        self.assertIn("application health unverified", r["guidance"])
        conn.return_value.__enter__.return_value.connect.assert_called_once_with(("127.0.0.1",443))
        dns.assert_called_once()

    @patch("doctor.command", return_value={"status":"OK"})
    @patch("doctor.socket.getaddrinfo", return_value=[
        (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("::1",443,0,0)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1",443)),
    ])
    @patch("doctor.socket.socket")
    def test_address_fallback(self, conn, dns, cmd):
        conn.return_value.__enter__.return_value.connect.side_effect = [OSError("unreachable"), None]
        r = doctor.diagnose("localhost",443)
        self.assertEqual(r["tcp"]["status"],"OK")
        self.assertEqual([a["status"] for a in r["tcp"]["attempts"]],["FAIL","OK"])
        dns.assert_called_once()

    @patch("doctor.command", return_value={"status":"OK"})
    @patch("doctor.socket.getaddrinfo", return_value=[])
    def test_empty_resolution(self, dns, cmd):
        self.assertEqual(doctor.diagnose("localhost",443)["tcp"]["status"],"UNKNOWN")

    def test_cli_unicode_with_legacy_stdout(self):
        env = dict(os.environ, PYTHONIOENCODING="cp1252:strict")
        completed = subprocess.run(
            [sys.executable, doctor.__file__, "labs"],
            env=env, capture_output=True, timeout=20, check=True,
        )
        rows = json.loads(completed.stdout.decode("utf-8"))
        self.assertEqual(rows, doctor.labs())
        self.assertTrue(any(not row["title"].isascii() for row in rows))

    def test_invalid_host(self):
        with self.assertRaises(ValueError): doctor.diagnose("bad host",443)

if __name__=="__main__": unittest.main()
