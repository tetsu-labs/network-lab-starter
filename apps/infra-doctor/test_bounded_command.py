import sys
import unittest
from bounded_command import command

class BoundedCommandTests(unittest.TestCase):
    def run_python(self, code, **kwargs):
        return command([sys.executable,"-I","-c",code],**kwargs)

    def test_normal_output(self):
        r=self.run_python("print('hello')")
        self.assertEqual(r["status"],"OK")
        self.assertEqual(r["detail"].strip(),"hello")

    def test_exact_limit(self):
        r=self.run_python("import sys; sys.stdout.write('x'*64)",max_bytes=64)
        self.assertFalse(r["truncated"])
        self.assertEqual(len(r["detail"]),64)

    def test_over_limit_no_secret(self):
        r=self.run_python("import sys; sys.stdout.write('private-secret'*100000)",max_bytes=128)
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertTrue(r["truncated"])
        self.assertNotIn("private-secret",r["detail"])

    def test_stderr_over_limit(self):
        r=self.run_python("import sys; sys.stderr.write('x'*50000)",max_bytes=128)
        self.assertTrue(r["truncated"])

    def test_timeout(self):
        r=self.run_python("import time; print('secret',flush=True); time.sleep(20)",timeout=0.2)
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertEqual(r["detail"],"command timed out")

    def test_nonzero(self):
        r=self.run_python("import sys; sys.exit(7)")
        self.assertEqual(r["returncode"],7)
        self.assertEqual(r["status"],"UNKNOWN")

    def test_missing_command(self):
        self.assertEqual(command(["infradoctor-nonexistent-fixture-executable"])["status"],"UNKNOWN")

    def test_bad_limit(self):
        with self.assertRaises(ValueError):
            self.run_python("pass",max_bytes=0)
