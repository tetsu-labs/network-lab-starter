# InfraDoctor v0.1

Python 3.10+ / standard library. Run from repository root:

```
python apps/infra-doctor/doctor.py diagnose example.com --port 443
python apps/infra-doctor/doctor.py logs events.jsonl
python apps/infra-doctor/doctor.py labs
python -m unittest discover -s apps/infra-doctor -v
```

Only diagnose authorized targets. Output may include private addresses and log content; review before sharing. No configuration changes. DNS timeout follows OS resolver settings; TCP timeout applies per address. NETLAB scenarios are read-only and simulated. Python_Project triage module copied verbatim from blob 8104d2a203a6bab9402b57e18093b4f5daac0880; no SQLite migration. FileBridge source not located: local network checks are new code, not reused FileBridge. Windows/WSL live tests, GUI, Docker/AWS/Cisco live adapters remain pending. Baseline CI passed on Windows and Ubuntu (Python 3.10/3.12). Inventory tests added; live WSL validation pending.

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
