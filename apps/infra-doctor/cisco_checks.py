"""Summarize an operator-collected Cisco IOS/IOS XE interface status table."""
import re


HEADER = re.compile(r"^Port\s+Name\s+(Status)\s+(Vlan)\s+(Duplex)\s+(Speed)\s+Type\s*$",
                    re.IGNORECASE)
PORT = re.compile(r"[a-zA-Z][a-zA-Z0-9./-]*\d")
STATES = {"connected": "UP", "notconnect": "DOWN", "disabled": "DISABLED",
          "err-disabled": "ERR_DISABLED", "inactive": "INACTIVE"}
MAX_BYTES = 1024 * 1024


def import_interface_status(path):
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Cisco interface report exceeds 1 MiB")
    layout = None
    rows = []
    unparsed = 0
    for line in data.decode("utf-8-sig").splitlines():
        match = HEADER.fullmatch(line)
        if match:
            layout = tuple(match.start(group) for group in range(1, 5))
            continue
        if not layout or not line.strip() or re.fullmatch(r"\S+[>#]\s*", line):
            continue
        first = line.split(maxsplit=1)[0]
        state = line[layout[0]:layout[1]].strip().lower()
        vlan = line[layout[1]:layout[2]].strip()
        if not PORT.fullmatch(first) or not re.fullmatch(r"[a-z-]+", state) or not vlan:
            unparsed += 1
            continue
        rows.append({"port": first, "state": state, "vlan": vlan,
                     "assessment": STATES.get(state, "UNKNOWN")})
    return {"source": "imported-cisco", "status": "OK" if rows and not unparsed else "UNKNOWN",
            "interfaces": rows, "unparsed_lines": unparsed,
            "note": "Historical interface status. Port purpose and current service impact are unverified."}
