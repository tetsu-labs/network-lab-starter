import tempfile, subprocess, unittest, time, os, signal
from pathlib import Path
from faultlab import setup, check, load, cleanup
class ServiceTests(unittest.TestCase):
 def test_service_and_port(self):
  with tempfile.TemporaryDirectory() as d:
   for kind in ('service','port'):
    with self.subTest(kind=kind):
     s=setup(Path(d),kind); _,w,m=load(s); proc=None
     try:
      self.assertFalse(check(s)['passed'])
      if kind=='port':
       self.assertIn('Address already in use',(w/'service.log').read_text())
       self.assertGreaterEqual(cleanup(s),1)
       time.sleep(.5)
      proc=subprocess.Popen(['bash','start.sh'],cwd=w,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
      for _ in range(40):
       if check(s)['passed']: break
       time.sleep(.1)
      self.assertTrue(check(s)['passed']); self.assertGreaterEqual(cleanup(s),1); proc.wait(timeout=5); self.assertFalse(check(s)['passed']); print(kind,'PASS')
     finally:
      cleanup(s)
      if proc and proc.poll() is None: proc.terminate(); proc.wait(timeout=5)
if __name__=='__main__': unittest.main(verbosity=2)
