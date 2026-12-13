import unittest
from unittest.mock import Mock, patch
from network_checks import gateway_checks, local_port

class NetworkChecksTests(unittest.TestCase):
    def inventory(self, kind, gateways):
        return {"environment":kind,"default_routes":{"values":[{"gateway":g} for g in gateways]}}

    def test_windows_gateway(self):
        cmd = Mock(return_value={"status":"OK"})
        result = gateway_checks(self.inventory("windows",["192.168.1.1","192.168.1.1"]),cmd)
        self.assertEqual(result["status"],"OK")
        cmd.assert_called_once_with(["ping","-4","-n","1","-w","1500","192.168.1.1"])

    def test_linux_no_reply(self):
        cmd = Mock(return_value={"status":"UNKNOWN","returncode":1})
        result = gateway_checks(self.inventory("wsl",["10.0.0.1"]),cmd)
        self.assertEqual(result["status"],"UNKNOWN")
        cmd.assert_called_once_with(["ping","-4","-c","1","-W","2","10.0.0.1"])

    def test_invalid_and_scoped_gateway(self):
        cmd = Mock()
        result = gateway_checks(self.inventory("linux",[None,"bad","0.0.0.0","fe80::1"]),cmd)
        cmd.assert_not_called()
        self.assertEqual(result["results"][0]["status"],"UNKNOWN")

    @patch("network_checks.socket.socket")
    def test_local_port(self, sock):
        sock.return_value.__enter__.return_value.connect.side_effect = [None,ConnectionRefusedError()]
        self.assertEqual([r["status"] for r in local_port(443)["results"]],["OK","FAIL"])

    def test_invalid_port(self):
        with self.assertRaises(ValueError):
            local_port(0)
