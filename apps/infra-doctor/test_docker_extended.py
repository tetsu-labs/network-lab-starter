import json
import unittest
from unittest.mock import Mock
from docker_extended import resources, published_ports, network, extend_docker

def ok(data):
    return {"status":"OK","detail":json.dumps(data)}

class DockerExtendedTests(unittest.TestCase):
    def test_resource_thresholds(self):
        r=resources(ok({"CPUPerc":"150%","MemPerc":"95%"}))
        self.assertEqual(r["status"],"WARN")
        self.assertEqual(len(r["findings"]),2)

    def test_resource_normal(self):
        self.assertEqual(resources(ok({"CPUPerc":"2.5%","MemPerc":"30%"}))["status"],"OK")

    def test_resource_invalid(self):
        for cpu in ("NaN%","-1%","N/A"):
            self.assertEqual(resources(ok({"CPUPerc":cpu,"MemPerc":"20%"}))["status"],"UNKNOWN")

    def test_publication_wildcard(self):
        r=published_ports({"80/tcp":[{"HostIp":"0.0.0.0","HostPort":"8080"}]})
        self.assertEqual(r["status"],"WARN")
        self.assertEqual(r["bindings"][0]["scope"],"wildcard")

    def test_publication_loopback(self):
        r=published_ports({"80/tcp":[{"HostIp":"::1","HostPort":"8080"}],"53/udp":None})
        self.assertEqual(r["status"],"OK")
        self.assertEqual(r["bindings"][0]["scope"],"loopback")

    def test_publication_invalid(self):
        self.assertEqual(published_ports({"80/tcp":[{"HostIp":"bad","HostPort":"8080"}]})["status"],"UNKNOWN")

    def test_network(self):
        r=network(ok({"mode":"bridge","networks":{"bridge":{"IPAddress":"172.17.0.2","Gateway":"172.17.0.1","Aliases":["private"]}}}))
        self.assertEqual(r["status"],"OK")
        self.assertNotIn("private",json.dumps(r))

    def test_host_network(self):
        self.assertEqual(network(ok({"mode":"host","networks":{}}))["status"],"WARN")

    def test_network_unknown(self):
        self.assertEqual(network(ok({"mode":"bridge","networks":None}))["status"],"UNKNOWN")

    def test_extend_no_repeat_listing(self):
        ident="a"*64
        report={"status":"OK","daemon":{"status":"OK"},"containers":[{"id":ident,"state":"running","status":"OK","ports":{}}]}
        cmd=Mock(side_effect=[ok({"CPUPerc":"99%","MemPerc":"10%"}),ok({"mode":"bridge","networks":{}})])
        r=extend_docker(report,"linux",cmd)
        self.assertEqual(r["status"],"WARN")
        self.assertEqual(cmd.call_count,2)
        self.assertEqual(cmd.call_args_list[0].args[0][-1],ident)

    def test_no_probe_stopped(self):
        cmd=Mock()
        report={"status":"UNKNOWN","daemon":{"status":"OK"},"containers":[{"id":"b"*64,"state":"exited","status":"UNKNOWN"}]}
        extend_docker(report,"linux",cmd)
        cmd.assert_not_called()

    def test_failed_probe_preserves_warning(self):
        cmd=Mock(return_value={"status":"UNKNOWN"})
        report={"status":"WARN","daemon":{"status":"OK"},"containers":[{"id":"a"*64,"state":"running","status":"WARN","ports":{}}]}
        self.assertEqual(extend_docker(report,"linux",cmd)["status"],"WARN")
