# InfraDoctor development status

Base branch `infra-doctor-v01`, verified baseline `ed74b34f212e41ba7d8a003e59b5c3a6acc17ebf`.

| Stage | Status and evidence |
| --- | --- |
| 1. Existing code review | Baseline 29/29 on Windows with Python 3.12.3. Reviewed CLI, inventory, network/peer probes, triage, NETLAB fixture use and CI. |
| 2. DNS configuration | Implemented. Full regression 32/32 on Windows. Live PowerShell query returned UNKNOWN in the execution environment. Windows with accessible DNS settings, Ubuntu and WSL live evidence pending. |
| 3. Port conflict | Implemented. Full regression 34/34 on Windows. Live listener query returned UNKNOWN in the execution environment. Windows and Linux populated listener tables, WSL and dual-stack bind behavior pending. |
| 4. Docker diagnostics | Implemented. Full regression 37/37 on Windows. Local Engine unavailable to the execution environment. Running Engine on Linux/WSL and Docker Desktop on Windows pending. |
| 5. FileBridge compatibility/integration | Offline diagnostics import implemented. Synthetic payload tests and full regression 39/39 on Windows. Real File Bridge Windows snapshot import pending. |
| 6. Integrated GUI | Tk desktop UI implemented, with background execution of existing diagnostics. Full regression 41/41 on Windows. Tk root starts on Windows; interactive desktop acceptance pending. |
| 7. SQLite incident management | Explicit CLI record, list, show and status history implemented. Full regression 43/43 on Windows, including SQLite persistence and idempotent retries. |
| 8. Cisco diagnostics | Offline IOS/IOS XE interface status import implemented. Full regression 44/44 on Windows. Actual Catalyst captures and model-specific layouts pending. |
| 9. AWS diagnostics | Explicit single-subnet DescribeSubnets check implemented for subnet state and remaining IPv4 capacity. Full regression 46/46 on Windows. Live AWS CLI execution and IAM permissions pending. |
| 10. EXE and distribution testing | Windows 11 x64 one-file EXE built with PyInstaller 6.14.2 and Python 3.12.3. Smoke script passed from a temporary directory outside the repository. Clean Windows VM, signing and endpoint security acceptance pending. |
| 11. Security audit | First-party source audit and defensive regression fixes complete. Full regression 50/50 on Windows, including final integration checks. See audit findings and outstanding deployment checks below. |

Existing entry points provide OS resolver and TCP checks, read-only host inventory, explicit ICMP and loopback checks, Windows/WSL peer checks, TCP listener lists, JSONL incident triage and simulated NETLAB scenarios. Their existing response formats remain supported. Historical baseline CI was reported passing on Windows and Ubuntu with Python 3.10 and 3.12. Use the PR checks to verify the same matrix for new changes.

The DNS check follows the local-stub design described by [systemd-resolved](https://www.freedesktop.org/software/systemd/man/253/systemd-resolved.service.html). Loopback addresses may be valid. The Docker probe uses the documented [local transports](https://docs.docker.com/reference/cli/docker/) and structured fields from [Docker container listing](https://docs.docker.com/reference/cli/docker/container/ls/). The implementation uses independently written Python and public CLI interfaces. No upstream source files were imported.

The initial DNS, port and Docker revision passed the [four-platform CI matrix](https://github.com/tetsu-labs/network-lab-starter/actions/runs/49246403575).

File Bridge hosts its implementation on [rc31-source](https://github.com/tetsu-labs/file-bridge/tree/c11d7b57b9bc4a8edbd34623eb9278921a55ccbd). The authenticated diagnostics response is defined in [diagnostics.go](https://github.com/tetsu-labs/file-bridge/blob/c11d7b57b9bc4a8edbd34623eb9278921a55ccbd/source/diagnostics.go), unchanged at RC32 branch commit `c4036fc6e81fad1860168e337a371f42886f75cd`. InfraDoctor imports the existing response format offline using independently written code. The import keeps the observation time and distinguishes historical server-side loopback results from current connectivity. For manual acceptance, import a real authenticated Windows snapshot and compare the interface and loopback fields.

## Security audit

- Command execution uses an allowlist and absolute PATH entries, plus an explicit executable suffix on Windows. The child has no stdin. Structured checks parse stdout separately from stderr and mark incomplete output unknown. Host PATH, installed tools and configured AWS credential providers are trusted by the operator.
- Cisco and File Bridge imports have file size limits. JSONL now has a size limit and reports the failing line number without printing the input. SQLite writes use parameters and make record initialization and incident state changes transactional. SQLite files and diagnostic output remain private operational evidence.
- The Docker check uses fixed local transports and drops inherited Docker overrides. AWS uses the specified profile and region for a single DescribeSubnets call, with custom endpoint overrides disabled. No Cisco device commands are sent by InfraDoctor.
- Source audit was limited to InfraDoctor and its direct invocation boundaries. Clean-VM acceptance, endpoint protection behavior, signing, vulnerability review of bundled runtimes, and an independent deployment audit are pending. Review these with the actual build environment before production distribution.
