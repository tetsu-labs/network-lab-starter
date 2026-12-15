"""Release packaging tests, using committed source only."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from package_netlab import build, verify

class ReleaseTest(unittest.TestCase):
    def test_reproducible_and_scoped(self):
        with tempfile.TemporaryDirectory() as d:
            p,q=Path(d)/"a.zip",Path(d)/"b.zip"
            m=build(p)
            build(q)
            self.assertEqual(hashlib.sha256(p.read_bytes()).digest(),hashlib.sha256(q.read_bytes()).digest())
            self.assertIn("dist/index.html",m["files"])
            self.assertEqual(m["verification"],"NOT_ATTESTED_BY_PACKAGER")
            self.assertTrue(all(n.startswith("dist/") or n.startswith("docs/") for n in m["files"]))
            self.assertNotIn("records.json",m["files"])
            self.assertEqual(verify(p),m)
            with ZipFile(p,"a") as z:
                z.writestr("unexpected.json","{}")
            with self.assertRaises(ValueError):
                verify(p)
    def test_revision_check(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.zip"
            build(p)
            with self.assertRaises(ValueError):
                verify(p,"not-the-revision")

if __name__=="__main__":
    unittest.main()
