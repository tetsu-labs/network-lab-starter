import json
import tempfile
import subprocess
import sys
from pathlib import Path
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
    def test_invalid_host(self):
        with self.assertRaises(ValueError): doctor.diagnose("bad host",443)

class ExportTests(unittest.TestCase):
    def test_log_export_without_network_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            source=root/'events.jsonl'
            source.write_text(json.dumps({"timestamp":"2026-12-12T12:00:00Z","host":"R1","severity":"CRITICAL","message":"OSPF neighbor down"})+'\n',encoding='utf-8')
            dest=root/'report.json'
            cmd=[sys.executable,str(Path(doctor.__file__)),'logs',str(source),'--out',str(dest)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            raw=dest.read_bytes()
            data=json.loads(raw)
            self.assertEqual(data['source'],'imported-log')
            self.assertEqual(data['events'][0]['status'],'UNVERIFIED')
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            self.assertEqual(dest.read_bytes(),raw)
    def test_invalid_port_does_not_start_network(self):
        with patch('doctor.socket.getaddrinfo') as dns:
            with self.assertRaises(ValueError):doctor.diagnose('localhost',70000)
            dns.assert_not_called()

if __name__=="__main__": unittest.main()

