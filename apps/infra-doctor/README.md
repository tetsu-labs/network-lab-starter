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
