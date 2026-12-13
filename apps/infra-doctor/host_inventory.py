"""Read-only host inventory; evidence, not proof of reachability."""
import ipaddress
import json
import platform
from pathlib import Path

def environment(system=None, release=None):
    system = platform.system() if system is None else system
    release = platform.release() if release is None else release
    if system == "Windows":
        return "windows"
    if system == "Linux":
        return "wsl" if "microsoft" in release.lower() or "wsl" in release.lower() else "linux"
    return "unsupported"

def _ips(values):
    result = []
    for value in values:
        try:
            ip = str(ipaddress.ip_address(value))
        except (ValueError, TypeError):
            continue
        if ip not in result:
            result.append(ip)
    return result

def parse_resolv(text):
    return _ips([parts[1] for line in text.splitlines()
                 if (parts := line.split()) and parts[0] == "nameserver" and len(parts) > 1])

def _json_rows(probe):
    if probe.get("status") != "OK":
        return None
    try:
        rows = json.loads(probe["detail"])
        if isinstance(rows, dict):
            rows = [rows]
        if isinstance(rows, list) and all(isinstance(r, dict) for r in rows):
            return rows
    except (ValueError, KeyError, TypeError):
        pass
    return None

def _evidence(values, available, source):
    return {"status": "OK" if available and values else "UNKNOWN",
            "values": values, "source": source,
            "note": "Configuration only; reachability unverified."}

def collect(command, kind=None, resolv_path=Path("/etc/resolv.conf")):
    kind = environment() if kind is None else kind
    if kind == "windows":
        prefix = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command"]
        dns = _json_rows(command(prefix + ["$ErrorActionPreference='Stop'; Get-DnsClientServerAddress | Select-Object InterfaceIndex,ServerAddresses | ConvertTo-Json -Compress -Depth 4"]))
        routes = _json_rows(command(prefix + ["$ErrorActionPreference='Stop'; Get-NetRoute | Where-Object {$_.DestinationPrefix -in @('0.0.0.0/0','::/0')} | Select-Object DestinationPrefix,NextHop,InterfaceIndex,RouteMetric | ConvertTo-Json -Compress"]))
        servers = _ips([v for row in (dns or []) for v in (row.get("ServerAddresses") or [])])
        defaults = [{"destination": r.get("DestinationPrefix"), "gateway": r.get("NextHop"),
                     "interface": r.get("InterfaceIndex"), "metric": r.get("RouteMetric")}
                    for r in (routes or []) if r.get("DestinationPrefix") in ("0.0.0.0/0", "::/0")]
        return {"environment": kind, "dns_servers": _evidence(servers, dns is not None, "Get-DnsClientServerAddress"),
                "default_routes": _evidence(defaults, routes is not None, "Get-NetRoute")}
    if kind in ("linux", "wsl"):
        try:
            servers = parse_resolv(resolv_path.read_text(encoding="utf-8", errors="replace"))
            dns_ok = True
        except OSError:
            servers, dns_ok = [], False
        defaults = []
        available = False
        for family in ("-4", "-6"):
            rows = _json_rows(command(["ip", "-j", family, "route", "show", "default"]))
            if rows is not None:
                available = True
                defaults.extend({"destination": "0.0.0.0/0" if family == "-4" else "::/0",
                                 "gateway": r.get("gateway"), "interface": r.get("dev"),
                                 "metric": r.get("metric")} for r in rows if r.get("dst") == "default")
        return {"environment": kind, "dns_servers": _evidence(servers, dns_ok, "/etc/resolv.conf"),
                "default_routes": _evidence(defaults, available, "ip -j route")}
    return {"environment": kind, "dns_servers": _evidence([], False, "unsupported"),
            "default_routes": _evidence([], False, "unsupported")}
