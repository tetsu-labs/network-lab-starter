import json
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from filesystem_checks import filesystem
from docker_peer import container_peer, PROBE

ID="a"*64

def ok(detail):
    return {"status":"OK","detail":detail}

class CapacityTests(unittest.TestCase):
    @patch("filesystem_checks.os.statvfs",create=True)
    @patch("filesystem_checks.shutil.disk_usage")
    def test_capacity_and_inode_warning(self,disk,stat):
        disk.return_value=SimpleNamespace(total=100,free=9)
        stat.return_value=SimpleNamespace(f_files=100,f_favail=5)
        result=filesystem("/private/path")
        self.assertEqual(result["status"],"WARN")
        self.assertEqual(result["findings"],["LOCAL_CAPACITY_THRESHOLD","LOCAL_INODE_THRESHOLD"])
        self.assertNotIn("/private/path",json.dumps(result))

    @patch("filesystem_checks.os.statvfs",None,create=True)
    @patch("filesystem_checks.shutil.disk_usage")
    def test_missing_inode_support(self,disk):
        disk.return_value=SimpleNamespace(total=100,free=60)
        result=filesystem(".")
        self.assertEqual(result["bytes"]["status"],"OK")
        self.assertEqual(result["status"],"UNKNOWN")

    @patch("filesystem_checks.os.statvfs",create=True)
    @patch("filesystem_checks.shutil.disk_usage")
    def test_unavailable(self,disk,stat):
        disk.side_effect=PermissionError("private")
        stat.side_effect=OSError("private")
        result=filesystem(".")
        self.assertEqual(result["status"],"UNKNOWN")
        self.assertNotIn("private",json.dumps(result))

    def test_real_temp_filesystem(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=filesystem(tmp)
        self.assertIn(result["bytes"]["status"],("OK","WARN"))
        self.assertGreater(result["bytes"]["total"],0)

    def test_threshold(self):
        with self.assertRaises(ValueError):
            filesystem(".",0)

class DockerPeerTests(unittest.TestCase):
    def test_requires_opt_in(self):
        cmd=Mock()
        with self.assertRaises(ValueError):
            container_peer("linux",cmd,ID,"web",80)
        cmd.assert_not_called()

    def test_success_fixed_program(self):
        cmd=Mock(side_effect=[ok("linux"),ok('{"resolution":"OK","tcp":"OK","attempts":1,"secret":"private"}')])
        r=container_peer("wsl",cmd,ID,"web",80,allow_exec=True)
        self.assertEqual(r["status"],"OK")
        self.assertNotIn("private",json.dumps(r))
        self.assertEqual(cmd.call_args.args[0],["docker","--host","unix:///var/run/docker.sock","exec",ID,"python3","-I","-S","-c",PROBE,"web","80"])

    def test_dns_failure(self):
        cmd=Mock(side_effect=[ok("linux"),ok('{"resolution":"FAIL","tcp":"UNKNOWN","attempts":0}')])
        self.assertEqual(container_peer("linux",cmd,ID,"web",80,allow_exec=True)["status"],"FAIL")

    def test_timeout_unknown(self):
        cmd=Mock(side_effect=[ok("linux"),{"status":"UNKNOWN","detail":"secret"}])
        r=container_peer("linux",cmd,ID,"web",80,allow_exec=True)
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertNotIn("secret",json.dumps(r))

    def test_windows_engine_not_linux(self):
        cmd=Mock(return_value=ok("windows"))
        r=container_peer("windows",cmd,ID,"web",80,allow_exec=True)
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertEqual(cmd.call_count,1)

    def test_invalid_arguments(self):
        cmd=Mock()
        for ident,host,port in [("--help","web",80),(ID,"--help",80),(ID,"web;id",80),(ID,"0.0.0.0",80),(ID,"224.0.0.1",80),(ID,"web",0)]:
            with self.subTest(ident=ident,host=host,port=port), self.assertRaises(ValueError):
                container_peer("linux",cmd,ident,host,port,allow_exec=True)
        cmd.assert_not_called()

    def test_bad_output(self):
        cmd=Mock(side_effect=[ok("linux"),ok('{"resolution":"OK","tcp":"OK","attempts":0}')])
        self.assertEqual(container_peer("linux",cmd,ID,"web",80,allow_exec=True)["status"],"UNKNOWN")

    def test_literal(self):
        cmd=Mock(side_effect=[ok("linux"),ok('{"resolution":"LITERAL","tcp":"FAIL","attempts":1}')])
        r=container_peer("linux",cmd,ID,"192.0.2.1",80,allow_exec=True)
        self.assertEqual(r["resolution"],"LITERAL")
        self.assertEqual(r["status"],"FAIL")
