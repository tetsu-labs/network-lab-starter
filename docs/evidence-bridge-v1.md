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
