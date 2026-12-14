import json
import unittest
from unittest.mock import Mock
from docker_diagnostics import diagnose_docker, FORMAT

A="a"*64
B="b"*64

def ok(detail):
    return {"status":"OK","detail":detail}

def state(**changes):
    row={"state":"running","exit_code":0,"oom_killed":False,"health":"healthy",
         "restart_count":0,"name":"/web","ports":{"80/tcp":[{"HostIp":"127.0.0.1","HostPort":"8080"}]}}
    row.update(changes)
    return ok(json.dumps(row))

class DockerTests(unittest.TestCase):
    def test_missing_daemon(self):
        cmd=Mock(return_value={"status":"UNKNOWN","detail":"private socket error"})
        r=diagnose_docker("linux",cmd)
        self.assertEqual(r["daemon"]["status"],"UNKNOWN")
        self.assertNotIn("private socket error",json.dumps(r))
        cmd.assert_called_once_with(["docker","--host","unix:///var/run/docker.sock","version","--format","{{.Server.Version}}"])

    def test_healthy_and_ports(self):
        cmd=Mock(side_effect=[ok("27.5.1"),ok(A),state()])
        r=diagnose_docker("windows",cmd)
        self.assertEqual(r["status"],"OK")
        self.assertEqual(r["containers"][0]["ports"]["80/tcp"][0]["HostPort"],"8080")
        self.assertEqual(cmd.call_args.args[0],["docker","--host","npipe:////./pipe/docker_engine","container","inspect","--format",FORMAT,A])

    def test_oom_and_exit(self):
        r=diagnose_docker("wsl",Mock(side_effect=[ok("27.5.1"),ok(A),state(state="exited",exit_code=137,oom_killed=True,health=None)]))
        self.assertEqual(r["status"],"WARN")
        self.assertEqual(r["containers"][0]["findings"],["OOM_KILLED","NONZERO_EXIT"])

    def test_unhealthy(self):
        r=diagnose_docker("linux",Mock(side_effect=[ok("27.5.1"),ok(A),state(health="unhealthy")]))
        self.assertEqual(r["containers"][0]["findings"],["UNHEALTHY"])

    def test_running_no_health(self):
        r=diagnose_docker("linux",Mock(side_effect=[ok("27.5.1"),ok(A),state(health=None)]))
        self.assertEqual(r["status"],"UNKNOWN")

    def test_clean_exit_not_assumed_failure(self):
        r=diagnose_docker("linux",Mock(side_effect=[ok("27.5.1"),ok(A),state(state="exited",health=None)]))
        self.assertEqual(r["containers"][0]["status"],"UNKNOWN")

    def test_limit(self):
        cmd=Mock(side_effect=[ok("27.5.1"),ok(A+"\n"+B),state()])
        r=diagnose_docker("linux",cmd,limit=1)
        self.assertEqual(r["status"],"UNKNOWN")
        self.assertTrue(r["inspection_limited"])
        self.assertEqual(cmd.call_count,3)

    def test_invalid_id(self):
        cmd=Mock(side_effect=[ok("27.5.1"),ok("--help")])
        self.assertIn("INVALID_CONTAINER_LIST",diagnose_docker("linux",cmd)["findings"])
        self.assertEqual(cmd.call_count,2)

    def test_malformed_inspect(self):
        r=diagnose_docker("linux",Mock(side_effect=[ok("27.5.1"),ok(A),ok("{}")]))
        self.assertEqual(r["containers"][0]["status"],"UNKNOWN")

    def test_empty_list(self):
        r=diagnose_docker("linux",Mock(side_effect=[ok("27.5.1"),ok("")]))
        self.assertEqual(r["container_count"],0)
        self.assertEqual(r["status"],"OK")

    def test_invalid_limit_and_unsupported(self):
        cmd=Mock()
        with self.assertRaises(ValueError):
            diagnose_docker("linux",cmd,True)
        self.assertEqual(diagnose_docker("unsupported",cmd)["status"],"UNKNOWN")
        cmd.assert_not_called()
