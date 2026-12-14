"""Opt-in Docker log summaries and storage metadata; never emit raw logs."""
import json
import re
from docker_diagnostics import ENDPOINTS, ID

# Fixed output labels only. A match is evidence to investigate, not a root cause.
RULES = (
    ("DISK_FULL", r"\bno space left on device\b|\bdisk quota exceeded\b", "Check filesystem capacity, inodes and quotas on the Docker daemon host."),
    ("PERMISSION_DENIED", r"\bpermission denied\b|\baccess is denied\b", "Check service identity, mount permissions and security policy."),
    ("READ_ONLY_FILESYSTEM", r"\bread-only file system\b", "Compare expected writable paths with mount and root filesystem configuration."),
    ("DNS_RESOLUTION_ERROR", r"\btemporary failure in name resolution\b|\bno such host\b|\bname or service not known\b", "Check the container resolver and authorized upstream service names."),
    ("CONNECTION_REFUSED", r"\bconnection refused\b", "Verify the destination address, listening port and service state."),
    ("NETWORK_TIMEOUT", r"\bi/o timeout\b|\bconnection timed out\b", "Check routes, firewall and destination availability."),
    ("ADDRESS_IN_USE", r"\baddress already in use\b", "Compare published ports and listening sockets; do not stop processes automatically."),
    ("MEMORY_ERROR", r"\bout of memory\b|\bcannot allocate memory\b", "Review memory limits and OOM evidence."),
    ("TLS_CERTIFICATE_ERROR", r"\bcertificate has expired\b|\bcertificate signed by unknown authority\b", "Check certificate validity, trust configuration and system clock."),
)
PATTERNS = [(code, re.compile(pattern, re.I), guidance) for code, pattern, guidance in RULES]
STORAGE_FORMAT = ('{"size_rw":{{json .SizeRw}},"size_rootfs":{{json .SizeRootFs}},'
                  '"root_read_only":{{json .HostConfig.ReadonlyRootfs}},'
                  '"mounts":[{{range $i, $m := .Mounts}}{{if $i}},{{end}}'
                  '{"type":{{json $m.Type}},"rw":{{json $m.RW}}}{{end}}]}')

def summarize_logs(probe):
    report = {"status":"UNKNOWN","findings":[],"lines_examined":0,
              "note":"Only fixed categories and counts are emitted. Matches may be historical or incidental; absence is not proof of health."}
    if probe.get("status") != "OK" or probe.get("truncated") or not isinstance(probe.get("detail"),str):
        report["reason"] = "LOG_SAMPLE_UNAVAILABLE_OR_TRUNCATED"
        return report
    lines = probe["detail"].splitlines()
    report["lines_examined"] = len(lines)
    for code, pattern, guidance in PATTERNS:
        count = sum(bool(pattern.search(line)) for line in lines)
        if count:
            report["findings"].append({"code":code,"matching_lines":count,"guidance":guidance})
    report["status"] = "WARN" if report["findings"] else "OK" if lines else "UNKNOWN"
    return report

def storage_metadata(probe):
    report = {"status":"UNKNOWN","findings":[],
              "note":"Layer sizes and mount counts only; filesystem free space, inode usage and volume contents are not measured."}
    if probe.get("status") != "OK" or probe.get("truncated"):
        return report
    try:
        data = json.loads(probe["detail"])
        root_ro, mounts = data["root_read_only"], data["mounts"]
        if type(root_ro) is not bool or not isinstance(mounts,list):
            raise ValueError("invalid storage metadata")
        counts = {}
        for row in mounts:
            if not isinstance(row,dict) or not isinstance(row.get("type"),str) or type(row.get("rw")) is not bool:
                raise ValueError("invalid mount")
            kind = row["type"] if row["type"] in ("bind","volume","tmpfs","npipe","cluster","image") else "other"
            count = counts.setdefault(kind,{"read_only":0,"read_write":0})
            count["read_write" if row["rw"] else "read_only"] += 1
        sizes = {}
        for key in ("size_rw","size_rootfs"):
            value = data.get(key)
            sizes[key+"_bytes"] = value if type(value) is int and value >= 0 else None
    except (KeyError, ValueError, TypeError):
        return report
    report.update(sizes, root_read_only=root_ro,mount_counts=counts)
    if root_ro:
        report["findings"].append("READ_ONLY_ROOT_CONFIGURED")
    report["status"] = "OK" if all(value is not None for value in sizes.values()) else "UNKNOWN"
    return report

def add_evidence(report, kind, command, *, logs=False, storage=False, tail=100):
    if type(tail) is not int or not 1 <= tail <= 200:
        raise ValueError("log tail must be between 1 and 200")
    if kind not in ENDPOINTS or report.get("daemon",{}).get("status") != "OK":
        return report
    prefix = ["docker","--host",ENDPOINTS[kind]]
    for row in report["containers"]:
        ident = row.get("id","")
        if not isinstance(ident,str) or not ID.fullmatch(ident):
            continue
        checks = []
        if logs:
            row["log_summary"] = summarize_logs(command(prefix+["logs","--since","15m","--tail",str(tail),ident]))
            checks.append(row["log_summary"]["status"])
        if storage:
            row["storage"] = storage_metadata(command(prefix+["container","inspect","--size","--format",STORAGE_FORMAT,ident]))
            checks.append(row["storage"]["status"])
        if "WARN" in checks:
            row["status"] = "WARN"
        elif "UNKNOWN" in checks and row["status"] == "OK":
            row["status"] = "UNKNOWN"
    if any(row["status"] == "WARN" for row in report["containers"]):
        report["status"] = "WARN"
    elif any(row["status"] == "UNKNOWN" for row in report["containers"]) and report["status"] != "WARN":
        report["status"] = "UNKNOWN"
    return report
