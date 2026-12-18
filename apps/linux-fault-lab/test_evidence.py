import unittest,tempfile
from pathlib import Path
import evidence, faultlab
class EvidenceTest(unittest.TestCase):
    def test_diagnostic(self):
        d={'source':'live-local','target':'private.example','interfaces':{'status':'OK','detail':'secret'},'routes':{'status':'UNKNOWN'},'dns':{'status':'OK','addresses':['10.0.0.1']},'tcp':{'status':'FAIL'}}
        r=evidence.diagnostic(d); self.assertEqual(r['checks']['tcp'],'FAIL'); self.assertNotIn('private.example',str(r)); self.assertNotIn('10.0.0.1',str(r)); self.assertNotIn('secret',str(r))
    def test_reject(self):
        for d in ({'source':'simulation'},{'source':'live-local'},[]):
            with self.assertRaises(ValueError): evidence.diagnostic(d)
    def test_session(self):
        with tempfile.TemporaryDirectory() as t:
            s=faultlab.setup(Path(t),'permission'); r=evidence.session(s); self.assertEqual(r['checks']['restoration'],'FAIL'); (s/'work'/'start.sh').chmod(0o700); self.assertEqual(evidence.session(s)['checks']['restoration'],'OK'); self.assertEqual(r['source'],'training')
    def test_exam(self):
        import assessment
        with tempfile.TemporaryDirectory() as t:
            p=assessment.start(Path(t)); r=evidence.exam(p); self.assertEqual(r['checks']['assessment'],'UNKNOWN'); self.assertEqual(r['completed'],0)
