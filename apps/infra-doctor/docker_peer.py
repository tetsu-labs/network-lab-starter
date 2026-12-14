"""Explicit opt-in, one-direction TCP/OS resolver probe in an existing Linux container."""
import ipaddress
import json
import re
from docker_diagnostics import ENDPOINTS, ID

# Fixed program, no shell; all user values are passed as arguments.
# The in-container alarm bounds DNS resolution independently of the host CLI timeout.
PROBE = """import json, socket, sys, signal, ipaddress
signal.alarm(6)
host, port = sys.argv[1], int(sys.argv[2])
out = {'resolution':'UNKNOWN','tcp':'UNKNOWN','attempts':0}
try:
    ipaddress.ip_address(host)
    literal = True
except ValueError:
    literal = False
try:
    rows = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
except OSError:
    out['resolution'] = 'FAIL'
else:
    out['resolution'] = 'LITERAL' if literal else 'OK'
    seen = set()
    for family, kind, proto, _, addr in rows:
        key = (family, kind, proto, addr)
        if key in seen:
            continue
        if len(seen) >= 3:
            break
        seen.add(key)
        out['attempts'] += 1
        try:
            with socket.socket(family, kind, proto) as conn:
                conn.settimeout(1)
                conn.connect(addr)
            out['tcp'] = 'OK'
            break
        except OSError:
            out['tcp'] = 'FAIL'
    if out['tcp'] == 'FAIL' and len({(a,b,c,e) for a,b,c,d,e in rows}) > len(seen):
        out['tcp'] = 'UNKNOWN'
signal.alarm(0)
print(json.dumps(out))
"""

def target_value(host):
    if not isinstance(host,str) or not host or len(host)>253:
        raise ValueError("invalid target")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_unspecified or ip.is_multicast:
            raise ValueError("invalid unicast target")
        return str(ip)
    except ValueError:
        if ":" in host or not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?\.?",host):
            raise ValueError("invalid target")
        if re.fullmatch(r"[0-9.]+",host):
            raise ValueError("invalid numeric target")
        labels = host.rstrip(".").split(".")
        if any(not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?",x) for x in labels):
            raise ValueError("invalid target label")
        return host

def container_peer(kind, command, source_id, target, port, *, allow_exec=False):
    if not allow_exec:
        raise ValueError("explicit --allow-exec is required")
    if not isinstance(source_id,str) or not ID.fullmatch(source_id):
        raise ValueError("source must be a full lowercase 64-character container ID")
    target = target_value(target)
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid port")
    report = {"source":"live-container","container_id":source_id,"target":target,"port":port,
              "resolution":"UNKNOWN","tcp":"UNKNOWN","attempts":0,"status":"UNKNOWN",
              "note":"One direction; OS resolver may use cache/hosts. TCP success is not application health or proof of destination identity."}
    if kind not in ENDPOINTS:
        return report
    prefix = ["docker","--host",ENDPOINTS[kind]]
    # Require Linux containers, not necessarily a Linux caller (Docker Desktop is supported).
    engine = command(prefix+["info","--format","{{.OSType}}"])
    if engine.get("status")!="OK" or engine.get("detail","").strip()!="linux":
        report["reason"]="LINUX_ENGINE_UNCONFIRMED"
        return report
    probe = command(prefix+["exec",source_id,"python3","-I","-S","-c",PROBE,target,str(port)])
    if probe.get("status")!="OK" or probe.get("truncated"):
        report["reason"]="PROBE_UNAVAILABLE_OR_TIMEOUT"
        return report
    try:
        data = json.loads(probe["detail"])
        resolution,tcp,attempts = data["resolution"],data["tcp"],data["attempts"]
        if (resolution not in ("OK","FAIL","LITERAL","UNKNOWN") or tcp not in ("OK","FAIL","UNKNOWN")
            or type(attempts) is not int or not 0 <= attempts <= 3
            or (tcp in ("OK","FAIL") and attempts == 0)
            or (resolution=="FAIL" and (attempts or tcp!="UNKNOWN"))):
            raise ValueError("invalid probe response")
    except (KeyError,TypeError,ValueError):
        report["reason"]="INVALID_PROBE_RESPONSE"
        return report
    report.update(resolution=resolution,tcp=tcp,attempts=attempts)
    report["status"]="OK" if tcp=="OK" else "FAIL" if tcp=="FAIL" or resolution=="FAIL" else "UNKNOWN"
    return report
