"""Read-only Docker diagnostics using an explicitly selected local endpoint."""
import json
import re

ENDPOINTS = {
    "windows": "npipe:////./pipe/docker_engine",
    "linux": "unix:///var/run/docker.sock",
    "wsl": "unix:///var/run/docker.sock",
}
ID = re.compile(r"[0-9a-f]{64}")
FORMAT = ('{"state":{{json .State.Status}},"exit_code":{{json .State.ExitCode}},'
          '"oom_killed":{{json .State.OOMKilled}},'
          '"health":{{if .State.Health}}{{json .State.Health.Status}}{{else}}null{{end}},'
          '"restart_count":{{json .RestartCount}},"name":{{json .Name}},'
          '"ports":{{json .NetworkSettings.Ports}}}')

def diagnose_docker(kind, command, limit=10):
    if type(limit) is not int or not 1 <= limit <= 20:
        raise ValueError("limit must be an integer between 1 and 20")
    report = {"source":"live-local","environment":kind,"status":"UNKNOWN",
              "daemon":{"status":"UNKNOWN"},"containers":[],"findings":[],
              "note":"Local default socket only; no container changes. Running state does not prove application health."}
    if kind not in ENDPOINTS:
        report["findings"].append("UNSUPPORTED_ENVIRONMENT")
        return report
    prefix = ["docker","--host",ENDPOINTS[kind]]
    def run(*args):
        return command(prefix + list(args))
    version = run("version","--format","{{.Server.Version}}")
    value = version.get("detail","").strip()
    if version.get("status") != "OK" or not re.fullmatch(r"[0-9][0-9A-Za-z.+_-]{0,79}",value):
        report["findings"].append("DAEMON_ACCESS_UNCONFIRMED")
        return report
    report["daemon"] = {"status":"OK","version":value}
    listing = run("ps","--all","--no-trunc","--format","{{.ID}}")
    if listing.get("status") != "OK":
        report["findings"].append("CONTAINER_LIST_UNAVAILABLE")
        return report
    ids = list(dict.fromkeys(listing.get("detail","").split()))
    if any(not ID.fullmatch(ident) for ident in ids):
        report["findings"].append("INVALID_CONTAINER_LIST")
        return report
    report["container_count"] = len(ids)
    report["inspection_limited"] = len(ids)>limit
    incomplete = len(ids)>limit
    for ident in ids[:limit]:
        probe = run("container","inspect","--format",FORMAT,ident)
        row = {"id":ident,"status":"UNKNOWN","findings":[]}
        if probe.get("status") == "OK":
            try:
                data = json.loads(probe.get("detail",""))
                if (not isinstance(data,dict) or data.get("state") not in
                    ("created","running","paused","restarting","removing","exited","dead")
                    or type(data.get("exit_code")) is not int
                    or type(data.get("oom_killed")) is not bool
                    or type(data.get("restart_count")) is not int
                    or data.get("health") not in (None,"starting","healthy","unhealthy")
                    or not isinstance(data.get("name"),str)
                    or (data.get("ports") is not None and not isinstance(data["ports"],dict))):
                    raise ValueError("unexpected inspect output")
                row.update({key:data.get(key) for key in
                            ("state","exit_code","oom_killed","health","restart_count","name","ports")})
                findings = row["findings"]
                if data["oom_killed"]:
                    findings.append("OOM_KILLED")
                if data["state"] == "exited" and data["exit_code"] != 0:
                    findings.append("NONZERO_EXIT")
                if data["state"] in ("dead","restarting"):
                    findings.append("ABNORMAL_CONTAINER_STATE")
                if data["health"] == "unhealthy":
                    findings.append("UNHEALTHY")
                row["status"] = ("WARN" if findings else "OK" if data["state"] == "running" and
                                 data["health"] == "healthy" else "UNKNOWN")
            except (ValueError,TypeError):
                row["findings"].append("INVALID_INSPECT_OUTPUT")
        else:
            row["findings"].append("INSPECT_UNAVAILABLE")
        if row["status"] == "UNKNOWN":
            incomplete = True
        report["containers"].append(row)
    if report["inspection_limited"]:
        report["findings"].append("INSPECTION_LIMIT_REACHED")
    report["status"] = ("WARN" if any(row["status"]=="WARN" for row in report["containers"])
                        else "UNKNOWN" if incomplete else "OK")
    return report
