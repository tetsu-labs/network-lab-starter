import tempfile, subprocess, unittest
from pathlib import Path
from faultlab import setup, check, load, CASES
COMMANDS={
 'permission':'chmod u+x start.sh; ./start.sh',
 'newline':"sed -i 's/\\r$//' start.sh; ./start.sh",
 'link':'ln -sfn release-*.txt current.txt; cat current.txt',
 'compound':'chmod u+x start.sh; ln -sfn release-*.txt current.txt; ./start.sh; cat current.txt',
 'config':"printf '%s\\n' '{\"enabled\":true,\"port\":8080}' > config.json; python3 -m json.tool config.json",
 'restore':'cp backup.txt data.txt; cmp backup.txt data.txt',
 'log':"grep '^ERROR ' app.log > errors.txt; cat errors.txt",
 'directory':'chmod u+w uploads; touch uploads/test; rm uploads/test',
 'checksum':'cp reference.txt payload.txt; sha256sum -c SHA256SUMS',
 'git':'git diff; git restore config.txt; git diff --exit-code',
}
class RealCommands(unittest.TestCase):
 def test_commands(self):
  with tempfile.TemporaryDirectory() as d:
   for k in COMMANDS:
    with self.subTest(case=k):
     s=setup(Path(d),k); _,w,_=load(s); self.assertFalse(check(s)['passed']); r=subprocess.run(['bash','-ec',COMMANDS[k]],cwd=w,capture_output=True,text=True,timeout=10); self.assertEqual(r.returncode,0,r.stderr); self.assertTrue(check(s)['passed']); print(k,'PASS')
if __name__=='__main__': unittest.main(verbosity=2)
