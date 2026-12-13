"""Explicit read-only local network probes; never infer root cause from ping."""
import ipaddress
import socket

def gateway_checks(inventory, command):
    kind = inventory["environment"]
    results = []
    seen = set()
    for route in inventory["default_routes"]["values"]:
        try:
            ip = ipaddress.ip_address(route.get("gateway"))
        except (ValueError, TypeError):
            continue
        if ip.is_unspecified or ip.is_multicast or ip.is_loopback:
            continue
        # IPv6 link-local addresses require a verified interface scope.
        if ip.version == 6 and ip.is_link_local:
            results.append({"gateway": str(ip), "status":"UNKNOWN",
                            "detail":"IPv6 link-local scope not verified"})
            continue
        if str(ip) in seen:
            continue
        seen.add(str(ip))
        if len(seen) > 8:
            break
        if kind == "windows":
            args = ["ping", "-"+str(ip.version), "-n", "1", "-w", "1500", str(ip)]
        elif kind in ("linux", "wsl"):
            args = ["ping", "-"+str(ip.version), "-c", "1", "-W", "2", str(ip)]
        else:
            continue
        probe = command(args)
        results.append({"gateway":str(ip), "status":"OK" if probe.get("status")=="OK" else "UNKNOWN",
                        "probe":probe, "detail":"ICMP only; no reply does not establish outage"})
    return {"status":"OK" if any(r["status"]=="OK" for r in results) else "UNKNOWN",
            "results":results, "note":"At most eight distinct unscoped gateways probed; other routes may exist."}

def local_port(port):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid port")
    results = []
    for family, address in ((socket.AF_INET, ("127.0.0.1",port)),
                            (socket.AF_INET6, ("::1",port,0,0))):
        try:
            with socket.socket(family,socket.SOCK_STREAM) as conn:
                conn.settimeout(2)
                conn.connect(address)
            status, detail = "OK", "TCP listener reachable"
        except ConnectionRefusedError:
            status, detail = "FAIL", "Connection refused"
        except OSError as exc:
            status, detail = "UNKNOWN", str(exc)
        results.append({"address":address[0],"status":status,"detail":detail})
    return {"port":port,"results":results,
            "note":"Loopback TCP only; refusal does not prove port is free on other interfaces."}
