"""Read-only local diagnostics; no shell, no configuration changes."""
import sys
import argparse
import json
import platform
import socket
import shutil
import subprocess
from pathlib import Path
from incident_triage import build_report

ROOT = Path(__file__).resolve().parents[2]

def command(args):
    if not shutil.which(args[0]):
        return {"status":"UNKNOWN","detail":"command unavailable"}
    try:
        p = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=8)
        return {"status":"OK" if p.returncode == 0 else "UNKNOWN",
                "returncode":p.returncode,"detail":(p.stdout+p.stderr)[:16000]}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"status":"UNKNOWN","detail":str(e)}

def diagnose(host, port):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid port")
    if not host or len(host)>253 or any(c.isspace() for c in host):
        raise ValueError("invalid host")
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
    try:
        with socket.create_connection((host,port),timeout=4):
            result["tcp"]={"status":"OK"}
    except OSError as e:
        result["tcp"]={"status":"FAIL","detail":str(e)}
    result["guidance"]="TCP succeeded; application health unverified." if result["tcp"]["status"]=="OK" else "Check routes, firewall and listening service; root cause unverified."
    return result

def labs():
    data=json.loads((ROOT/"dist/scenarios.json").read_text(encoding="utf-8"))
    return [{"id":x["id"],"category":x["cat"],"title":x["title"],"command":x["cmd"],"source":"simulation"} for x in data]

def analyze(path):
    events=[json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return build_report(events,source="imported-log")

def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="mode",required=True)
    d=sub.add_parser("diagnose"); d.add_argument("host"); d.add_argument("--port",type=int,default=443)
    l=sub.add_parser("logs"); l.add_argument("file",type=Path)
    sub.add_parser("labs")
    for parser in sub.choices.values():
        parser.add_argument("--out",type=Path,help="Save UTF-8 JSON to a new local file; refuses overwrite")
    a=p.parse_args()
    try:
        if a.mode=="diagnose":
            result=diagnose(a.host,a.port)
        elif a.mode=="logs":
            result=analyze(a.file)
        else:
            result=labs()
        encoded=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
        if a.out:
            with a.out.open('x',encoding='utf-8') as dest:
                dest.write(encoded)
            print(f"Saved: {a.out}")
        else:
            print(encoded,end='')
    except (ValueError,TypeError,OSError) as error:
        p.exit(1,f"Error: {error}\n")

if __name__=="__main__":
    main()

