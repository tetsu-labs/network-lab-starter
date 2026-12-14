"""Conservative DNS and TCP bind-conflict evidence; no configuration changes."""
import ipaddress
import socket

def validate_host(host):
    if not isinstance(host, str) or not host or len(host)>253 or any(c.isspace() or ord(c)<32 or ord(c)==127 for c in host):
        raise ValueError("invalid host")

def resolve_host(host, port):
    validate_host(host)
    return socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)

def dns_check(host, inventory, expected=(), resolver=resolve_host):
    validate_host(host)
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError("DNS check requires a hostname, not an IP literal")
    expected = sorted({str(ipaddress.ip_address(ip)) for ip in expected})
    config = inventory["dns_servers"]
    findings = []
    if config["status"] != "OK" or not config["values"]:
        findings.append("RESOLVER_CONFIGURATION_UNCONFIRMED")
    try:
        addresses = sorted({str(ipaddress.ip_address(row[4][0])) for row in resolver(host,443)})
    except socket.gaierror as exc:
        findings.append("TEMPORARY_RESOLUTION_FAILURE" if exc.errno == socket.EAI_AGAIN else
                        "NAME_RESOLUTION_FAILED")
        return {"source":"live-local","status":"FAIL","host":host,"configured_dns":config,
                "addresses":[],"expected":expected,"findings":findings,"detail":str(exc),
                "note":"OS resolution only; DNS server fault not established."}
    except (OSError, ValueError) as exc:
        return {"source":"live-local","status":"UNKNOWN","host":host,"configured_dns":config,
                "addresses":[],"expected":expected,"findings":findings,"detail":str(exc)}
    if not addresses:
        findings.append("EMPTY_RESOLUTION")
        status = "UNKNOWN"
    elif expected and not set(expected).intersection(addresses):
        findings.append("EXPECTED_ADDRESS_NOT_RETURNED")
        status = "WARN"
    else:
        status = "OK"
    return {"source":"live-local","status":status,"host":host,"configured_dns":config,
            "addresses":addresses,"expected":expected,"findings":findings,
            "note":"OS resolver may use hosts files or cache; expected addresses are optional alternatives, not a complete DNS record set."}

def bind_conflict(address, port, report):
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("invalid port")
    target = ipaddress.ip_address(address)
    if target.is_multicast:
        raise ValueError("multicast bind target unsupported")
    candidates = []
    uncertain = report.get("status") != "OK" or report.get("port") != port
    for row in report.get("listeners", []):
        if row.get("port") != port:
            uncertain = True
            continue
        raw = row.get("address")
        try:
            if raw == "*":
                raise ValueError("unspecified address family")
            bound = ipaddress.ip_address(str(raw).strip("[]"))
        except ValueError:
            uncertain = True
            candidates.append({**row,"reason":"ADDRESS_FAMILY_UNKNOWN"})
            continue
        if bound.version == target.version:
            if bound == target or bound.is_unspecified or target.is_unspecified:
                candidates.append({**row,"reason":"SAME_FAMILY_OVERLAP"})
        else:
            v6 = bound if bound.version == 6 else target
            v4 = target if bound.version == 6 else bound
            if v6.is_unspecified or (v6.ipv4_mapped is not None and
                                    (v4.is_unspecified or v6.ipv4_mapped == v4)):
                candidates.append({**row,"reason":"POSSIBLE_DUAL_STACK_OVERLAP"})
                uncertain = True
    status = "WARN" if candidates else "UNKNOWN" if uncertain else "OK"
    return {"source":"live-local","status":status,"address":str(target),"port":port,
            "candidates":candidates,"incomplete":uncertain,
            "note":"Potential TCP bind overlap only. No bind attempted; socket options, reservations, permissions and races may change availability."}
