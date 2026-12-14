"""Inspect configured resolver addresses without transmitting DNS queries."""
import ipaddress

from host_inventory import dns_entries, environment


def dns_config(command):
    kind = environment()
    entries, source = dns_entries(command, kind)
    findings = []
    servers = []
    if entries is None:
        status = "UNKNOWN"
        findings.append({"code": "CONFIG_UNAVAILABLE"})
    elif not entries:
        status = "UNKNOWN"
        findings.append({"code": "NO_CONFIGURED_NAMESERVERS"})
    else:
        status = "OK"
        for value, interface in entries:
            try:
                if not isinstance(value, str):
                    raise ValueError("expected address text")
                address = ipaddress.ip_address(value)
            except ValueError:
                findings.append({"code": "INVALID_NAMESERVER", "interface": interface})
                status = "FAIL"
                continue
            server = {"address": str(address), "interface": interface}
            if server not in servers:
                servers.append(server)
            effective = getattr(address, "ipv4_mapped", None) or address
            if (effective.is_unspecified or effective.is_multicast
                    or str(effective) == "255.255.255.255"):
                findings.append({"code": "UNUSABLE_NAMESERVER_ADDRESS", **server})
                status = "FAIL"
    return {"environment": kind, "source": source, "status": status, "servers": servers,
            "findings": findings, "note": "Configuration syntax and address checks only."}
