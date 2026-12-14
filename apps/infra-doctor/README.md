# InfraDoctor v0.1

Python 3.10+ / standard library. Run from repository root:

```
python apps/infra-doctor/doctor.py diagnose example.com --port 443
python apps/infra-doctor/doctor.py logs events.jsonl
python apps/infra-doctor/doctor.py labs
python -m unittest discover -s apps/infra-doctor -v
```

Only diagnose authorized targets. Output may include private addresses and log content; review before sharing. No configuration changes. DNS timeout follows OS resolver settings; TCP timeout applies per address. NETLAB scenarios are read-only and simulated. Python_Project triage module copied verbatim from blob 8104d2a203a6bab9402b57e18093b4f5daac0880; no SQLite migration. FileBridge source not located: local network checks are new code, not reused FileBridge. Windows/WSL live tests, GUI, AWS/Cisco live adapters and Docker live verification remain pending. Baseline CI passed on Windows and Ubuntu (Python 3.10/3.12). Inventory tests added; live WSL validation pending.

## Host inventory

`python apps/infra-doctor/doctor.py inventory` returns OS/WSL detection, configured DNS servers and default routes. Windows uses read-only PowerShell cmdlets; Linux/WSL uses resolv.conf and iproute2 JSON. Missing or unreadable information is UNKNOWN. This does not prove gateway or DNS reachability, identify WSL version, or inspect the Windows host from WSL. Review private addresses before sharing.

## Explicit network checks

`python apps/infra-doctor/doctor.py gateways` probes up to eight configured gateway addresses with ICMP. No reply is UNKNOWN, not proof of outage. IPv6 link-local probes are skipped pending verified interface scope.

`python apps/infra-doctor/doctor.py local-port 443` checks IPv4 and IPv6 loopback TCP listeners, without binding or modifying ports. Refusal does not prove a port is available on all interfaces. Cross-host checks require an explicit peer address and listening service. Only run against authorized systems.

## Windows / WSL peer and listener checks

Run `python apps/infra-doctor/doctor.py peer <peer-IP> --port 443` separately on Windows and WSL against an authorized existing listener on the opposite side. No service is started; NAT, mirrored networking and localhost forwarding may affect identity. Reverse direction is not inferred.

`python apps/infra-doctor/doctor.py listeners 443` lists TCP listening addresses and available PID/process names using PowerShell or ss. Missing ownership is not evidence of an unused port. No process termination or port binding is performed. Raw process and address data should be reviewed before sharing.

## DNS and port-conflict evidence

`python apps/infra-doctor/doctor.py dns-check example.com` checks configured resolvers and OS name resolution. Repeat `--expected IP` to provide acceptable alternative addresses. A mismatch is a warning, not proof of misconfiguration; hosts files, caching, split DNS and rotating addresses are possible. DNS resolver timeouts follow OS settings.

`python apps/infra-doctor/doctor.py port-conflict 8080 --address 127.0.0.1` checks listener overlap, including wildcards and potential IPv6 dual-stack overlap. OK means no overlap observed, not proof of bind availability. It does not bind or terminate sockets. Truncated command output is UNKNOWN.

## Docker diagnostics (initial)

`python apps/infra-doctor/doctor.py docker --limit 10` checks daemon access, container state, exit codes, OOM, health, restart count and configured port mappings. Local default Unix socket or Windows named pipe only; Docker environment overrides removed. Rootless/custom sockets and remote contexts are not supported. No containers are started, stopped, exec'd or modified. Only selected inspect fields are returned, never container environment variables or health log contents. Inspect limit is 1-20; inaccessible or incomplete data is UNKNOWN. An exited container may be intentional; no healthcheck means health is unverified. Review names and IPs before sharing. Linux Fault Lab's destructive training operations are not imported into this runtime.

### Extended Docker checks

`python apps/infra-doctor/doctor.py docker --extended --limit 5` adds one-shot CPU/memory stats, selected network attachment addresses and gateways, network mode, and published-port scope for running containers. CPU >=90% (Docker CPU percent can exceed 100% on multicore systems) and memory >=90% are screening thresholds, not sustained overload diagnoses. Wildcard bindings and host networking are configuration warnings, not proof of external exposure. No exec, logs, secrets, restart or other changes. Additional commands may each take up to the existing command timeout; limit inspected containers as appropriate. Network/DNS reachability, storage, and live Docker validation remain pending.

### Optional Docker log and storage evidence

`python apps/infra-doctor/doctor.py docker --log-summary --storage --limit 3 --tail 100` adds a summary of at most 200 recent log lines per inspected container (last 15 minutes) and writable/root filesystem layer sizes plus mount type/access counts. Logs are read only with explicit opt-in, and only fixed finding codes, counts and guidance are emitted; raw lines and mount paths are excluded. Raw output is temporarily processed in memory by the bounded command runner; retained combined output is capped at 16000 bytes and overflow stops the direct subprocess. Tail limits lines, not bytes. Failed or truncated samples are UNKNOWN. Layer size is not free space or volume usage. Size inspection can be expensive; use a small limit and avoid peak production load. No containers or volumes are modified. Docker live verification and in-container connectivity remain pending.

