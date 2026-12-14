"""Read-only local diagnostics; no shell, no configuration changes."""
import argparse
import json
import os
import platform
import socket
import shutil
import subprocess
import sys
from pathlib import Path
from incident_triage import build_report
from host_inventory import collect, environment
from peer_diagnostics import peer_check, listeners
from network_checks import gateway_checks, local_port
from diagnosis_rules import validate_host, resolve_host, dns_check, bind_conflict
from docker_diagnostics import diagnose_docker
from docker_extended import extend_docker
from docker_evidence import add_evidence
from docker_correlation import topology, runbook
from filesystem_checks import filesystem
from docker_peer import container_peer

ROOT = Path(__file__).resolve().parents[2]

def command(args, *, env=None):
    if not shutil.which(args[0]):
        return {"status":"UNKNOWN","detail":"command unavailable"}
    try:
        p = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=8, env=env)
        output = p.stdout+p.stderr
        truncated = len(output)>16000
        return {"status":"OK" if p.returncode == 0 and not truncated else "UNKNOWN",
                "returncode":p.returncode,"detail":output[:16000],"truncated":truncated}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"status":"UNKNOWN","detail":str(e)}

def diagnose(host, port):
    validate_host(host)
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid port")
    result = {"source":"live-local","target":host,"port":port,"platform":platform.system()}
    result["interfaces"] = command(["ipconfig","/all"] if platform.system()=="Windows" else ["ip","addr"])
    result["routes"] = command(["route","print"] if platform.system()=="Windows" else ["ip","route"])
    try:
        addresses = resolve_host(host,port)
        result["dns"]={"status":"OK","addresses":list(dict.fromkeys(a[4][0] for a in addresses))}
    except OSError as e:
        result["dns"]={"status":"FAIL","detail":str(e)}
        result["tcp"]={"status":"UNKNOWN","detail":"name resolution failed"}
        result["guidance"]="Check resolver, DNS reachability and hostname; root cause unverified."
        return result
    attempts = []
    seen = set()
    for family, kind, proto, _, address in addresses:
        key = (family, kind, proto, address)
        if key in seen:
            continue
        seen.add(key)
        try:
            with socket.socket(family, kind, proto) as conn:
                conn.settimeout(4)
                conn.connect(address)
            attempts.append({"address": address[0], "status": "OK"})
            result["tcp"] = {"status": "OK", "attempts": attempts}
            break
        except OSError as e:
            attempts.append({"address": address[0], "status": "FAIL", "detail": str(e)})
    else:
        result["tcp"] = {"status": "FAIL" if attempts else "UNKNOWN",
                         "detail": "All resolved addresses failed" if attempts else "No resolved addresses",
                         "attempts": attempts}
    result["guidance"]="TCP succeeded; application health unverified." if result["tcp"]["status"]=="OK" else "Check routes, firewall and listening service; root cause unverified."
    return result

def labs():
    data=json.loads((ROOT/"dist/scenarios.json").read_text(encoding="utf-8"))
    return [{"id":x["id"],"category":x["cat"],"title":x["title"],"command":x["cmd"],"source":"simulation"} for x in data]

def analyze(path):
    events=[json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return build_report(events,source="imported-log")

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="mode",required=True)
    d=sub.add_parser("diagnose"); d.add_argument("host"); d.add_argument("--port",type=int,default=443)
    l=sub.add_parser("logs"); l.add_argument("file",type=Path)
    sub.add_parser("labs")
    sub.add_parser("inventory")
    sub.add_parser("gateways")
    lp=sub.add_parser("local-port"); lp.add_argument("port",type=int)
    peer=sub.add_parser("peer"); peer.add_argument("host"); peer.add_argument("--port",type=int,required=True)
    own=sub.add_parser("listeners"); own.add_argument("port",type=int)
    dns=sub.add_parser("dns-check"); dns.add_argument("host"); dns.add_argument("--expected",action="append",default=[])
    conflict=sub.add_parser("port-conflict"); conflict.add_argument("port",type=int); conflict.add_argument("--address",default="0.0.0.0")
    dock=sub.add_parser("docker"); dock.add_argument("--limit",type=int,default=10); dock.add_argument("--extended",action="store_true")
    dock.add_argument("--log-summary",action="store_true"); dock.add_argument("--storage",action="store_true")
    dock.add_argument("--tail",type=int,default=100)
    dock.add_argument("--topology",action="store_true"); dock.add_argument("--runbook",action="store_true")
    disk=sub.add_parser("filesystem"); disk.add_argument("path",type=Path); disk.add_argument("--threshold",type=int,default=90)
    dp=sub.add_parser("docker-peer"); dp.add_argument("container_id"); dp.add_argument("target"); dp.add_argument("--port",type=int,required=True); dp.add_argument("--allow-exec",action="store_true")
    a=p.parse_args()
    if a.mode=="diagnose":
        if not 1<=a.port<=65535: p.error("invalid port")
        result=diagnose(a.host,a.port)
    elif a.mode=="logs": result=analyze(a.file)
    elif a.mode=="inventory": result=collect(command)
    elif a.mode=="gateways": result=gateway_checks(collect(command),command)
    elif a.mode=="local-port":
        if not 1<=a.port<=65535: p.error("invalid port")
        result=local_port(a.port)
    elif a.mode=="peer":
        try:
            if not 1<=a.port<=65535: raise ValueError("invalid port")
            result=peer_check(a.host,a.port,environment(),diagnose)
        except ValueError as exc: p.error(str(exc))
    elif a.mode=="listeners":
        if not 1<=a.port<=65535: p.error("invalid port")
        result=listeners(a.port,environment(),command)
    elif a.mode=="dns-check":
        try: result=dns_check(a.host,collect(command),a.expected)
        except ValueError as exc: p.error(str(exc))
    elif a.mode=="port-conflict":
        try: result=bind_conflict(a.address,a.port,listeners(a.port,environment(),command))
        except ValueError as exc: p.error(str(exc))
    elif a.mode=="filesystem":
        try: result=filesystem(a.path,a.threshold)
        except ValueError as exc: p.error(str(exc))
    elif a.mode=="docker-peer":
        try:
            docker_env={k:v for k,v in os.environ.items() if not k.upper().startswith("DOCKER_")}
            result=container_peer(environment(),lambda args: command(args,env=docker_env),a.container_id,a.target,a.port,allow_exec=a.allow_exec)
        except ValueError as exc: p.error(str(exc))
    elif a.mode=="docker":
        try:
            if not 1<=a.tail<=200: raise ValueError("log tail must be between 1 and 200")
            docker_env={k:v for k,v in os.environ.items() if not k.upper().startswith("DOCKER_")}
            kind=environment()
            docker_command=lambda args: command(args,env=docker_env)
            result=diagnose_docker(kind,docker_command,a.limit)
            if a.extended or a.topology: result=extend_docker(result,kind,docker_command)
            if a.log_summary or a.storage:
                result=add_evidence(result,kind,docker_command,logs=a.log_summary,storage=a.storage,tail=a.tail)
            if a.topology: result["topology"]=topology(result)
            if a.runbook: result["runbook"]=runbook(result)
        except ValueError as exc: p.error(str(exc))
    else: result=labs()
    # Preserve Unicode in redirected output as well as on Windows consoles.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
