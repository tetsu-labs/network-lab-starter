import socket
import unittest
from unittest.mock import Mock
from diagnosis_rules import dns_check, bind_conflict

class DiagnosisRulesTests(unittest.TestCase):
    def inventory(self, status="OK"):
        return {"dns_servers":{"status":status,"values":["127.0.0.53"] if status=="OK" else []}}

    def test_dns_success(self):
        resolver=Mock(return_value=[(2,1,6,"",("192.0.2.5",443))])
        r=dns_check("test.example",self.inventory(),["192.0.2.5"],resolver)
        self.assertEqual(r["status"],"OK")
        resolver.assert_called_once_with("test.example",443)

    def test_dns_mismatch(self):
        resolver=Mock(return_value=[(2,1,6,"",("192.0.2.5",443))])
        r=dns_check("test.example",self.inventory(),["192.0.2.6"],resolver)
        self.assertEqual(r["status"],"WARN")
        self.assertIn("EXPECTED_ADDRESS_NOT_RETURNED",r["findings"])

    def test_dns_temporary_failure(self):
        r=dns_check("test.example",self.inventory("UNKNOWN"),resolver=Mock(side_effect=socket.gaierror(socket.EAI_AGAIN,"retry")))
        self.assertEqual(r["status"],"FAIL")
        self.assertIn("TEMPORARY_RESOLUTION_FAILURE",r["findings"])
        self.assertIn("RESOLVER_CONFIGURATION_UNCONFIRMED",r["findings"])

    def test_dns_empty(self):
        self.assertEqual(dns_check("test.example",self.inventory(),resolver=Mock(return_value=[]))["status"],"UNKNOWN")

    def test_dns_literal_rejected(self):
        with self.assertRaises(ValueError):
            dns_check("127.0.0.1",self.inventory(),resolver=Mock())

    def report(self, *addresses, status="OK"):
        return {"status":status,"port":8080,"listeners":[{"address":a,"port":8080,"pid":42} for a in addresses]}

    def test_same_family_wildcard(self):
        r=bind_conflict("127.0.0.1",8080,self.report("0.0.0.0"))
        self.assertEqual(r["status"],"WARN")
        self.assertEqual(r["candidates"][0]["reason"],"SAME_FAMILY_OVERLAP")

    def test_target_wildcard(self):
        self.assertEqual(bind_conflict("0.0.0.0",8080,self.report("127.0.0.1"))["status"],"WARN")

    def test_distinct_interfaces(self):
        self.assertEqual(bind_conflict("192.0.2.1",8080,self.report("127.0.0.1"))["status"],"OK")

    def test_dual_stack(self):
        r=bind_conflict("127.0.0.1",8080,self.report("[::]"))
        self.assertEqual(r["status"],"WARN")
        self.assertTrue(r["incomplete"])

    def test_missing_and_ambiguous(self):
        self.assertEqual(bind_conflict("127.0.0.1",8080,self.report(status="UNKNOWN"))["status"],"UNKNOWN")
        self.assertEqual(bind_conflict("127.0.0.1",8080,self.report("*"))["status"],"WARN")

    def test_port_mismatch(self):
        self.assertEqual(bind_conflict("127.0.0.1",8081,self.report("0.0.0.0"))["status"],"UNKNOWN")
