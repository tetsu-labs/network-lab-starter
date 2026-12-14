# InfraDoctor development status

Base branch `infra-doctor-v01`, verified baseline `ed74b34f212e41ba7d8a003e59b5c3a6acc17ebf`.

| Stage | Status and evidence |
| --- | --- |
| 1. Existing code review | Baseline 29/29 on Windows with Python 3.12.3. Reviewed CLI, inventory, network/peer probes, triage, NETLAB fixture use and CI. |
| 2. DNS configuration | Implemented. Full regression 32/32 on Windows. Live PowerShell query returned UNKNOWN in the execution environment. Windows with accessible DNS settings, Ubuntu and WSL live evidence pending. |
| 3. Port conflict | Implemented. Full regression 34/34 on Windows. Live listener query returned UNKNOWN in the execution environment. Windows and Linux populated listener tables, WSL and dual-stack bind behavior pending. |
| 4. Docker diagnostics | Implemented. Full regression 37/37 on Windows. Local Engine unavailable to the execution environment. Running Engine on Linux/WSL and Docker Desktop on Windows pending. |
| 5. FileBridge compatibility/integration | Blocked on identifying the source and version. The baseline README documents the same gap. No candidate under the repository owner, no matching baseline path, and no matching filename in the accessible Downloads search. |
| 6. Integrated GUI | Pending stage 5. |
| 7. SQLite incident management | Pending stage 6. |
| 8. Cisco diagnostics | Pending stage 7. |
| 9. AWS diagnostics | Pending stage 8. |
| 10. EXE and distribution testing | Pending stage 9. |
| 11. Security audit | Pending stage 10. |

Existing entry points provide OS resolver and TCP checks, read-only host inventory, explicit ICMP and loopback checks, Windows/WSL peer checks, TCP listener lists, JSONL incident triage and simulated NETLAB scenarios. Their existing response formats remain supported. Historical baseline CI was reported passing on Windows and Ubuntu with Python 3.10 and 3.12. Use the PR checks to verify the same matrix for new changes.

The DNS check follows the local-stub design described by [systemd-resolved](https://www.freedesktop.org/software/systemd/man/253/systemd-resolved.service.html). Loopback addresses may be valid. The Docker probe uses the documented [local transports](https://docs.docker.com/reference/cli/docker/) and structured fields from [Docker container listing](https://docs.docker.com/reference/cli/docker/container/ls/). The implementation uses independently written Python and public CLI interfaces. No upstream source files were imported.

To resume stage 5, obtain the authoritative FileBridge repository or archive, release or commit, license and representative inputs/outputs. Compare supported behavior with the existing collectors before writing an adapter. Record compatibility cases, run regression tests and document live checks separately before moving to the GUI.
