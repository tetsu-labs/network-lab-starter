import tempfile, unittest, subprocess, sys, json, socket
from pathlib import Path
from faultlab import setup, check, cleanup, load
import dns_lab
class DNSTest(unittest.TestCase):
 def test_flow(self):
  for k in dns_lab.KINDS:
   with self.subTest(case=k), tempfile.TemporaryDirectory() as d:
    s=setup(Path(d),k); _,w,m=load(s)
    try:
     self.assertFalse(check(s)['passed']); self.assertEqual(dns_lab.query(m['dns_port'],m['dns_name']), 'NXDOMAIN' if k=='dns-missing' else '192.0.2.99')
     self.assertEqual(dns_lab.query(m['dns_port'],m['dns_control']),'192.0.2.10')
     cmd='import json,sys; from pathlib import Path; p=Path("records.json"); r=json.loads(p.read_text()); r[sys.argv[1]]="192.0.2.42"; p.write_text(json.dumps(r))'
     subprocess.run([sys.executable,'-c',cmd,m['dns_name']],cwd=w,check=True)
     self.assertTrue(check(s)['passed']); out=subprocess.check_output([sys.executable,'dns_lab.py','query',str(m['dns_port']),m['dns_name']],cwd=w,text=True); self.assertEqual(out.strip(),'192.0.2.42')
     p=w/'records.json'; records=json.loads(p.read_text()); records.pop(m['dns_control']); p.write_text(json.dumps(records)); self.assertFalse(check(s)['passed'])
     records[m['dns_control']]='192.0.2.10'; p.write_text(json.dumps(records)); self.assertTrue(check(s)['passed'])
     with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock: sock.sendto(b'bad',('127.0.0.1',m['dns_port']))
     self.assertTrue(check(s)['passed']); self.assertGreaterEqual(cleanup(s),1); self.assertFalse(check(s)['passed']); print(k,'PASS')
    finally: cleanup(s)
if __name__=='__main__': unittest.main(verbosity=2)
