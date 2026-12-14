import unittest
from docker_correlation import topology, runbook

A="a"*64
B="b"*64
N="c"*64

def row(ident, mode="bridge", netid=N):
    return {"id":ident,"state":"running","network":{"status":"OK","mode":mode,
            "attachments":[{"name":"example","network_id":netid}]}}

def report(*rows):
    return {"daemon":{"status":"OK"},"containers":list(rows)}

class DockerCorrelationTests(unittest.TestCase):
    def test_shared_network_never_proves_tcp_or_dns(self):
        p=topology(report(row(A),row(B)))["pairs"][0]
        self.assertEqual(p["condition"],"SHARED_NETWORK_OBSERVED")
        self.assertEqual((p["tcp"],p["dns"]),("UNKNOWN","UNKNOWN"))

    def test_same_name_different_network(self):
        p=topology(report(row(A),row(B,netid="d"*64)))["pairs"][0]
        self.assertEqual(p["condition"],"NO_SHARED_NETWORK_OBSERVED")

    def test_missing_id(self):
        p=topology(report(row(A,netid=None),row(B)))["pairs"][0]
        self.assertEqual(p["condition"],"MEMBERSHIP_UNCONFIRMED")

    def test_special_modes(self):
        for mode,expected in (("none","NETWORK_DISABLED_CONFIGURATION"),("host","SPECIAL_NETWORK_MODE"),("container:abc","SPECIAL_NETWORK_MODE")):
            with self.subTest(mode=mode):
                self.assertEqual(topology(report(row(A,mode),row(B)))["pairs"][0]["condition"],expected)

    def test_incomplete_inventory(self):
        r=report(row(A),{"id":B,"state":"running"})
        self.assertTrue(topology(r)["incomplete"])
        self.assertEqual(topology(r)["pairs"],[])
        r=report(row(A));r["inspection_limited"]=True
        self.assertTrue(topology(r)["incomplete"])

    def test_memory_correlation(self):
        r=row(A)
        r["findings"]=["OOM_KILLED"]
        r["log_summary"]={"findings":[{"code":"MEMORY_ERROR","guidance":"secret"}]}
        out=runbook(report(r))
        self.assertEqual(out["root_cause"],"UNVERIFIED")
        self.assertIn("MEMORY_PRESSURE_CORROBORATED",[x["candidate"] for x in out["tasks"]])
        self.assertNotIn("secret",str(out))

    def test_storage_correlation(self):
        r=row(A)
        r["storage"]={"findings":["READ_ONLY_ROOT_CONFIGURED"]}
        r["log_summary"]={"findings":[{"code":"READ_ONLY_FILESYSTEM"}]}
        self.assertIn("WRITE_PATH_CONFIGURATION_CANDIDATE",[x["candidate"] for x in runbook(report(r))["tasks"]])

    def test_no_invented_findings(self):
        r=row(A)
        r["findings"]=["untrusted string"]
        self.assertEqual(runbook(report(r))["tasks"],[])

    def test_deduplicates_and_prioritizes(self):
        r=row(A)
        r["findings"]=["UNHEALTHY","OOM_KILLED","OOM_KILLED"]
        tasks=runbook(report(r))["tasks"]
        self.assertEqual([x["candidate"] for x in tasks],["OOM_KILLED","UNHEALTHY"])

    def test_daemon_guidance(self):
        r={"findings":["DAEMON_ACCESS_UNCONFIRMED"],"containers":[]}
        self.assertEqual(runbook(r)["tasks"][0]["candidate"],"DAEMON_ACCESS_UNCONFIRMED")
