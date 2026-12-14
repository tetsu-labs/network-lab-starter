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

## Configuration and service diagnostics

- `python apps/infra-doctor/doctor.py dns-config` checks configured resolver addresses for malformed entries, unspecified, multicast and limited broadcast addresses. Loopback stub resolvers are allowed. The check reads Windows DNS client settings or Linux/WSL resolv.conf. Empty or unavailable evidence produces UNKNOWN. Resolver reachability and split-DNS policy require separate verification.
- `python apps/infra-doctor/doctor.py port-conflict 443 --address 0.0.0.0` checks a numeric TCP bind address against locally visible listeners. Use `::` for an IPv6 wildcard. The assessment reports observed overlap, no observed listener overlap or unknown where the address family or evidence is ambiguous. The snapshot excludes non-listening sockets, UDP and other namespaces. It cannot guarantee bind availability.
- `python apps/infra-doctor/doctor.py docker` checks the Engine version and up to 25 most recently created containers, including stopped containers, at the default local socket or pipe. It reports IDs, state and available health status. Custom contexts and rootless sockets are outside this check's scope. An inaccessible Engine yields UNKNOWN. Keep container IDs private when sharing results.

- `python apps/infra-doctor/doctor.py filebridge snapshot.json` imports a File Bridge RC31/RC32 diagnostics response. Save the JSON body of the authenticated, local `GET /api/diagnostics` (without an `op` parameter) from an existing File Bridge session. InfraDoctor reads the file locally and reports timestamped server-side evidence.

See [development status](DEVELOPMENT.md) for regression results and pending real-environment checks.

## Desktop interface

Run `python apps/infra-doctor/doctor.py gui` with Tkinter installed. Select a diagnostic, fill in the fields it requests, and run it to see the JSON evidence. Network probes run only when selected and started.

## Incident records

```
python apps/infra-doctor/doctor.py incidents --db incidents.db record events.jsonl
python apps/infra-doctor/doctor.py incidents --db incidents.db list
python apps/infra-doctor/doctor.py incidents --db incidents.db show 1
python apps/infra-doctor/doctor.py incidents --db incidents.db set-status 1 INVESTIGATING
```

The database is created on the first explicit record operation. Identical normalized logs reuse the same incident. Status changes are recorded with timestamps. Use `OPEN`, `INVESTIGATING`, or `RESOLVED`; resolution is an operator judgment. The desktop interface provides the same four operations. Enter a path for a new SQLite file when recording the first report. The database contains private log evidence, so store it in an access-controlled location.

## Cisco interface status

Save the full Cisco IOS or IOS XE `show interfaces status` table to UTF-8 text. Import it with `python apps/infra-doctor/doctor.py cisco interfaces.txt` or use the desktop interface. The parser reports observed port state and VLAN. Capture completeness and service impact require operator verification. [Cisco command reference](https://www.cisco.com/c/en/us/td/docs/switches/lan/catalyst9300/software/release/26-x/configuration_guide/int_hw/b_26x_int_and_hw_9300_cg/configuring_interface_characteristics.html)

## AWS subnet

With AWS CLI v2 and an authorized profile with `ec2:DescribeSubnets`, run `python apps/infra-doctor/doctor.py aws-subnet subnet-12345678 --profile operations --region ap-northeast-1`. InfraDoctor queries the specified subnet for state and available IPv4 addresses. A pending subnet or exhausted IPv4 capacity produces a warning. Reachability, routing and security group effects require separate evidence. [AWS CLI reference](https://docs.aws.amazon.com/cli/latest/reference/ec2/describe-subnets.html)

## Windows trial build

On Windows with Python, Tkinter and PyInstaller installed, run from the repository root:

```powershell
python -m PyInstaller --noconfirm --workpath ../infra-doctor-build/work --distpath ../infra-doctor-build/dist apps/infra-doctor/InfraDoctor.spec
& ./apps/infra-doctor/Test-InfraDoctorExe.ps1 -Executable ../infra-doctor-build/dist/InfraDoctor.exe
```

Use `InfraDoctor.exe --help` for the CLI or `InfraDoctor.exe gui` for the desktop view. AWS CLI, Docker and OS diagnostic utilities still come from the host. The trial build is unsigned. [PyInstaller runtime documentation](https://www.pyinstaller.org/en/stable/runtime-information.html)

JSONL input is limited to 16 MiB, Cisco captures to 1 MiB and File Bridge snapshots to 256 KiB. Diagnostic commands use the host's absolute PATH entries. See DEVELOPMENT.md for source audit findings and remaining deployment checks.