### Docker topology and investigation runbook

`python apps/infra-doctor/doctor.py docker --topology --log-summary --storage --runbook --limit 3` compares observed network IDs between inspected running containers and generates ordered investigation tasks from fixed findings. Topology implies extended collection; no container exec or DNS query is performed. Matching network IDs are not proof of connectivity, and missing shared IDs do not prove isolation. Correlated memory and storage symptoms are candidates only, not verified root causes. Changes require separate approval, rollback planning and post-change verification. No new dependencies. Actual inter-container TCP/DNS tests and daemon-host free space/inode measurements remain pending.

### Local filesystem capacity and explicit container TCP probe

`python apps/infra-doctor/doctor.py filesystem . --threshold 90` measures caller filesystem free bytes and, where statvfs is supported, available inodes. Choose the intended mount path explicitly. Do not interpret the Windows/WSL caller filesystem as Docker Desktop VM or daemon storage. Missing inode data remains UNKNOWN; no raw path is emitted.

`python apps/infra-doctor/doctor.py docker-peer <full-container-id> web --port 80 --allow-exec` is separate from passive Docker diagnostics. Explicit consent is required because it starts a short-lived Python process in an existing Linux container and sends a TCP connection to the named authorized destination. Requires Python 3 inside a trusted container. No shell, image pull, file writes, container creation or configuration changes; isolated Python mode and disabled site initialization, fixed code, bounded attempts and in-process alarm. Name resolution uses the container OS resolver (not a direct DNS server query); IP literals are distinguished. Missing interpreter, timeout or invalid output is UNKNOWN. TCP success does not establish application health or peer identity. No credentials or raw command output emitted. Use only approved targets; do not run against untrusted containers or unauthorized networks. Live Docker/WSL validation remains pending.

### Live Docker CI smoke test

The InfraDoctor CI workflow has a separate Ubuntu job running `docker_live_smoke.py`. It is restricted to explicitly enabled disposable GitHub Actions Linux runners, not ordinary unit tests or a production daemon. It pulls the official Python 3.12 slim image by tag (not digest-pinned), creates three non-root containers on a unique internal network without published ports or host mounts, checks real inspect/stats/storage/log summaries/topology/runbook, then verifies successful and refused TCP connections through the container resolver. Only exact created object IDs are removed in cleanup. A job must pass before describing these live checks as verified; Windows Docker Desktop/WSL and other container images are not covered by this job.

### Command runner hardening

The shared runner uses a bounded combined stdout/stderr buffer (16000 bytes by default), DEVNULL stdin, no shell, direct child termination on timeout or overflow, and a bounded wait for pipe EOF. Failed, incomplete or oversized samples remain UNKNOWN. Timeout/overflow diagnostics omit captured text. This does not provide an OS sandbox or guarantee termination of arbitrary descendant processes; commands and container images must remain trusted. The preceding Linux live smoke CI run 49286723788 passed; Windows Docker Desktop and WSL live validation remain pending.

### FileBridge compatibility (snapshot adapter)

Source contract reviewed at `tetsu-labs/file-bridge` commit `d2c3f7309276ab94f0ae100e10c61bec03bbf74a` (RC34 development branch, not main). The existing authenticated, loopback-only GET `/api/diagnostics` provides local TCP, interface and firewall-profile evidence. Save its JSON response manually from an authorized local browser session, without exporting cookies. `python apps/infra-doctor/doctor.py filebridge-report snapshot.json` imports at most 64 KiB, emits only selected status/count fields and fixed guidance, omits raw URLs, IPs, errors and credentials. No automatic authentication, requests, upload/download speed test, file mutation or recovery replay. Imported evidence does not prove live LAN access, inbound rules, transfer integrity or snapshot authenticity. Keep the source snapshot private. Cross-project runtime testing and shared-module extraction remain pending; FileBridge repository is unchanged.

### Cross-project FileBridge runtime smoke test

Build the trusted FileBridge RC34 source separately, then on an isolated test machine run `python apps/infra-doctor/filebridge_live_smoke.py /path/to/filebridge --isolated-test-host`. The script starts a disposable FileBridge process with temporary config and storage, tests unauthorized rejection, pairing, real diagnostic snapshot import, 4 MiB download/upload diagnostic endpoints and rejection of an incomplete upload. It does not use real files or existing user sessions and does not print pairing/session secrets. FileBridge binds all IPv4 interfaces; never run this fixture on an untrusted LAN. No cross-repository credential is stored or requested. This script is not automatically executed by InfraDoctor CI because the separate private source requires authorization. Runtime compatibility is unverified until this smoke test actually passes; mocked contract tests are not a substitute.
