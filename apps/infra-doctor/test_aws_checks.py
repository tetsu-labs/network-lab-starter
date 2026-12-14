import json
import unittest
from unittest.mock import Mock

from aws_checks import subnet_status


class AwsTests(unittest.TestCase):
    def test_subnet_capacity_and_state(self):
        identifier = "subnet-12345678"
        response = {"id": identifier, "state": "pending", "available_ipv4": 0, "cidr": "10.0.0.0/24"}
        command = Mock(return_value={"status": "OK", "detail": json.dumps([response])})
        result = subnet_status("ops", "ap-northeast-1", identifier, command)
        self.assertEqual(result["status"], "WARN")
        self.assertEqual(result["findings"], ["SUBNET_PENDING", "IPV4_CAPACITY_EXHAUSTED"])
        self.assertEqual(command.call_args.args[0][:3], ["aws", "ec2", "describe-subnets"])
        self.assertEqual(command.call_args.kwargs["env"]["AWS_IGNORE_CONFIGURED_ENDPOINT_URLS"], "true")
        command.return_value["detail"] = json.dumps([{**response, "state": "available", "cidr": None}])
        self.assertEqual(subnet_status("ops", "ap-northeast-1", identifier, command)["status"], "OK")

    def test_invalid_input_and_failure(self):
        command = Mock(return_value={"status": "UNKNOWN", "detail": "private credential output"})
        with self.assertRaises(ValueError):
            subnet_status("--debug", "ap-northeast-1", "subnet-12345678", command)
        command.assert_not_called()
        result = subnet_status("ops", "ap-northeast-1", "subnet-12345678", command)
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertNotIn("private", str(result))
