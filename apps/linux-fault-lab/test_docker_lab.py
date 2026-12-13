import json, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import docker_lab as d
from faultlab import setup,check,cleanup

def result(text='',code=0): return SimpleNamespace(stdout=text,returncode=code)
class DockerTests(unittest.TestCase):
 def test_config_safety(self):
  for kind in d.KINDS:
   cfg=d.config({'token':'0123456789'},kind)['services']['web']
   self.assertEqual(cfg['network_mode'],'none'); self.assertTrue(cfg['read_only']); self.assertEqual(cfg['cap_drop'],['ALL']); self.assertNotIn('ports',cfg); self.assertNotIn('volumes',cfg); self.assertNotIn('privileged',cfg)
 def test_flow(self):
  for kind in d.KINDS:
   with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
    running=False; created=False; response=''; ident='abcdef012345'; token=''
    def fake(*args,**kw):
     nonlocal running,created,response,token
     if args[0]=='compose':
      cfg=Path(args[4]); token=cfg.parent.parent.joinpath('state.json').exists() and json.loads(cfg.parent.parent.joinpath('state.json').read_text())['token'] or ''
      try: data=json.loads(cfg.read_text())
      except ValueError: return result(code=1)
      token=data['services']['web']['labels']['io.faultlab.session']; command=args[5]
      if command=='up': created=running=True; response='broken' if 'printf %s broken' in data['services']['web']['command'][2] else 'app:'+token
      if command=='stop': running=False
      return result()
     if args[0]=='ps': return result(ident if created else '')
     if args[0]=='inspect': return result(json.dumps([{'State':{'Running':running},'Config':{'Labels':{'com.docker.compose.service':'web'}}}]))
     if args[0]=='exec': return result(response)
     if args[0]=='rm': created=running=False; return result()
     raise AssertionError(args)
    with patch.object(d,'available',return_value=True),patch.object(d,'run',side_effect=fake):
     s=setup(Path(tmp),kind); self.assertFalse(check(s)['passed']); m=json.loads((s/'state.json').read_text()); w=s/'work'; (w/'compose.yaml').write_text(json.dumps(d.config(m,'docker-stop'))); d.compose(w,m,'up','-d'); self.assertTrue(check(s)['passed']); self.assertEqual(cleanup(s),1); self.assertFalse(check(s)['passed'])
 def test_missing_docker(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(d,'available',return_value=False):
   with self.assertRaises(RuntimeError): setup(Path(tmp),'docker-stop')
   self.assertEqual(list(Path(tmp).iterdir()),[])
 def test_invalid_token(self):
  with self.assertRaises(ValueError): d.project({'token':'../other'})
if __name__=='__main__': unittest.main(verbosity=2)
