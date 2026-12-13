"""Versioned, non-destructive evidence exchange between InfraDoctor and NETLAB."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "tetsu.evidence.v1"
SOURCES = {"infra-doctor", "netlab"}
VERIFICATIONS = {"SIMULATED", "SELF_REPORTED", "LIVE_OBSERVED", "EXTERNALLY_REVIEWED"}
MAX_RECORDS = 2000
MAX_BYTES = 5_000_000


def _digest(value):
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _iso(value):
    if not isinstance(value, str):
        raise ValueError("observed_at must be an ISO timestamp")
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("invalid observed_at") from error
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("observed_at must include timezone")
    return stamp.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace(".000+00:00", "+00:00")


def record(source, kind, summary, observed_at, payload, verification="SELF_REPORTED", evidence=None):
    if source not in SOURCES or verification not in VERIFICATIONS:
        raise ValueError("invalid source or verification")
    if not isinstance(kind, str) or not kind.strip() or not isinstance(summary, str) or not summary.strip():
        raise ValueError("kind and summary are required")
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    if evidence is None:
        evidence = []
    if not isinstance(evidence, list) or any(not isinstance(x, str) for x in evidence):
        raise ValueError("evidence must be an array of strings")
    data = dict(source=source, kind=kind, summary=summary, observed_at=_iso(observed_at),
                verification=verification, evidence=evidence, payload=payload)
    return dict(id=_digest(data), **data)


def envelope(records):
    if not isinstance(records, list) or len(records) > MAX_RECORDS:
        raise ValueError("record limit exceeded")
    ids = set()
    for row in records:
        if not isinstance(row, dict) or set(row) != {"id", "source", "kind", "summary", "observed_at", "payload", "verification", "evidence"}:
            raise ValueError("invalid record")
        checked = record(row["source"], row["kind"], row["summary"], row["observed_at"],
                         row["payload"], row["verification"], row["evidence"])
        if checked["id"] != row["id"] or checked["observed_at"] != row["observed_at"]:
            raise ValueError("record digest mismatch")
        if row["id"] in ids:
            raise ValueError("duplicate record")
        ids.add(row["id"])
    return {"schema": SCHEMA, "records": records}


def from_doctor_report(report):
    if isinstance(report, dict) and report.get("schema") == SCHEMA:
        return envelope(report["records"])
    if not isinstance(report, dict):
        raise ValueError("expected object")
    if "events" in report:
        if not isinstance(report["events"], list):
            raise ValueError("events must be a list")
        rows = []
        for event in report["events"]:
            # Event is a diagnostic suggestion, NOT proof of recovery.
            observed = event.get("timestamp")
            rows.append(record("infra-doctor", "log-triage", event.get("category") or "Log event",
                               observed, event, "SELF_REPORTED"))
        return envelope(rows)
    if "source" in report and "target" in report:
        observed = report.get("observed_at")
        if not observed:
            raise ValueError("live diagnosis has no timestamp: add observed_at explicitly")
        return envelope([record("infra-doctor", "network-diagnosis",
                                "Network diagnosis: " + str(report["target"]), observed,
                                report, "LIVE_OBSERVED")])
    raise ValueError("unsupported InfraDoctor report")


def from_netlab_backup(backup):
    if isinstance(backup, dict) and backup.get("schema") == SCHEMA:
        return envelope(backup["records"])
    if not isinstance(backup, dict) or not isinstance(backup.get("records"), list):
        raise ValueError("expected NETLAB backup with records array")
    result = []
    for item in backup["records"]:
        if not isinstance(item, dict):
            raise ValueError("invalid NETLAB record")
        observed = item.get("timestamp") or item.get("date") or item.get("createdAt")
        if not observed:
            raise ValueError("NETLAB record has no timestamp; export via browser bridge or supply timestamp")
        # Self-asserted evidence and review flags cannot establish authenticity.
        simulated = True
        result.append(record("netlab", "training-result",
                             str(item.get("labId") or item.get("title") or "NETLAB exercise"),
                             observed, item, "SIMULATED" if simulated else "SELF_REPORTED"))
    return envelope(result)


def merge(*bundles):
    combined = {}
    for bundle in bundles:
        for row in envelope(bundle["records"])["records"]:
            combined.setdefault(row["id"], row)
    return envelope(list(combined.values()))


def load(path):
    path = Path(path)
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("file too large")
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description="Read-only evidence exchange; never modify original backups.")
    parser.add_argument("mode", choices=["doctor", "netlab", "validate", "merge"])
    parser.add_argument("inputs", nargs="+")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    if args.mode == "merge":
        value = merge(*(load(p) for p in args.inputs))
    elif len(args.inputs) != 1:
        parser.error("exactly one input required for this mode")
    elif args.mode == "doctor":
        value = from_doctor_report(load(args.inputs[0]))
    elif args.mode == "netlab":
        value = from_netlab_backup(load(args.inputs[0]))
    else:
        value = envelope(load(args.inputs[0])["records"])
    output = Path(args.out)
    if any(str(output.resolve()) == str(Path(p).resolve()) for p in args.inputs):
        parser.error("output must differ from input")
    output.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(value['records'])} evidence record(s) exported to {output}")


if __name__ == "__main__":
    main()
