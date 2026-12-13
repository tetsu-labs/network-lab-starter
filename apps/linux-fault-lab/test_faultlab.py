import tempfile, unittest
from pathlib import Path
from faultlab import setup, check, load, CASES, git
class LabTest(unittest.TestCase):
 def test_all(self):
  with tempfile.TemporaryDirectory() as d:
   for k in (k for k in CASES if k not in ('chain-upstream','chain-route','chain-double','cpu','memory','service','port','docker-stop','docker-config','docker-response','dns-record','dns-missing','space','inode','docker-space','docker-inode')):
    with self.subTest(case=k):
     s=setup(Path(d),k); _,w,m=load(s); t=m['token']; self.assertFalse(check(s)['passed'])
     if k in ('permission','compound'): (w/'start.sh').chmod(0o700)
     if k in ('link','compound'): (w/'current.txt').unlink(); (w/'current.txt').symlink_to('release-'+t+'.txt')
     if k=='newline': p=w/'start.sh'; p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
     if k=='config': (w/'config.json').write_text('{"enabled":true,"port":8080}')
     if k=='restore': (w/'data.txt').write_bytes((w/'backup.txt').read_bytes())
     if k=='log': (w/'errors.txt').write_text(f'ERROR {t}\nERROR failed\n')
     if k=='directory': (w/'uploads').chmod(0o700)
     if k=='checksum': (w/'payload.txt').write_bytes((w/'reference.txt').read_bytes())
     if k=='git': git(w,'restore','config.txt')
     self.assertTrue(check(s)['passed']); print(k, 'PASS')
if __name__=='__main__': unittest.main(verbosity=2)
