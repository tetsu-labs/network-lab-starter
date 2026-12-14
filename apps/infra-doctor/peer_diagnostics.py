"""Read-only peer and TCP listener diagnostics."""
import json
import ipaddress
import re

def peer_check(host, port, kind, diagnose):
    if kind not in ("windows", "wsl"):
        return {"source":"live-local","environment":kind,"status":"UNKNOWN",
                "detail":"Run from Windows or WSL"}
    # Explicit numeric target: never guess the Windows host from a resolver address.
    ip = ipaddress.ip_address(host)
    if ip.is_unspecified or ip.is_multicast:
        raise ValueError("peer must be a unicast address")
    result = diagnose(str(ip), port)
    return {"source":"live-local","environment":kind,"target":str(ip),"port":port,
            "status":result["tcp"]["status"],"diagnostic":result,
            "note":"Target identity and reverse direction are not verified; run on both sides."}

def listeners(port, kind, command):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid port")
    rows = []
    if kind == "windows":
        # Enumerate rather than treat an empty Get-NetTCPConnection filter as a failure.
        script = ("$ErrorActionPreference='Stop'; "
                  "@(Get-NetTCPConnection -State Listen | Where-Object {$_.LocalPort -eq "
                  + str(port) + "} | Select-Object LocalAddress,LocalPort,OwningProcess,"
                  "@{Name='ProcessName';Expression={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).ProcessName}}) "
                  "| ConvertTo-Json -Compress -Depth 3")
        probe = command(["powershell.exe","-NoProfile","-NonInteractive","-Command",script])
        if probe.get("status") == "OK":
            try:
                data = json.loads(probe.get("stdout", probe.get("detail", "")).strip() or "[]")
                if isinstance(data,dict):
                    data = [data]
                if not isinstance(data,list) or any(not isinstance(r,dict) or r.get("LocalPort") != port for r in data):
                    raise ValueError("invalid listener data")
                rows = [{"address":r.get("LocalAddress"),"port":port,"pid":r.get("OwningProcess"),
                         "process":r.get("ProcessName")} for r in data]
            except (ValueError,TypeError):
                return {"port":port,"status":"UNKNOWN","listeners":[],"detail":"Invalid PowerShell output"}
        else:
            return {"port":port,"status":"UNKNOWN","listeners":[],"detail":"Listener query unavailable"}
    elif kind in ("linux","wsl"):
        probe = command(["ss","-H","-ltnp","sport","=",":"+str(port)])
        if probe.get("status") != "OK":
            return {"port":port,"status":"UNKNOWN","listeners":[],"detail":"ss unavailable or failed"}
        for line in probe.get("stdout", probe.get("detail", "")).splitlines():
            if not line.strip():
                continue
            fields = line.split(None,5)
            if len(fields)<5 or fields[0]!="LISTEN" or not fields[3].endswith(":"+str(port)):
                return {"port":port,"status":"UNKNOWN","listeners":rows,"detail":"Unexpected ss output"}
            owners = re.findall(r'"([^"]+)",pid=(\d+)',fields[5] if len(fields)>5 else "")
            rows.extend({"address":fields[3].rsplit(":",1)[0],"port":port,
                         "pid":int(pid),"process":name} for name,pid in owners)
            if not owners:
                rows.append({"address":fields[3].rsplit(":",1)[0],"port":port,"pid":None,"process":None})
    else:
        return {"port":port,"status":"UNKNOWN","listeners":[],"detail":"Unsupported environment"}
    return {"port":port,"status":"OK","listeners":rows,"in_use":bool(rows),
            "note":"TCP listening sockets only, current namespace; owner may require privileges. Empty does not guarantee bind availability."}


def port_conflict(port, address, kind, command):
    target = ipaddress.ip_address(address)
    if target.is_multicast:
        raise ValueError("bind address must be unicast or a wildcard")
    evidence = listeners(port, kind, command)
    matches = []
    uncertain = evidence["status"] != "OK"
    for row in evidence["listeners"]:
        raw = row["address"]
        if raw == "*":
            uncertain = True
            continue
        try:
            current = ipaddress.ip_address(raw.strip("[]"))
        except (AttributeError, ValueError):
            uncertain = True
            continue
        if current == target or (current.version == target.version
                                 and (current.is_unspecified or target.is_unspecified)):
            matches.append(row)
        elif (current.version == 6 and current.is_unspecified
              or target.version == 6 and target.is_unspecified
              or getattr(current, "ipv4_mapped", None) is not None
              or getattr(target, "ipv4_mapped", None) is not None
              or current.version == target.version == 6
              and current.packed == target.packed):
            uncertain = True
    assessment = "OVERLAP" if matches else "UNKNOWN" if uncertain else "NO_LISTENER_OVERLAP_OBSERVED"
    return {"port": port, "address": str(target), "assessment": assessment,
            "matching_listeners": matches, "listener_query_status": evidence["status"],
            "note": "TCP listener snapshot. Bind availability and socket reuse are unverified."}
