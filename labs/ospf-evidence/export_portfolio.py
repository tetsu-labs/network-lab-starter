"""Export a reviewed OSPF session into the shared NETLAB evidence contract.

This converter does not run Packet Tracer or authenticate the operator.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "shared"))
import lab
from evidence_bridge import envelope, record
from portfolio_report import markdown

def convert(folder: Path) -> dict:
    result = lab.review(folder)
    session = result["session"]
    observed = session.get("finished_at") or session.get("started_at") or session["created"]
    # The validation script cannot establish that the CLI captures are genuine.
    # A complete self-reported lab is still SELF_REPORTED, never LIVE_OBSERVED.
    verification = "SELF_REPORTED" if result["classification"] == "SELF_REPORTED_COMPLETE" else "SIMULATED"
    attachments = [
        {"path": f["path"], "sha256": f["sha256"], "bytes": f["bytes"]}
        for f in result["files"]
    ]
    payload = {
        "lab": "ospf-evidence-v1",
        "environment": session.get("environment", "Packet Tracer"),
        "result": result["classification"],
        "self_reported_passed": result["passed"],
        "total_checks": result["total"],
        "incomplete_count": len(result["issues"]),
        "issues": result["issues"],
        "seconds": result["seconds"],
        "hints_used": result["hints"],
        "cause": session.get("cause", ""),
        "recovery_steps": session.get("recovery_steps", ""),
        "rollback_condition": session.get("rollback_condition", ""),
        "outage_observation": session.get("outage_observation", ""),
        "files": attachments,
        "independent_verification": False,
        "execution_verified_by_tool": False,
    }
    row = record(
        "netlab", "ospf-evidence",
        "OSPF: 障害注入・復旧・切り戻し（本人申告）",
        observed, payload, verification,
        [f["path"] for f in attachments],
    )
    return envelope([row])

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path)
    parser.add_argument("--out", type=Path, required=True,
                        help="Common evidence JSON output, outside session")
    parser.add_argument("--markdown", type=Path,
                        help="Optional recruiter-readable Markdown output")
    args = parser.parse_args()
    src = args.session.resolve()
    targets = [args.out.resolve()] + ([args.markdown.resolve()] if args.markdown else [])
    for dest in targets:
        if dest == src or src in dest.parents:
            parser.error("export files must be outside the session directory")
    if len(set(targets)) != len(targets):
        parser.error("output paths must differ")
    bundle = convert(args.session)
    # No writes until validation of the session and destinations has completed.
    args.out.write_text(json.dumps(bundle, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.markdown:
        args.markdown.write_text(markdown(bundle), encoding="utf-8")
    status = bundle["records"][0]["payload"]["result"]
    print(f"Exported {status}; third-party verification NOT established.")
    return 0 if status == "SELF_REPORTED_COMPLETE" else 2

if __name__ == "__main__":
    raise SystemExit(main())
