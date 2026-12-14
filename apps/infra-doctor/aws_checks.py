"""Read-only AWS subnet diagnostics through an explicitly selected CLI profile."""
import ipaddress
import json
import os
import re


def subnet_status(profile, region, subnet_id, command):
    for value, pattern, label in (
        (profile, r"[A-Za-z0-9_][A-Za-z0-9_.@+-]{0,127}", "profile"),
        (region, r"[a-z]{2}(?:-[a-z0-9]+)+-[0-9]+", "region"),
        (subnet_id, r"subnet-(?:[0-9a-f]{8}|[0-9a-f]{17})", "subnet ID"),
    ):
        if not re.fullmatch(pattern, value):
            raise ValueError(f"invalid AWS {label}")
    result = {"source": "aws-describe-subnets", "region": region, "subnet_id": subnet_id,
              "status": "UNKNOWN", "findings": []}
    env = {**os.environ, "AWS_IGNORE_CONFIGURED_ENDPOINT_URLS": "true"}
    probe = command([
        "aws", "ec2", "describe-subnets", "--profile", profile, "--region", region,
        "--subnet-ids", subnet_id, "--no-cli-pager", "--no-cli-auto-prompt",
        "--output", "json", "--query",
        "Subnets[].{id:SubnetId,state:State,available_ipv4:AvailableIpAddressCount,cidr:CidrBlock}",
    ], env=env)
    if probe["status"] != "OK":
        return {**result, "detail": "AWS CLI request unavailable. Check CLI, credentials and permissions."}
    try:
        rows = json.loads(probe.get("stdout", probe.get("detail", "")))
        if not isinstance(rows, list) or len(rows) != 1 or not isinstance(rows[0], dict):
            raise ValueError("unexpected subnet result")
        subnet = rows[0]
        count = subnet["available_ipv4"]
        state = subnet["state"]
        cidr = subnet["cidr"]
        if (subnet["id"] != subnet_id or state not in ("available", "pending")
                or type(count) is not int or count < 0):
            raise ValueError("unexpected subnet data")
        if cidr is not None:
            network = ipaddress.IPv4Network(cidr)
            if count > network.num_addresses:
                raise ValueError("invalid capacity")
        elif count != 0:
                raise ValueError("IPv4 count without an IPv4 CIDR")
    except (ValueError, TypeError, KeyError):
        return {**result, "detail": "Unexpected AWS CLI response"}

    if state == "pending":
        result["findings"].append("SUBNET_PENDING")
    if cidr is not None and count == 0:
        result["findings"].append("IPV4_CAPACITY_EXHAUSTED")
    result.update(status="WARN" if result["findings"] else "OK", state=state,
                  available_ipv4=count, cidr=cidr)
    return result
