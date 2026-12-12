import unittest
from unittest.mock import patch
import socket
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
    @patch("doctor.socket.create_connection",side_effect=ConnectionRefusedError("test"))
    def test_tcp_failure(self,conn,dns,cmd):
        self.assertEqual(doctor.diagnose("localhost",443)["tcp"]["status"],"FAIL")
    @patch("doctor.command")
    def test_invalid_ports(self, cmd):
        for port in (0, -1, 65536, True, "443", 1.5):
            with self.subTest(port=port), self.assertRaises(ValueError):
                doctor.diagnose("localhost", port)
        cmd.assert_not_called()

    @patch("doctor.command", return_value={"status":"OK"})
    @patch("doctor.socket.getaddrinfo", return_value=[(2,1,6,"",("127.0.0.1",443))])
    @patch("doctor.socket.create_connection")
    def test_tcp_success(self, conn, dns, cmd):
        r = doctor.diagnose("localhost",443)
        self.assertEqual(r["dns"]["status"],"OK")
        self.assertEqual(r["tcp"]["status"],"OK")
        self.assertIn("application health unverified", r["guidance"])
        conn.assert_called_once_with(("localhost",443),timeout=4)

    def test_invalid_host(self):
        with self.assertRaises(ValueError): doctor.diagnose("bad host",443)

if __name__=="__main__": unittest.main()
