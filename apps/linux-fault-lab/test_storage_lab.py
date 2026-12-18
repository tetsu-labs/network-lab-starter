import unittest,tempfile,subprocess
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from faultlab import setup,check,cleanup,load
import storage_lab as s
class StorageTests(unittest.TestCase):
 def test_local(self):
  for k in s.LOCAL:
   with self.subTest(k=k), tempfile.TemporaryDirectory() as tmp:
    session=setup(Path(tmp),k); _,w,m=load(session); self.assertFalse(check(session)['passed'])
    subprocess.run(['bash','-ec','du -ab data; find data -type f -name "cache-*" -delete'],cwd=w,check=True,stdout=subprocess.DEVNULL)
    self.assertTrue(check(session)['passed']); (w/'data'/'important.txt').unlink(); self.assertFalse(check(session)['passed'])
 def test_docker_model(self):
  for k in s.DOCKER:
   with self.subTest(k=k), tempfile.TemporaryDirectory() as tmp:
    full=True; ident='abcdef012345'; created=True; token=''
    def run(*args,**kw):
     if args[0]=='compose': return SimpleNamespace(returncode=0,stdout='')
     if args[0]=='ps': return SimpleNamespace(returncode=0,stdout=ident if created else '')
     if args[0]=='rm': return SimpleNamespace(returncode=0,stdout='')
     if args[0]=='exec':
      if args[2]=='df':
       avail=0 if full and args[3]==('-Pk' if k=='docker-space' else '-Pi') else 1000
       return SimpleNamespace(returncode=0,stdout=f'Filesystem Total Used Available Use% Mounted\ntmpfs 1000 1000 {avail} 100% /tmp\n')
      if args[2]=='cat': return SimpleNamespace(returncode=0,stdout='KEEP:'+token+'\n')
      if args[2]=='sh' and args[3]=='-ec': return SimpleNamespace(returncode=0,stdout='')
      return SimpleNamespace(returncode=1,stdout='')
     raise AssertionError(args)
    with patch.object(s.d,'available',return_value=True),patch.object(s.d,'run',side_effect=run):
     session=setup(Path(tmp),k); _,w,m=load(session); token=m['token']; self.assertFalse(check(session)['passed']); full=False; self.assertTrue(check(session)['passed']); created=False; self.assertFalse(check(session)['passed'])
 def test_config(self):
  c=s.cfg({'token':'0123456789'},'docker-space')['services']['web']; self.assertEqual(c['tmpfs'],['/tmp:size=4m,nr_inodes=128,mode=1777']); self.assertEqual(c['network_mode'],'none'); self.assertNotIn('volumes',c); self.assertTrue(c['read_only'])
