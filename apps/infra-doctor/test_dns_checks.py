import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from dns_checks import dns_config
from host_inventory import dns_entries


class DNSConfigTests(unittest.TestCase):
    def test_linux_comments_stub_and_malformed_directives(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "resolv.conf"
            path.write_text(
                "nameserver 127.0.0.53 # stub\nnameserver ::1;local\n"
                "nameserver\nnameserver bad extra\n", encoding="utf-8"
            )
            entries = dns_entries(None, "linux", path)
        with patch("dns_checks.dns_entries", return_value=entries):
            result = dns_config(None)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual([row["address"] for row in result["servers"]], ["127.0.0.53", "::1"])
        self.assertEqual([row["code"] for row in result["findings"]], ["INVALID_NAMESERVER"] * 2)

    @patch("dns_checks.environment", return_value="windows")
    def test_windows_interface_evidence(self, _environment):
        def command(args):
            self.assertIn("Get-DnsClientServerAddress", args[-1])
            return {"status": "OK", "detail": json.dumps([
                {"InterfaceIndex": 4, "ServerAddresses": ["fe80::1%4", "0.0.0.0"]},
                {"InterfaceIndex": 9, "ServerAddresses": []},
            ])}

        result = dns_config(command)
        self.assertEqual(result["status"], "FAIL")
        self.assertEqual(result["findings"], [{
            "code": "UNUSABLE_NAMESERVER_ADDRESS", "address": "0.0.0.0", "interface": 4,
        }])

    def test_unavailable_empty_and_valid_results(self):
        for entries, status, reason in (
            (None, "UNKNOWN", "CONFIG_UNAVAILABLE"),
            ([], "UNKNOWN", "NO_CONFIGURED_NAMESERVERS"),
            ([("127.0.0.54", None)], "OK", None),
        ):
            with self.subTest(entries=entries), patch(
                "dns_checks.dns_entries", return_value=(entries, "test")
            ):
                result = dns_config(None)
                self.assertEqual(result["status"], status)
                self.assertEqual(result["findings"], [{"code": reason}] if reason else [])
