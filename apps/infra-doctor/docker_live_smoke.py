"""Explicit live smoke test for disposable GitHub-hosted Linux runners only.

This is deliberately not named test_*.py: ordinary unit tests must never
create containers, pull images or modify an existing Docker installation.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid

IMAGE = "python:3.12-slim"
CLI = Path(__file__).with_name("doctor.py")
DOCKER = ["docker", "--host", "unix:///var/run/docker.sock"]
ENV = {k:v for k,v in os.environ.items() if not k.upper().startswith("DOCKER_")}
ID = re.compile(r"[0-9a-f]{64}")
SECRET = "fixture-secret-not-a-real-credential"
SERVER = ("import http.server; "
          "print('connection refused '+ '"+SECRET+"', flush=True); "
          "http.server.HTTPServer(('0.0.0.0',8080),http.server.BaseHTTPRequestHandler).serve_forever()")
HEALTH = "python3 -c \"import socket; socket.create_connection(('127.0.0.1',8080),1).close()\""

def docker(*args, timeout=30):
    return subprocess.run(DOCKER+list(args), env=ENV, capture_output=True,
                          text=True, check=True, timeout=timeout).stdout.strip()

def cli(*args):
    proc = subprocess.run([sys.executable,str(CLI),*args],env=ENV,capture_output=True,
                          text=True,check=True,timeout=180)
    assert SECRET not in proc.stdout, "raw fixture log leaked"
    return json.loads(proc.stdout)

def require_id(value):
    if not ID.fullmatch(value):
        raise RuntimeError("unexpected Docker object identifier")
    return value

def main():
    if os.environ.get("GITHUB_ACTIONS") != "true" or os.environ.get("INFRA_DOCTOR_LIVE_TEST") != "1" or sys.platform != "linux":
        raise SystemExit("Run only in the explicitly enabled disposable Linux CI job")
    assert docker("info","--format","{{.OSType}}") == "linux"
    token = "infra-doctor-ci-"+uuid.uuid4().hex[:12]
    ids = []
    network = None
    try:
        docker("pull",IMAGE,timeout=180)
        network = require_id(docker("network","create","--internal","--label","io.infradoctor.test="+token,token))
        def create(role, args, program):
            ident = require_id(docker("create","--pull","never","--name",token+"-"+role,
                "--label","io.infradoctor.test="+token,"--network",network,
                "--network-alias",role,"--user","65534:65534","--read-only",
                "--cap-drop","ALL","--security-opt","no-new-privileges:true",
                "--memory","128m","--cpus","0.5","--pids-limit","32",*args,
                "--entrypoint","python3",IMAGE,"-I","-B","-c",program))
            ids.append(ident)
            docker("start",ident)
            return ident
        server = create("web",["--health-cmd",HEALTH,"--health-interval","1s",
                               "--health-timeout","2s","--health-retries","10"],SERVER)
        client = create("client",[],"import time; time.sleep(300)")
        failed = create("failed",[],"import sys; sys.exit(7)")
        assert docker("wait",failed) == "7"
        deadline = time.monotonic()+40
        while docker("inspect","--format","{{.State.Health.Status}}",server)!="healthy":
            if time.monotonic() > deadline:
                raise RuntimeError("fixture server did not become healthy")
            time.sleep(1)
        result = cli("docker","--topology","--log-summary","--storage","--runbook","--limit","20")
        assert result["daemon"]["status"] == "OK", "daemon not observed"
        rows = {r["id"]:r for r in result["containers"]}
        web = rows[server]
        assert web["state"] == "running" and web["health"] == "healthy"
        assert "NONZERO_EXIT" in rows[failed]["findings"]
        assert web["resources"]["status"] in ("OK","WARN"), "real stats unavailable"
        assert web["network"]["status"] == "OK", "real network inspect unavailable"
        assert web["storage"]["status"] == "OK", "real storage inspect unavailable"
        assert web["storage"]["root_read_only"] is True
        assert "CONNECTION_REFUSED" in {x["code"] for x in web["log_summary"]["findings"]}
        assert any({p["left"],p["right"]}=={server,client} and
                   p["condition"]=="SHARED_NETWORK_OBSERVED" for p in result["topology"]["pairs"])
        assert any(t["candidate"]=="NONZERO_EXIT" and t["container_id"]==failed for t in result["runbook"]["tasks"])
        good = cli("docker-peer",client,"web","--port","8080","--allow-exec")
        assert (good["resolution"],good["tcp"],good["status"]) == ("OK","OK","OK"), "peer TCP failed"
        closed = cli("docker-peer",client,"web","--port","8081","--allow-exec")
        assert (closed["resolution"],closed["tcp"],closed["status"]) == ("OK","FAIL","FAIL"), "closed port not detected"
        print("PASS: real Docker inspect, stats, storage, log categories, topology, runbook, DNS/name resolution and TCP open/closed")
    finally:
        # Only remove the exact objects created during this test, never prune.
        failures = []
        for ident in reversed(ids):
            try:
                docker("rm","-f",ident)
            except (subprocess.SubprocessError,OSError):
                failures.append("container cleanup")
        if network is not None:
            try:
                docker("network","rm",network)
            except (subprocess.SubprocessError,OSError):
                failures.append("network cleanup")
        if failures:
            raise RuntimeError("fixture cleanup incomplete: "+", ".join(failures))

if __name__ == "__main__":
    main()
