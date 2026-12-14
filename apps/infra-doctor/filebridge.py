"""Import a File Bridge RC31/RC32 diagnostics snapshot as historical evidence."""
import ipaddress
import json
from datetime import datetime


MAX_BYTES = 256 * 1024


def import_diagnostics(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("File Bridge snapshot exceeds 256 KiB")
    try:
        data = json.loads(raw.decode("utf-8-sig"))
        return _snapshot(data)
    except (TypeError, ValueError, KeyError, RecursionError) as exc:
        raise ValueError("Invalid File Bridge RC31/RC32 diagnostics snapshot") from exc


def _snapshot(data):
    if not isinstance(data, dict):
        raise ValueError("expected object")
    timestamp = data["time"]
    if not isinstance(timestamp, str):
        raise ValueError("invalid snapshot timestamp")
    observed_at = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    if observed_at.utcoffset() is None or data["scheme"] not in ("http", "https"):
        raise ValueError("invalid snapshot metadata")
    if not isinstance(data["os"], str) or not isinstance(data["localTCP"], str):
        raise ValueError("invalid server metadata")
    if not isinstance(data["interfaces"], list):
        raise ValueError("invalid interfaces")
    interfaces = []
    for interface in data["interfaces"]:
        if (not isinstance(interface, dict) or not isinstance(interface.get("name"), str)
                or type(interface.get("up")) is not bool or not isinstance(interface.get("addresses"), list)):
            raise ValueError("invalid interface")
        addresses = []
        for address in interface["addresses"]:
            if not isinstance(address, str):
                raise ValueError("invalid interface address")
            addresses.append(str(ipaddress.ip_interface(address)))
        interfaces.append({"name": interface["name"], "up": interface["up"], "addresses": addresses})
    return {"source": "imported-filebridge", "observed_at": timestamp,
            "platform": data["os"], "scheme": data["scheme"], "interfaces": interfaces,
            "local_tcp": "OK" if data["localTCP"] == "OK" else "UNKNOWN",
            "note": "Historical server-side snapshot. Current and client-side connectivity are unverified."}
