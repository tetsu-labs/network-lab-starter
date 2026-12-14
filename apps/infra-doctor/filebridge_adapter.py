"""Read-only FileBridge diagnostics snapshot adapter.

Contract reviewed against file-bridge RC34 branch d2c3f7309276ab94f0ae100e10c61bec03bbf74a.
No network requests, session cookies, recovery operations or raw URLs.
"""
import json
from pathlib import Path

MAX_BYTES = 65536

def parse_snapshot(data):
    if not isinstance(data,dict):
        raise ValueError("snapshot must be a JSON object")
    scheme = data.get("scheme")
    local = data.get("localTCP")
    interfaces = data.get("interfaces")
    if scheme not in ("http","https") or not isinstance(local,str) or not isinstance(interfaces,list):
        raise ValueError("unsupported FileBridge diagnostic snapshot")
    if any(not isinstance(i,dict) or type(i.get("up")) is not bool for i in interfaces):
        raise ValueError("invalid interface metadata")
    findings = []
    if local != "OK":
        findings.append("LOCAL_TCP_NOT_CONFIRMED")
    if scheme == "http":
        findings.append("PLAINTEXT_HTTP_CONFIGURED")
    if not any(i["up"] for i in interfaces):
        findings.append("NO_UP_INTERFACE_REPORTED")
    windows = data.get("windows")
    profiles = None
    if isinstance(windows,dict) and isinstance(windows.get("firewallProfiles"),list):
        rows = windows["firewallProfiles"]
        if all(isinstance(r,dict) and type(r.get("Enabled")) is bool for r in rows):
            profiles = {"total":len(rows),"enabled":sum(r["Enabled"] for r in rows)}
    if profiles is not None and profiles["enabled"] < profiles["total"]:
        findings.append("FIREWALL_PROFILE_DISABLED_REPORTED")
    return {"source":"imported-filebridge","status":"WARN" if findings else "UNKNOWN",
            "scheme":scheme,"local_tcp":"OK" if local=="OK" else "UNKNOWN",
            "interfaces":{"total":len(interfaces),"up":sum(i["up"] for i in interfaces)},
            "firewall_profiles":profiles,"findings":findings,
            "guidance":["Compare local TCP and LAN-client reachability using InfraDoctor diagnose.",
                        "Check intended network profile and inbound rules without disabling protection.",
                        "Check destination filesystem capacity separately; do not replay recovery operations automatically."],
            "note":"Imported snapshot; freshness, server identity, inbound rules, LAN access and transfer integrity unverified."}

def import_snapshot(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("snapshot exceeds 65536 bytes")
    try:
        return parse_snapshot(json.loads(raw))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("invalid snapshot JSON") from exc
