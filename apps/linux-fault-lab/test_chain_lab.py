import json, subprocess, tempfile, time, unittest
from pathlib import Path
import faultlab as f
import chain_lab as c
class ChainTests(unittest.TestCase):
 def test_recovery(self):
  for k in c.KINDS:
   with self.subTest(k=k), tempfile.TemporaryDirectory() as d:
    s=f.setup(Path(d),k); _,w,m=f.load(s); proc=None
    try:
     self.assertFalse(f.check(s)['passed']); self.assertEqual(c.request(m['frontend_port'])[0],503)
     if k!='chain-route':
      proc=subprocess.Popen(['bash','start-backend.sh'],cwd=w,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
      for _ in range(60):
       if c.check(w,m)['backend']: break
       time.sleep(.05)
      self.assertTrue(c.check(w,m)['backend'])
     if k=='chain-double': self.assertFalse(f.check(s)['passed'])
     if k!='chain-upstream':
      subprocess.run(['cp','contract.json','route.tmp'],cwd=w,check=True)
      subprocess.run(['python3','-c','import json; from pathlib import Path; p=Path("route.tmp"); d=json.loads(p.read_text()); Path("route.json").write_text(json.dumps({"backend_port":d["backend_port"]})); p.unlink()'],cwd=w,check=True)
     self.assertTrue(f.check(s)['passed']); self.assertEqual(c.request(m['frontend_port'])[0],200)
     (w/'route.json').write_text('{"backend_port":0}'); self.assertFalse(f.check(s)['passed']); self.assertEqual(c.request(m['frontend_port'])[0],503)
    finally:
     f.cleanup(s)
     if proc: proc.wait(timeout=5)
    self.assertFalse(f.check(s)['passed'])
