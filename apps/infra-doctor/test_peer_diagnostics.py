import unittest
from unittest.mock import Mock
from peer_diagnostics import peer_check, listeners

class PeerTests(unittest.TestCase):
    def test_peer_reuses_diagnose(self):
        diagnose=Mock(return_value={"tcp":{"status":"OK"}})
        result=peer_check("192.168.1.2",443,"wsl",diagnose)
        self.assertEqual(result["status"],"OK")
        diagnose.assert_called_once_with("192.168.1.2",443)

    def test_peer_unknown_platform(self):
        diagnose=Mock()
        self.assertEqual(peer_check("127.0.0.1",443,"linux",diagnose)["status"],"UNKNOWN")
        diagnose.assert_not_called()

    def test_peer_invalid_target(self):
        for host in ("bad","0.0.0.0","224.0.0.1"):
            with self.subTest(host=host),self.assertRaises(ValueError):
                peer_check(host,443,"windows",Mock())

    def test_windows_listener(self):
        cmd=Mock(return_value={"status":"OK","detail":'{"LocalAddress":"0.0.0.0","LocalPort":443,"OwningProcess":42,"ProcessName":"server"}'})
        result=listeners(443,"windows",cmd)
        self.assertTrue(result["in_use"])
        self.assertEqual(result["listeners"][0]["pid"],42)

    def test_linux_owner(self):
        cmd=Mock(return_value={"status":"OK","detail":'LISTEN 0 128 127.0.0.1:443 0.0.0.0:* users:(("server",pid=42,fd=3))'})
        result=listeners(443,"wsl",cmd)
        self.assertEqual(result["listeners"][0]["process"],"server")
        cmd.assert_called_once_with(["ss","-H","-ltnp","sport","=",":443"])

    def test_linux_hidden_owner(self):
        result=listeners(443,"linux",Mock(return_value={"status":"OK","detail":"LISTEN 0 128 *:443 *:*"}))
        self.assertTrue(result["in_use"])
        self.assertIsNone(result["listeners"][0]["pid"])

    def test_empty_and_failure(self):
        self.assertFalse(listeners(443,"windows",Mock(return_value={"status":"OK","detail":""}))["in_use"])
        self.assertEqual(listeners(443,"linux",Mock(return_value={"status":"UNKNOWN"}))["status"],"UNKNOWN")

    def test_malformed_and_invalid_port(self):
        self.assertEqual(listeners(443,"linux",Mock(return_value={"status":"OK","detail":"invalid"}))["status"],"UNKNOWN")
        with self.assertRaises(ValueError):
            listeners(0,"windows",Mock())
