import json, random, subprocess, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch
import faultlab as f
import multi_lab as m
from test_commands import COMMANDS

class MultiTests(unittest.TestCase):
 def test_selection(self):
  rng=random.Random(42)
  for count in (2,3):
   seen=set()
   for _ in range(1000):
    ks=m.choose(count,rng); self.assertEqual(len(ks),count); self.assertEqual(len(set(ks)),count); self.assertEqual(len({next(i for i,g in enumerate(m.GROUPS) if k in g) for k in ks}),count); seen.add(tuple(sorted(ks)))
   self.assertGreater(len(seen),50)
 def test_partial_and_full(self):
  for kinds in [('permission','restore'),('port','config','checksum'),('dns-missing','newline','space')]:
   with self.subTest(kinds=kinds), tempfile.TemporaryDirectory() as d, patch.object(m,'choose',return_value=kinds):
    s=f.setup(Path(d),'multi',len(kinds)); _,w,meta=f.load(s); procs=[]
    try:
     self.assertEqual(f.check(s)['components_passed'],0)
     for i,(k,p) in enumerate(zip(kinds,m.paths(s,meta)),1):
      _,cw,cm=f.load(p); self.assertEqual((w/f'component-{i}').resolve(),cw)
      if k=='port':
       f.cleanup(p); proc=subprocess.Popen(['bash','start.sh'],cwd=cw,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); procs.append(proc)
       for _ in range(30):
        if f.check(p)['passed']: break
        time.sleep(.1)
      elif k=='dns-missing':
       r=cw/'records.json'; records=json.loads(r.read_text()); records[cm['dns_name']]='192.0.2.42'; r.write_text(json.dumps(records))
      elif k=='space': subprocess.run(['find','data','-name','cache-*','-delete'],cwd=cw,check=True)
      else: subprocess.run(['bash','-ec',COMMANDS[k]],cwd=cw,check=True,stdout=subprocess.DEVNULL)
      result=f.check(s); self.assertEqual(result['components_passed'],i); self.assertEqual(result['passed'],i==len(kinds))
     # Regress a repaired fixture; overall result must fail again.
     if 'permission' in kinds: (w/'component-1'/'start.sh').chmod(0o600)
     elif 'config' in kinds: (w/'component-2'/'config.json').write_text('{}')
     else: (w/'component-2'/'start.sh').chmod(0o600)
     self.assertFalse(f.check(s)['passed'])
    finally:
     f.cleanup(s)
     for proc in procs: proc.wait(timeout=5)
 def test_rollback(self):
  with tempfile.TemporaryDirectory() as d, patch.object(m,'choose',return_value=['service','config']):
   made=[]; cleaned=[]
   def setup(base,k):
    if made: raise RuntimeError('injected failure')
    p=f.setup(base,k); made.append(p); return p
   def cleanup(p): cleaned.append(p); return f.cleanup(p)
   with self.assertRaises(RuntimeError): m.setup(Path(d),setup,cleanup,2)
   self.assertEqual(made,cleaned)
