# Linux Fault Lab / InfraDoctor integration

Linux Fault Lab v0.10 is placed next to `apps/infra-doctor`, not merged into its runtime. The two applications share the `infra-evidence/v1` format through `evidence.py`; no changes to InfraDoctor source are required. Real diagnostics (`live-local`) and training (`training`) are distinct. This is not a unified GUI or a two-way API.

From repository root (Linux / WSL2, non-root, Python 3.10+):

```sh
python3 apps/linux-fault-lab/faultlab.py start --case permission
python3 -m unittest discover -s apps/linux-fault-lab -v
```

Follow README.md for check, cleanup, assessment and diagnostic import. Diagnostic collection is permitted only on authorized targets. Save only reviewed, sanitized evidence; do not commit raw diagnostic JSON, logs, exercise state, exam answers, credentials or personal data. Store evidence outside this source directory after reviewing it manually. The local ignore rules reduce accidental staging; they are not secret scanning and do not protect force-added files.

CI runs non-root Linux unit/regression tests, including mock Docker tests. It does not establish actual Docker or WSL2 compatibility. The lab uses fixtures, not a security sandbox. Run one exercise at a time on a non-production environment.
