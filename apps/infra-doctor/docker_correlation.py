"""Offline correlation of Docker evidence; no additional command execution."""
from itertools import combinations
from docker_diagnostics import ID
from docker_evidence import RULES

def topology(report):
    """Compare observed network memberships, not live connectivity."""
    rows = []
    incomplete = report.get("inspection_limited", False) or report.get("daemon",{}).get("status") != "OK"
    for row in report.get("containers", []):
        if row.get("state") != "running":
            if "state" not in row:
                incomplete = True
            continue
        ident = row.get("id","")
        net = row.get("network",{})
        if not isinstance(ident,str) or not ID.fullmatch(ident):
            incomplete = True
            continue
        if net.get("status") not in ("OK","WARN"):
            incomplete = True
            continue
        rows.append((ident,net))
    pairs = []
    for (left,a),(right,b) in combinations(rows,2):
        modes = (a.get("mode"),b.get("mode"))
        def memberships(net):
            return {x["network_id"]:x["name"] for x in net.get("attachments",[])
                    if isinstance(x.get("network_id"),str) and ID.fullmatch(x["network_id"])}
        aa,bb = memberships(a),memberships(b)
        common = sorted(set(aa)&set(bb))
        if any(mode == "host" or str(mode).startswith("container:") for mode in modes):
            condition = "SPECIAL_NETWORK_MODE"
        elif "none" in modes:
            condition = "NETWORK_DISABLED_CONFIGURATION"
        elif common:
            condition = "SHARED_NETWORK_OBSERVED"
        elif (not aa or not bb or len(aa)!=len(a.get("attachments",[]))
              or len(bb)!=len(b.get("attachments",[]))):
            condition = "MEMBERSHIP_UNCONFIRMED"
        else:
            condition = "NO_SHARED_NETWORK_OBSERVED"
        pairs.append({"left":left,"right":right,"condition":condition,
                      "shared_networks":[aa[k] for k in common],
                      "tcp":"UNKNOWN","dns":"UNKNOWN"})
    return {"status":"UNKNOWN","pairs":pairs,"incomplete":bool(incomplete),
            "note":"Configuration evidence only. Network membership does not establish reachability or DNS. Routed paths, host forwarding, network driver and policy may change outcomes."}

GUIDANCE = {
    "DAEMON_ACCESS_UNCONFIRMED": (1,"Verify local Docker service, socket and permissions."),
    "OOM_KILLED": (1,"Check container memory limit, host pressure and OOM events."),
    "NONZERO_EXIT": (2,"Compare exit code with application logs and expected workload lifecycle."),
    "ABNORMAL_CONTAINER_STATE": (1,"Check restart policy, recent events and dependency availability."),
    "UNHEALTHY": (2,"Review healthcheck definition and application dependencies."),
    "CPU_THRESHOLD_EXCEEDED": (3,"Measure sustained CPU load against available cores and quota."),
    "MEMORY_THRESHOLD_EXCEEDED": (2,"Measure sustained memory use and inspect limits."),
    "WILDCARD_PUBLICATION": (3,"Compare configured bind addresses with authorized exposure policy."),
    "HOST_NETWORK_MODE": (3,"Review intended namespace and isolation requirements."),
    "NETWORK_DISABLED_BY_CONFIGURATION": (3,"Confirm whether the workload is expected to have network access."),
    "SHARED_NETWORK_NAMESPACE": (3,"Confirm the referenced container namespace and its lifecycle."),
    "READ_ONLY_ROOT_CONFIGURED": (3,"Confirm that required writable paths have suitable mounts."),
}
GUIDANCE.update({code:(2,guide) for code,_,guide in RULES})

def runbook(report):
    tasks = []
    def add(ident, codes):
        codes = set(codes)
        if {"OOM_KILLED","MEMORY_ERROR"} <= codes or {"OOM_KILLED","MEMORY_THRESHOLD_EXCEEDED"} <= codes:
            tasks.append({"container_id":ident,"priority":1,"candidate":"MEMORY_PRESSURE_CORROBORATED",
                          "evidence":sorted(codes & {"OOM_KILLED","MEMORY_ERROR","MEMORY_THRESHOLD_EXCEEDED"}),
                          "check":"Correlate event timestamps, memory limits and host pressure; causality remains unverified."})
        if {"READ_ONLY_FILESYSTEM","READ_ONLY_ROOT_CONFIGURED"} <= codes:
            tasks.append({"container_id":ident,"priority":2,"candidate":"WRITE_PATH_CONFIGURATION_CANDIDATE",
                          "evidence":["READ_ONLY_FILESYSTEM","READ_ONLY_ROOT_CONFIGURED"],
                          "check":"Identify the failing path and compare its actual mount mode with the application requirement."})
        for code in sorted(codes & GUIDANCE.keys()):
            priority,check = GUIDANCE[code]
            tasks.append({"container_id":ident,"priority":priority,"candidate":code,"evidence":[code],"check":check})
    add(None,[x for x in report.get("findings",[]) if isinstance(x,str)])
    for row in report.get("containers",[]):
        ident = row.get("id","")
        if not isinstance(ident,str) or not ID.fullmatch(ident):
            continue
        codes = [x for x in row.get("findings",[]) if isinstance(x,str)]
        for section in ("resources","network","publication","storage","log_summary"):
            for item in row.get(section,{}).get("findings",[]):
                code = item.get("code") if isinstance(item,dict) else item
                if isinstance(code,str):
                    codes.append(code)
        add(ident,codes)
    tasks.sort(key=lambda task:(task["priority"],task["container_id"] or "",task["candidate"]))
    return {"root_cause":"UNVERIFIED","tasks":tasks,
            "workflow":["Confirm impact and timestamps with the service owner.",
                        "Collect only authorized evidence; compare against known-good configuration.",
                        "Obtain change approval and document rollback before any remediation.",
                        "After approved recovery, repeat the original failing check and confirm service health.",
                        "Escalate if evidence is incomplete, impact persists, or changes exceed authority."],
            "note":"Priorities are investigation order, not measured incident severity. No commands or changes are executed."}
