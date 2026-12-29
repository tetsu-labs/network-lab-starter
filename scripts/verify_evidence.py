"""Repository-wide read-only adapters for existing training records."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps/linux-fault-lab"))
import verification as v

def imported(adapter, data):
    """Self-reported inputs can never become an observed PASS."""
    v.require(type(data) is dict, "Expected JSON object")
    if adapter == "packet-tracer":
        lab = data.get("lab")
        v.require(type(lab) is int and 0 <= lab <= 3, "Supported packet session templates: 0–3")
        template = v.read_json(ROOT / "labs" / f"packet-lab{lab}" / "session-template.json")
        expected = [row["id"] for row in template["results"]]
        rows = data.get("results")
        v.require(type(rows) is list and len(rows) == len(expected), "Missing packet observations")
        checks = {}
        for row in rows:
            v.require(type(row) is dict and row.get("id") in expected and row["id"] not in checks, "Invalid packet observation ID")
            status = row.get("status")
            v.require(type(status) is str and status in v.STATES, "Invalid packet observation status")
            if status in ("PASS", "FAIL"):
                v.require(all(type(row.get(k)) is str and row[k].strip() for k in ("actual", "evidence")), "Observed rows need actual and evidence")
            checks[row["id"]] = status
        case = f"packet-lab{lab}"
    elif adapter == "it-quest":
        records = data.get("records")
        v.require(data.get("format") == "IT-QUEST-1" and type(records) is dict and 0 < len(records) <= 9, "Invalid IT QUEST backup")
        for key, raw in records.items():
            v.require(v.valid_id(key) and type(raw) is str and type(json.loads(raw, object_pairs_hook=v.unique)) is dict, "Invalid IT QUEST entry")
        case, checks = "backup", {"execution": "NOT_RUN"}
    elif adapter == "netlab":
        v.require(type(data.get("records")) is list and len(data["records"]) <= 5000 and all(type(r) is dict for r in data["records"]), "Invalid NETLAB backup")
        case, checks = "backup", {"execution": "NOT_RUN"}
    elif adapter == "legacy-linux":
        v.require(data.get("schema") == "infra-evidence/v1" and type(data.get("checks")) is dict, "Invalid v1 evidence")
        case, checks = "v1-import", {"execution": "NOT_RUN"}
    else:
        raise ValueError("Unknown import adapter")
    return v.seal(v.definition(adapter, case, checks), "self-reported", checks, input_sha256=v.digest(data))

def replay(data):
    """Accept one original AWS/Terraform record, not a modified result summary."""
    raw = v.canonical(data)
    v.require(len(raw) <= v.MAX_BYTES, "Input too large")
    r = subprocess.run(["node", str(ROOT / "scripts/replay-evidence.mjs")], input=raw, capture_output=True, timeout=10, check=False)
    v.require(r.returncode == 0, "Existing simulation validator rejected record")
    result = json.loads(r.stdout)
    checks = {"model_result": "PASS" if result["passed"] else "FAIL"}
    return v.seal(v.definition(result["adapter"], result["case"], checks), "simulation-replay", checks, input_sha256=v.digest(data))

def compare_replay(original, fresh, expected=None):
    report = v.verify(original, expected)
    v.verify(fresh)
    keys = ("definition", "mode", "observations", "result", "input_sha256")
    v.require(all(original["payload"][k] == fresh["payload"][k] for k in keys), "Original input or replay result mismatch")
    return dict(report, replay="MATCH")

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("adapter", choices=["packet-tracer", "it-quest", "netlab", "legacy-linux", "simulation"])
    p.add_argument("input", type=Path)
    target = p.add_mutually_exclusive_group(required=True)
    target.add_argument("--out", type=Path); target.add_argument("--check-existing", type=Path)
    p.add_argument("--expected-sha256")
    args = p.parse_args(argv)
    try:
        data = v.read_json(args.input)
        record = replay(data) if args.adapter == "simulation" else imported(args.adapter, data)
        if args.check_existing:
            print(json.dumps(compare_replay(v.read_json(args.check_existing), record, args.expected_sha256), ensure_ascii=False))
            return 0
        v.require(args.expected_sha256 is None, "Expected digest is for --check-existing")
        v.write_new(args.out, record)
        print(json.dumps(v.verify(record), ensure_ascii=False))
        print("Retain digest independently:", record["sha256"])
        return 0
    except (ValueError, KeyError, TypeError, OSError, RecursionError, subprocess.SubprocessError) as e:
        print("Adapter error:", e, file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
