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
    return _ips(_resolv_entries(text))

def _resolv_entries(text):
    entries = []
    for line in text.splitlines():
        parts = line.split("#", 1)[0].split(";", 1)[0].split()
        if parts and parts[0] == "nameserver":
            entries.append(parts[1] if len(parts) == 2 else None)
    return entries

def _json_rows(probe):
    if probe.get("status") != "OK":
        return None
    try:
        rows = json.loads(probe.get("stdout", probe.get("detail", "")))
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

def dns_entries(command, kind, resolv_path=Path("/etc/resolv.conf")):
    if kind == "windows":
        prefix = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command"]
        dns = _json_rows(command(prefix + ["$ErrorActionPreference='Stop'; ConvertTo-Json -InputObject @(Get-DnsClientServerAddress | Select-Object InterfaceIndex,ServerAddresses) -Compress -Depth 4"]))
        if dns is None:
            return None, "Get-DnsClientServerAddress"
        entries = []
        for row in dns:
            addresses = row.get("ServerAddresses")
            if "ServerAddresses" not in row or (addresses is not None and not isinstance(addresses, list)):
                return None, "Get-DnsClientServerAddress"
            entries.extend((value, row.get("InterfaceIndex")) for value in (addresses or []))
        return entries, "Get-DnsClientServerAddress"
    if kind in ("linux", "wsl"):
        try:
            return [(value, None) for value in _resolv_entries(resolv_path.read_text(
                encoding="utf-8", errors="replace"))], "/etc/resolv.conf"
        except OSError:
            return None, "/etc/resolv.conf"
    return None, "unsupported"

def collect(command, kind=None, resolv_path=Path("/etc/resolv.conf")):
    kind = environment() if kind is None else kind
    entries, source = dns_entries(command, kind, resolv_path)
    dns = _evidence(_ips(value for value, _ in (entries or [])), entries is not None, source)
    if kind == "windows":
        prefix = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command"]
        routes = _json_rows(command(prefix + ["$ErrorActionPreference='Stop'; Get-NetRoute | Where-Object {$_.DestinationPrefix -in @('0.0.0.0/0','::/0')} | Select-Object DestinationPrefix,NextHop,InterfaceIndex,RouteMetric | ConvertTo-Json -Compress"]))
        defaults = [{"destination": r.get("DestinationPrefix"), "gateway": r.get("NextHop"),
                     "interface": r.get("InterfaceIndex"), "metric": r.get("RouteMetric")}
                    for r in (routes or []) if r.get("DestinationPrefix") in ("0.0.0.0/0", "::/0")]
        return {"environment": kind, "dns_servers": dns,
                "default_routes": _evidence(defaults, routes is not None, "Get-NetRoute")}
    if kind in ("linux", "wsl"):
        defaults = []
        available = False
        for family in ("-4", "-6"):
            rows = _json_rows(command(["ip", "-j", family, "route", "show", "default"]))
            if rows is not None:
                available = True
                defaults.extend({"destination": "0.0.0.0/0" if family == "-4" else "::/0",
                                 "gateway": r.get("gateway"), "interface": r.get("dev"),
                                 "metric": r.get("metric")} for r in rows if r.get("dst") == "default")
        return {"environment": kind, "dns_servers": dns,
                "default_routes": _evidence(defaults, available, "ip -j route")}
    return {"environment": kind, "dns_servers": dns,
            "default_routes": _evidence([], False, "unsupported")}
