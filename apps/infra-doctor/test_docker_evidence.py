import json
import unittest
from unittest.mock import Mock
from docker_evidence import summarize_logs, storage_metadata, add_evidence, STORAGE_FORMAT

def ok(detail):
    return {"status":"OK","detail":detail}

class DockerEvidenceTests(unittest.TestCase):
    def test_log_counts_and_no_secret(self):
        r=summarize_logs(ok("token=PRIVATE_SECRET connection refused\nconnection refused\nno space left on device"))
        self.assertEqual(r["status"],"WARN")
        counts={f["code"]:f["matching_lines"] for f in r["findings"]}
        self.assertEqual(counts,{"DISK_FULL":1,"CONNECTION_REFUSED":2})
        self.assertNotIn("PRIVATE_SECRET",json.dumps(r))

    def test_log_no_matches(self):
        self.assertEqual(summarize_logs(ok("started"))["status"],"OK")

    def test_log_empty(self):
        self.assertEqual(summarize_logs(ok(""))["status"],"UNKNOWN")

    def test_log_failure_and_truncation(self):
        for probe in ({"status":"UNKNOWN","detail":"PRIVATE_SECRET"},
                      {"status":"OK","truncated":True,"detail":"PRIVATE_SECRET"}):
            r=summarize_logs(probe)
            self.assertEqual(r["status"],"UNKNOWN")
            self.assertNotIn("PRIVATE_SECRET",json.dumps(r))

    def test_storage_selected_fields(self):
        r=storage_metadata(ok(json.dumps({"size_rw":123,"size_rootfs":456,"root_read_only":True,
            "mounts":[{"type":"volume","rw":True,"Source":"/private/path"},{"type":"bind","rw":False}]})))
        self.assertEqual(r["status"],"OK")
        self.assertEqual(r["size_rw_bytes"],123)
        self.assertEqual(r["mount_counts"]["volume"]["read_write"],1)
        self.assertIn("READ_ONLY_ROOT_CONFIGURED",r["findings"])
        self.assertNotIn("/private/path",json.dumps(r))

    def test_storage_unknown_size(self):
        r=storage_metadata(ok('{"size_rw":-1,"size_rootfs":null,"root_read_only":false,"mounts":[]}'))
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertIsNone(r["size_rw_bytes"])

    def test_storage_malformed(self):
        self.assertEqual(storage_metadata(ok("{}"))["status"],"UNKNOWN")

    def test_explicit_opt_in_and_stopped_logs(self):
        ident="a"*64
        r={"status":"UNKNOWN","daemon":{"status":"OK"},"containers":[{"id":ident,"state":"exited","status":"UNKNOWN"}]}
        cmd=Mock(side_effect=[ok("connection refused"),ok('{"size_rw":1,"size_rootfs":2,"root_read_only":false,"mounts":[]}')])
        add_evidence(r,"linux",cmd,logs=True,storage=True,tail=20)
        self.assertEqual(r["status"],"WARN")
        self.assertEqual(cmd.call_args_list[0].args[0],["docker","--host","unix:///var/run/docker.sock","logs","--since","15m","--tail","20",ident])
        self.assertEqual(cmd.call_args_list[1].args[0][-2:],[STORAGE_FORMAT,ident])

    def test_no_opt_in(self):
        cmd=Mock()
        r={"status":"OK","daemon":{"status":"OK"},"containers":[{"id":"a"*64,"status":"OK"}]}
        self.assertEqual(add_evidence(r,"linux",cmd)["status"],"OK")
        cmd.assert_not_called()

    def test_invalid_id_and_tail(self):
        cmd=Mock()
        r={"status":"UNKNOWN","daemon":{"status":"OK"},"containers":[{"id":"--help","status":"UNKNOWN"}]}
        add_evidence(r,"linux",cmd,logs=True)
        cmd.assert_not_called()
        with self.assertRaises(ValueError):
            add_evidence(r,"linux",cmd,tail=201)

    def test_preserves_warning(self):
        r={"status":"WARN","daemon":{"status":"OK"},"containers":[{"id":"a"*64,"status":"WARN"}]}
        self.assertEqual(add_evidence(r,"linux",Mock(return_value={"status":"UNKNOWN"}),logs=True)["status"],"WARN")
