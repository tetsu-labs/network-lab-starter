"""Opt-in resource and network evidence for the existing Docker diagnosis."""
import ipaddress
import json
import math
from docker_diagnostics import ENDPOINTS, ID

NETWORK_FORMAT = ('{"mode":{{json .HostConfig.NetworkMode}},'
                  '"networks":{{json .NetworkSettings.Networks}}}')

def percent(value):
    if not isinstance(value,str) or not value.endswith("%"):
        raise ValueError("missing percentage")
    n = float(value[:-1])
    if not math.isfinite(n) or n < 0:
        raise ValueError("invalid percentage")
    return n

def resources(probe, cpu_threshold=90, memory_threshold=90):
    result = {"status":"UNKNOWN","findings":[]}
    if probe.get("status") != "OK":
        return result
    try:
        data = json.loads(probe["detail"])
        cpu, mem = percent(data["CPUPerc"]), percent(data["MemPerc"])
        if mem > 100:
            raise ValueError("invalid memory percentage")
    except (KeyError, ValueError, TypeError):
        return result
    result.update(cpu_percent=cpu,memory_percent=mem)
    if cpu >= cpu_threshold:
        result["findings"].append("CPU_THRESHOLD_EXCEEDED")
    if mem >= memory_threshold:
        result["findings"].append("MEMORY_THRESHOLD_EXCEEDED")
    result["status"] = "WARN" if result["findings"] else "OK"
    return result

def published_ports(ports):
    result = {"status":"UNKNOWN","bindings":[],"findings":[]}
    if ports is None or not isinstance(ports,dict):
        return result
    malformed = False
    for container_port, bindings in ports.items():
        if bindings is None:
            continue
        if not isinstance(bindings,list):
            malformed = True
            continue
        for binding in bindings:
            try:
                if not isinstance(binding,dict):
                    raise ValueError("invalid binding")
                host = ipaddress.ip_address(binding["HostIp"])
                port = int(binding["HostPort"])
                if not 1 <= port <= 65535:
                    raise ValueError("invalid port")
            except (KeyError, TypeError, ValueError):
                malformed = True
                continue
            scope = "wildcard" if host.is_unspecified else "loopback" if host.is_loopback else "specific"
            result["bindings"].append({"container_port":container_port,"host_ip":str(host),
                                       "host_port":port,"scope":scope})
            if scope == "wildcard" and "WILDCARD_PUBLICATION" not in result["findings"]:
                result["findings"].append("WILDCARD_PUBLICATION")
    result["status"] = "WARN" if result["findings"] else "UNKNOWN" if malformed else "OK"
    result["incomplete"] = malformed
    result["note"] = "Configured bindings only; external reachability and firewall policy unverified."
    return result

def network(probe):
    result = {"status":"UNKNOWN","attachments":[],"findings":[]}
    if probe.get("status") != "OK":
        return result
    try:
        data = json.loads(probe["detail"])
        mode, nets = data["mode"], data["networks"]
        if not isinstance(mode,str) or not isinstance(nets,dict):
            raise ValueError("invalid network data")
        for name, row in nets.items():
            if not isinstance(row,dict):
                raise ValueError("invalid attachment")
            network_id = row.get("NetworkID")
            selected = {"name":name,"network_id":network_id if isinstance(network_id,str) and ID.fullmatch(network_id) else None}
            for key in ("IPAddress","GlobalIPv6Address","Gateway","IPv6Gateway"):
                value = row.get(key) or ""
                selected[key] = str(ipaddress.ip_address(value)) if value else None
            result["attachments"].append(selected)
    except (ValueError,KeyError,TypeError):
        return result
    result["mode"] = mode
    if mode == "host":
        result["findings"].append("HOST_NETWORK_MODE")
    elif mode == "none":
        result["findings"].append("NETWORK_DISABLED_BY_CONFIGURATION")
    elif mode.startswith("container:"):
        result["findings"].append("SHARED_NETWORK_NAMESPACE")
    result["status"] = "WARN" if mode == "host" else "OK"
    result["note"] = "Network configuration only; no DNS or connectivity probe inside containers."
    return result

def extend_docker(report, kind, command):
    """Reuse base inventory; never enumerate the daemon or containers again."""
    if kind not in ENDPOINTS or report.get("daemon",{}).get("status") != "OK":
        return report
    prefix = ["docker","--host",ENDPOINTS[kind]]
    for row in report["containers"]:
        ident = row.get("id","")
        if not ID.fullmatch(ident) or row.get("state") != "running":
            continue
        row["resources"] = resources(command(prefix+["stats","--no-stream","--format","{{json .}}",ident]))
        row["network"] = network(command(prefix+["container","inspect","--format",NETWORK_FORMAT,ident]))
        row["publication"] = published_ports(row.get("ports"))
        checks = [row[key]["status"] for key in ("resources","network","publication")]
        if "WARN" in checks:
            row["status"] = "WARN"
        elif "UNKNOWN" in checks and row["status"] == "OK":
            row["status"] = "UNKNOWN"
    if any(row["status"] == "WARN" for row in report["containers"]):
        report["status"] = "WARN"
    elif any(row["status"] == "UNKNOWN" for row in report["containers"]):
        report["status"] = "UNKNOWN"
    report["extended"] = True
    return report
