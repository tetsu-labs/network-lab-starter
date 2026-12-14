import http.client
import json
import unittest
from unittest.mock import Mock,patch
from filebridge_live_smoke import request,require, PAYLOAD_SIZE

class FileBridgeSmokeContractTests(unittest.TestCase):
    @patch("filebridge_live_smoke.http.client.HTTPConnection")
    def test_fixed_loopback_and_session(self, factory):
        conn=factory.return_value
        response=conn.getresponse.return_value
        response.status=200
        response.read.return_value=b'{}'
        response.getheader.return_value="ifb_session=fixture"
        raw,cookie=request(8765,"POST","/api/login",body={"code":"12345678"})
        factory.assert_called_once_with("127.0.0.1",8765,timeout=10)
        self.assertEqual(raw,b'{}')
        self.assertEqual(cookie,"ifb_session=fixture")
        self.assertEqual(conn.request.call_args.kwargs["headers"]["X-IFB-Request"],"1")
        conn.close.assert_called_once()

    @patch("filebridge_live_smoke.http.client.HTTPConnection")
    def test_bounded_response(self,factory):
        conn=factory.return_value
        response=conn.getresponse.return_value
        response.status=200
        response.read.return_value=b"x"*11
        with self.assertRaisesRegex(RuntimeError,"exceeds limit"):
            request(8765,"GET","/api/diagnostics",limit=10)
        response.read.assert_called_once_with(11)
        conn.close.assert_called_once()

    @patch("filebridge_live_smoke.http.client.HTTPConnection")
    def test_unexpected_status_does_not_emit_body(self,factory):
        response=factory.return_value.getresponse.return_value
        response.status=403
        with self.assertRaisesRegex(RuntimeError,"403"):
            request(8765,"GET","/api/diagnostics")
        response.read.assert_not_called()

    def test_payload_limit(self):
        self.assertEqual(PAYLOAD_SIZE,4194304)
        with self.assertRaises(RuntimeError):
            require(False,"fixture failed")
