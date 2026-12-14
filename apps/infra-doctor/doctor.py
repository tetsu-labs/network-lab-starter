"""Read-only local diagnostics; no shell, no configuration changes."""
import argparse
import json
import os
import platform
import socket
import sqlite3
import subprocess
import sys
from pathlib import Path
from incident_triage import build_report
from host_inventory import collect, environment
from peer_diagnostics import peer_check, listeners, port_conflict
from network_checks import gateway_checks, local_port
from dns_checks import dns_config
from docker_checks import docker_status
from filebridge import import_diagnostics
import incidents
from cisco_checks import import_interface_status
from aws_checks import subnet_status

APP_DIR = Path(__file__).resolve().parent
SCENARIOS = (APP_DIR if getattr(sys, "frozen", False) else APP_DIR.parents[1]) / "dist" / "scenarios.json"
LOG_LIMIT = 16 * 1024 * 1024
PROBE_COMMANDS = {"aws", "docker", "ip", "ipconfig", "ping", "powershell.exe", "route", "ss"}


def probe_executable(name, search_path, windows):
    if name not in PROBE_COMMANDS:
        return None
    executable = name + ".exe" if windows and not name.endswith(".exe") else name
    for entry in search_path.split(os.pathsep):
        folder = Path(entry.strip('"'))
        if not folder.is_absolute():
            continue
        candidate = folder / executable
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None

def command(args, *, env=None):
    environment_vars = os.environ if env is None else env
    executable = probe_executable(args[0], environment_vars.get("PATH", os.defpath), os.name == "nt")
    if executable is None:
        return {"status":"UNKNOWN","detail":"command unavailable"}
    try:
        p = subprocess.run([executable, *args[1:]], stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, errors="replace", timeout=8, env=env)
        combined = p.stdout + p.stderr
        result = {"status": "OK" if p.returncode == 0 else "UNKNOWN",
                  "returncode": p.returncode, "detail": combined[:16000], "stdout": p.stdout[:16000]}
        if len(combined) > 16000:
            result["status"] = "UNKNOWN"
            result["truncated"] = True
        return result
    except subprocess.TimeoutExpired:
        return {"status": "UNKNOWN", "detail": "command timed out"}
    except OSError:
        return {"status": "UNKNOWN", "detail": "command could not start"}

def diagnose(host, port):
    if not isinstance(host, str) or not host or len(host)>253 or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in host):
        raise ValueError("invalid host")
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid port")
    result = {"source":"live-local","target":host,"port":port,"platform":platform.system()}
    result["interfaces"] = command(["ipconfig","/all"] if platform.system()=="Windows" else ["ip","addr"])
    result["routes"] = command(["route","print"] if platform.system()=="Windows" else ["ip","route"])
    try:
        addresses = socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)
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
    data=json.loads(SCENARIOS.read_text(encoding="utf-8"))
    return [{"id":x["id"],"category":x["cat"],"title":x["title"],"command":x["cmd"],"source":"simulation"} for x in data]

def analyze(path):
    with path.open("rb") as stream:
        raw = stream.read(LOG_LIMIT + 1)
    if len(raw) > LOG_LIMIT:
        raise ValueError("log exceeds 16 MiB")
    events = []
    for number, line in enumerate(raw.decode("utf-8-sig").splitlines(), 1):
        if line.strip():
            try:
                events.append(json.loads(line))
            except (ValueError, RecursionError) as exc:
                raise ValueError(f"invalid JSON on log line {number}") from exc
    return build_report(events,source="imported-log")

def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="mode",required=True)
    d=sub.add_parser("diagnose"); d.add_argument("host"); d.add_argument("--port",type=int,default=443)
    l=sub.add_parser("logs"); l.add_argument("file",type=Path)
    sub.add_parser("labs")
    sub.add_parser("inventory")
    sub.add_parser("dns-config")
    sub.add_parser("docker")
    sub.add_parser("gui")
    bridge = sub.add_parser("filebridge")
    bridge.add_argument("file", type=Path)
    cisco = sub.add_parser("cisco")
    cisco.add_argument("file", type=Path)
    aws = sub.add_parser("aws-subnet")
    aws.add_argument("subnet")
    aws.add_argument("--profile", required=True)
    aws.add_argument("--region", required=True)
    incident = sub.add_parser("incidents")
    incident.add_argument("--db", required=True, type=Path)
    incident_actions = incident.add_subparsers(dest="incident_action", required=True)
    incident_actions.add_parser("list")
    incident_actions.add_parser("record").add_argument("file", type=Path)
    incident_actions.add_parser("show").add_argument("id", type=int)
    change = incident_actions.add_parser("set-status")
    change.add_argument("id", type=int)
    change.add_argument("status", choices=incidents.STATES)
    sub.add_parser("gateways")
    lp=sub.add_parser("local-port"); lp.add_argument("port",type=int)
    peer=sub.add_parser("peer"); peer.add_argument("host"); peer.add_argument("--port",type=int,required=True)
    own=sub.add_parser("listeners"); own.add_argument("port",type=int)
    conflict=sub.add_parser("port-conflict")
    conflict.add_argument("port", type=int)
    conflict.add_argument("--address", required=True)
    a=p.parse_args()
    if a.mode=="diagnose":
        if not 1<=a.port<=65535: p.error("invalid port")
        result=diagnose(a.host,a.port)
    elif a.mode=="logs":
        try:
            result = analyze(a.file)
        except (OSError, ValueError) as exc:
            p.error(str(exc))
    elif a.mode=="inventory": result=collect(command)
    elif a.mode=="dns-config": result=dns_config(command)
    elif a.mode=="docker": result=docker_status(environment(), command)
    elif a.mode=="gui":
        try:
            from doctor_gui import launch
            launch(command, diagnose, analyze, labs)
        except ImportError:
            p.error("The desktop interface requires Tkinter.")
        return
    elif a.mode in ("filebridge", "cisco"):
        try:
            importer = import_diagnostics if a.mode == "filebridge" else import_interface_status
            result = importer(a.file)
        except (OSError, ValueError) as exc:
            p.error(str(exc))
    elif a.mode=="incidents":
        try:
            if a.incident_action == "list":
                result = incidents.read(a.db)
            elif a.incident_action == "show":
                result = incidents.read(a.db, a.id)
            elif a.incident_action == "record":
                result = incidents.record(a.db, analyze(a.file))
            else:
                result = incidents.set_status(a.db, a.id, a.status)
        except (OSError, ValueError, OverflowError, sqlite3.Error) as exc:
            p.error(str(exc))
    elif a.mode=="aws-subnet":
        try:
            result = subnet_status(a.profile, a.region, a.subnet, command)
        except ValueError as exc:
            p.error(str(exc))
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
    elif a.mode=="port-conflict":
        try:
            result = port_conflict(a.port, a.address, environment(), command)
        except ValueError as exc:
            p.error(str(exc))
    else: result=labs()
    # Preserve Unicode in redirected output as well as on Windows consoles.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
