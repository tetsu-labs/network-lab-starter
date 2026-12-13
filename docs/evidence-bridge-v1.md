# InfraDoctor ⇄ NETLAB: Evidence Bridge v1

Separate responsibilities: NETLAB owns training and simulated assessment; InfraDoctor owns read-only live diagnostics and log triage. Neither app may change the other's original records. The interchange contract is `tetsu.evidence.v1`, with `records[]` containing a deterministic SHA-256 id, `source`, `kind`, `summary`, timezone-aware `observed_at`, `verification`, `evidence[]` and `payload`. Never automatically promote simulated output to real-world proof.

## InfraDoctor → NETLAB

InfraDoctor triage emits a report from `doctor.py logs events.jsonl`. Convert it:
```sh
python shared/evidence_bridge.py doctor triage.json --out doctor-evidence.json
```
Open NETLAB locally and choose **InfraDoctor JSONを取り込む** at the bottom. This imports into `netlab.bridge.v1` and preserves `netlab.v1`. The external record count is displayed; no training score is modified.

To exchange a network diagnosis, add an explicit timezone-aware `observed_at` to the diagnostic report before converting; the existing InfraDoctor diagnosis CLI does not yet timestamp results.

## NETLAB → InfraDoctor

In NETLAB choose **NETLAB履歴を共通JSONで出力**. The resulting JSON can be validated or merged with InfraDoctor evidence:
```sh
python shared/evidence_bridge.py validate netlab-evidence-v1.json --out validated.json
python shared/evidence_bridge.py merge validated.json doctor-evidence.json --out combined.json
```
The CLI also accepts old NETLAB JSON backups with `records[]` that carry timestamps:
```sh
python shared/evidence_bridge.py netlab old-backup.json --out migrated.json
```

The InfraDoctor adapter is read-only file exchange; it does not import into a database or execute CLI commands. This is intentional for safety.

## Duplication policy

- Diagnosis and log triage: InfraDoctor only.
- Exercises, questions, assessment and training scores: NETLAB only.
- Schema, validation and evidence provenance: shared contract.
- Keep `netlab.v1` browser storage and existing backups untouched.
- Local storage contains potentially sensitive data. Review/redact evidence before exporting.
- Hashes detect inadvertent changes, not authenticity; external verification requires an independent reviewer.
- Current browser bridge requires a secure context for Web Crypto (localhost or HTTPS).
- Export of NETLAB legacy training records is explicitly labeled SIMULATED, even if a user attached evidence.
- Existing attachments are only referenced in payload; no automated upload or GitHub sync.

## Tests
```sh
python -m unittest discover -s shared -p "test_*.py" -v
python -m unittest discover -s apps/infra-doctor -v
node --check dist/evidence-bridge.js
```

## SQLite incident evidence store

SQLite is owned by InfraDoctor-side tooling, not NETLAB. The shared contract validates all records before beginning an import transaction, rejects changed digests, and ignores duplicate IDs.

```sh
python shared/incident_db.py import incidents.sqlite doctor-evidence.json
python shared/incident_db.py import incidents.sqlite netlab-evidence-v1.json
python shared/incident_db.py export incidents.sqlite exported.json
python shared/incident_db.py export incidents.sqlite doctor-only.json --source infra-doctor
```

Importing an identical bundle twice is idempotent. Existing `netlab.v1` and `netlab.bridge.v1` data are not changed by the SQLite CLI. Use local-only storage, review sensitive information, and avoid committing `.sqlite` files.

## NETLAB read-only diagnostics viewer

The integration panel at the bottom of NETLAB displays imported InfraDoctor records in expandable items showing source, timestamp, classification, validation state, evidence links, and JSON payload. The panel does not modify the scoring data or make any network configuration changes.

The interchange contract has canonical SHA-256 IDs and UTC timestamps. Python and Node.js produce the same record identifier for the shared test fixture. JS import validation checks required fields and detects duplicates and tampering. A successful content hash is not a signature and does not establish who ran the diagnostic.

## Verification additions

```sh
python -m unittest discover -s shared -p 'test_*.py' -v
node --check dist/evidence-bridge.js
```

The GitHub Actions workflow produces a JSON specimen using Python, validates it with JavaScript, produces a reverse specimen, and validates it with Python. Browser UI rendering and actual equipment diagnosis remain separate manual acceptance checks. The exchange is **file-based**, not real-time synchronization.

## Hiring portfolio export

Validated evidence can be converted into a recruiter-readable Markdown report without upgrading self-reported or simulated exercises to verified achievements:

```sh
python shared/portfolio_report.py netlab-evidence-v1.json --out PORTFOLIO.md
```

The generated report includes record IDs, origins, timestamps, evidence status, evidence references, and an explicit manual verification checklist. Passing a simulation, owning a GitHub repository, or having a hash does **not** establish independently observed hands-on performance. Do not publish IP addresses, corporate logs, passwords, or other confidential information.

For network construction/L2 interviews, first complete the real Packet Tracer OSPF runbook in `labs/ospf-evidence/`, export CLI outputs and rollback report, obtain third-party review if possible, and only then summarize verified work on the portfolio. The existing browser-local training history is preserved.
