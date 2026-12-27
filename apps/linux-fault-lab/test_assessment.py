import unittest,tempfile,random
from pathlib import Path
from unittest.mock import patch
import assessment as a
class AssessmentTests(unittest.TestCase):
 def test_selection(self):
  for seed in range(1000):
   q=a.select(set(),random.Random(seed)); self.assertEqual(len(set(q)),10); self.assertEqual(set(a.POOL[k] for k in q),set(a.GROUPS)); self.assertFalse(set(q)&set(a.select(set(q),random.Random(seed))))
  with self.assertRaises(ValueError): a.select(set(a.POOL))
 def test_real(self):
  with tempfile.TemporaryDirectory() as d:
   p=a.start(Path(d)); m=a.read(p); m['queue'][0]='permission'; a.save(p/'exam.json',m); s=a.next_case(p); self.assertEqual(s,a.next_case(p)); (s/'work'/'start.sh').chmod(0o700); self.assertTrue(a.submit(p)['passed']); self.assertIn('1/10',a.report(p))
 def test_threshold(self):
  with tempfile.TemporaryDirectory() as d:
   p=a.start(Path(d)); m=a.read(p); m['queue']=['permission']*10; a.save(p/'exam.json',m)
   for i in range(10):
    s=a.next_case(p); (s/'work'/'start.sh').chmod(0o700)
    if i==8:
     state=s/'state.json'; v=a.lab.load(s)[2]; v['hints']=1; a.save(state,v)
    r=a.submit(p,skip=i==9); self.assertEqual(r['passed'],i<8)
   self.assertIn('判定: 合格',a.report(p)); self.assertIn('8/10',a.report(p))
   with self.assertRaises(ValueError): a.next_case(p)
 def test_timeout(self):
  with tempfile.TemporaryDirectory() as d:
   p=a.start(Path(d)); m=a.read(p); m['queue'][0]='permission'; a.save(p/'exam.json',m); s=a.next_case(p)
   with patch.object(a.lab,'check',return_value={'passed':True,'seconds':1801,'hints':0}): self.assertFalse(a.submit(p)['passed'])


class TimingTests(unittest.TestCase):
 def test_diagnosis_and_recovery(self):
  with tempfile.TemporaryDirectory() as d:
   p=a.start(Path(d)); m=a.read(p); m['queue'][0]='permission'; a.save(p/'exam.json',m)
   s=a.next_case(p)
   (s/'terminal.log').write_text('synthetic test output')
   a.attach_log(p)
   a.log_event(p,'note','ls -l start.sh: missing executable bit')
   a.log_event(p,'diagnosis','permission')
   with self.assertRaises(ValueError): a.log_event(p,'diagnosis','link')
   (s/'work'/'start.sh').chmod(0o700)
   r=a.submit(p)
   self.assertTrue(r['timed_pass']); self.assertIsNotNone(r['diagnosis_seconds']); self.assertIsNotNone(r['recovery_seconds'])
   self.assertEqual(len(r['transcript']['sha256']),64); self.assertEqual(len(r['events']),2); self.assertNotIn('events',a.read(p))
 def test_wrong_and_unrestored(self):
  with tempfile.TemporaryDirectory() as d:
   p=a.start(Path(d)); m=a.read(p); m['queue'][0]='permission'; a.save(p/'exam.json',m)
   a.next_case(p); a.log_event(p,'diagnosis','link')
   r=a.submit(p); self.assertFalse(r['timed_pass']); self.assertIsNone(r['diagnosis_seconds']); self.assertIsNone(r['recovery_seconds'])

 def test_modified_transcript(self):
  with tempfile.TemporaryDirectory() as d:
   p=a.start(Path(d)); m=a.read(p); m['queue'][0]='permission'; a.save(p/'exam.json',m)
   session=a.next_case(p); f=session/'terminal.log';f.write_text('test output');a.attach_log(p)
   f.write_text('changed test output')
   with self.assertRaises(ValueError): a.submit(p)
   self.assertIsNotNone(a.read(p)['active']);self.assertEqual(a.read(p)['results'],[])
   a.attach_log(p);self.assertFalse(a.submit(p)['passed'])

if __name__=='__main__': unittest.main()
