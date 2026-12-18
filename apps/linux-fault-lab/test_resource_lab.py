import os, signal, tempfile, time, unittest
from pathlib import Path
import faultlab
class ResourceTest(unittest.TestCase):
 def test_resources(self):
  with tempfile.TemporaryDirectory() as d:
   for k in ('cpu','memory'):
    s=faultlab.setup(Path(d),k)
    try:
     _,w,m=faultlab.load(s)
     self.assertFalse(faultlab.check(s)['passed'])
     self.assertTrue(faultlab.resource_lab.matches(w,m))
     os.kill(m['resource_pid'],signal.SIGTERM)
     faultlab._children[str(s)].wait(timeout=5)
     self.assertTrue(faultlab.check(s)['passed'])
    finally: faultlab.cleanup(s)
 def test_cleanup(self):
  with tempfile.TemporaryDirectory() as d:
   s=faultlab.setup(Path(d),'cpu')
   try: self.assertEqual(faultlab.cleanup(s),1); self.assertEqual(faultlab.cleanup(s),0)
   finally: faultlab.cleanup(s)
