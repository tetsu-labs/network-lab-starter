"""Shared infra-evidence/v2 verifier; v1 remains unchanged.

Offline verification authenticates neither the author nor the observations.
Only an externally held digest anchors integrity. Never execute submitted data.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import random
import platform
import secrets
import sys
import time

SCHEMA = "infra-evidence/v2"
TRIAL = "infra-trial/v1"
MAX_BYTES = 2_000_000
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
HEX = re.compile(r"[a-f0-9]{64}")
MODES = {"local-observed", "simulation-replay", "self-reported", "static-analysis", "mock-observed", "cloud-readonly"}
STATES = {"PASS", "FAIL", "NOT_RUN", "UNSUPPORTED"}
ADAPTERS = {"linux-fixture", "aws-blind", "terraform-blind", "packet-tracer", "it-quest", "netlab", "legacy-linux", "containerlab-link", "batfish-ospf", "terraform-local", "aws-sg-mock", "aws-sg-readonly"}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result

def read_json(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "JSON too large")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Non-finite JSON")))

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def exact(obj, keys):
    require(type(obj) is dict and set(obj) == set(keys), "Unexpected schema fields")

def valid_id(value):
    return type(value) is str and ID.fullmatch(value) is not None

def valid_hash(value):
    return type(value) is str and HEX.fullmatch(value) is not None

def definition(adapter, case, checks):
    obj = dict(schema=TRIAL, adapter=adapter, case=case, required=list(checks))
    validate_definition(obj)
    return obj

def validate_definition(d):
    exact(d, ("schema", "adapter", "case", "required"))
    require(d["schema"] == TRIAL and d["adapter"] in ADAPTERS and valid_id(d["case"]), "Invalid trial")
    keys = d["required"]
    require(type(keys) is list and 1 <= len(keys) <= 100 and all(valid_id(k) for k in keys) and len(set(keys)) == len(keys), "Invalid check IDs")

def grade(d, mode, checks):
    validate_definition(d)
    require(mode in MODES, "Invalid assurance")
    require(type(checks) is dict and set(checks) == set(d["required"]), "Missing or unexpected checks")
    require(all(type(v) is str and v in STATES for v in checks.values()), "Invalid observation")
    if mode == "self-reported":
        return "UNVERIFIED"
    if "FAIL" in checks.values():
        return "FAIL"
    if any(v != "PASS" for v in checks.values()):
        return "INCOMPLETE"
    return "PASS"

def seal(d, mode, checks, *, elapsed_ms=None, input_sha256=None, variant=None, runtime=None):
    result = grade(d, mode, checks)
    payload = dict(schema=SCHEMA, run_id=secrets.token_hex(16), captured_at=utc(),
                   definition=d, mode=mode, observations=checks, result=result,
                   elapsed_ms=elapsed_ms, input_sha256=input_sha256, variant=variant, runtime=runtime)
    envelope = {"payload": payload, "sha256": digest(payload)}
    verify(envelope)
    return envelope

def verify(envelope, expected=None):
    exact(envelope, ("payload", "sha256"))
    p = envelope["payload"]
    exact(p, ("schema", "run_id", "captured_at", "definition", "mode", "observations", "result", "elapsed_ms", "input_sha256", "variant", "runtime"))
    require(p["schema"] == SCHEMA and type(p["run_id"]) is str and re.fullmatch(r"[a-f0-9]{32}", p["run_id"]), "Invalid evidence schema")
    require(type(p["captured_at"]) is str and len(p["captured_at"]) <= 40 and dt.datetime.fromisoformat(p["captured_at"]).tzinfo is not None, "Invalid timestamp")
    require(p["elapsed_ms"] is None or type(p["elapsed_ms"]) is int and 0 <= p["elapsed_ms"] <= 86_400_000, "Invalid elapsed time")
    require(p["input_sha256"] is None or valid_hash(p["input_sha256"]), "Invalid input digest")
    require(p["variant"] is None or type(p["variant"]) is dict and set(p["variant"]) == {"seed", "components"} and type(p["variant"]["seed"]) is int and 0 <= p["variant"]["seed"] < 2**63 and type(p["variant"]["components"]) is list and 2 <= len(p["variant"]["components"]) <= 3 and all(valid_id(k) for k in p["variant"]["components"]) and len(set(p["variant"]["components"])) == len(p["variant"]["components"]), "Invalid variant")
    require(p["runtime"] is None or type(p["runtime"]) is dict and set(p["runtime"]) == {"platform", "python", "implementation_sha256"} and all(type(p["runtime"][k]) is str and 0 < len(p["runtime"][k]) <= 80 for k in ("platform", "python")) and valid_hash(p["runtime"]["implementation_sha256"]), "Invalid runtime")
    d = p["definition"]
    computed = grade(d, p["mode"], p["observations"])
    allowed = {"linux-fixture": "local-observed", "aws-blind": "simulation-replay", "terraform-blind": "simulation-replay"}
    external = {
        "containerlab-link": ("local-observed", ["baseline", "fault", "restoration", "cleanup"]),
        "batfish-ospf": ("static-analysis", ["baseline", "fault", "restoration"]),
        "terraform-local": ("local-observed", ["lab-1", "lab-5", "lab-9"]),
        "aws-sg-mock": ("mock-observed", ["group_match", "ingress_exact"]),
        "aws-sg-readonly": ("cloud-readonly", ["group_match", "ingress_exact"]),
    }
    if d["adapter"] in external:
        mode, keys = external[d["adapter"]]
        allowed[d["adapter"]] = mode
        require(d["required"] == keys and p["input_sha256"] is not None, "Invalid external check contract")
    require(p["mode"] == allowed.get(d["adapter"], "self-reported"), "Adapter/assurance mismatch")
    if d["adapter"] == "linux-fixture":
        require(d["required"] == ["initial_fault", "restoration", "metadata_unchanged", "cleanup"], "Invalid Linux check contract")
        require(p["runtime"] is not None and (p["variant"] is not None) == (d["case"] == "multi"), "Missing Linux runtime or variant")
    else:
        require(p["runtime"] is None and p["variant"] is None, "Unexpected runtime or variant")
    if d["adapter"] in ("aws-blind", "terraform-blind"):
        require(d["required"] == ["model_result"], "Invalid simulation check contract")
    require(p["result"] == computed, "Grade mismatch")
    require(valid_hash(envelope["sha256"]) and secrets.compare_digest(envelope["sha256"], digest(p)), "Digest mismatch")
    if expected is not None:
        require(valid_hash(expected) and secrets.compare_digest(expected, envelope["sha256"]), "External digest mismatch")
    return {"integrity": "EXTERNAL_DIGEST_MATCH" if expected is not None else "SELF_DIGEST_MATCH",
            "result": computed, "mode": p["mode"], "authorship": "UNVERIFIED", "execution_authenticity": "UNVERIFIED"}

def write_new(path, envelope):
    data = canonical(envelope) + b"\n"
    require(len(data) <= MAX_BYTES, "Evidence too large")
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
        stream.write(data)

def state_snapshot(session, lab):
    # Only fixtures created by this run, not user-submitted session paths.
    _, _, meta = lab.load(session)
    sessions = [session]
    if meta["kind"] == "multi":
        sessions += lab.multi_lab.paths(session, meta)
    return {str(p / "state.json"): hashlib.sha256((p / "state.json").read_bytes()).hexdigest() for p in sessions}

def unchanged(snapshot):
    try:
        return all(not Path(p).is_symlink() and Path(p).is_file() and hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in snapshot.items())
    except OSError:
        return False

def run_linux(base, case, count, repair, seed=None):
    """Operator-controlled local fixture, not a hostile-user sandbox."""
    import faultlab as lab
    require(sys.platform.startswith("linux") and os.geteuid() != 0, "Use non-root Linux")
    require(case == "multi" or case in lab.CASES, "Unknown fault")
    # Never automatically create a session in a pre-existing learner directory.
    base = Path(base).resolve()
    require(not base.exists(), "Use a new trial directory")
    require(seed is None or case == "multi" and type(seed) is int and 0 <= seed < 2**63, "Seed is only for multi, 0..2^63-1")
    base.mkdir(mode=0o700, parents=False)
    if case == "multi":
        seed = secrets.randbits(63) if seed is None else seed
    session = lab.setup(base, case, count, rng=random.Random(seed) if case == "multi" else None)
    snapshot = state_snapshot(session, lab)
    variant = None
    if case == "multi":
        _, _, meta = lab.load(session)
        variant = {"seed": seed, "components": [lab.load(p)[2]["kind"] for p in lab.multi_lab.paths(session, meta)]}
    source = Path(__file__).resolve().parent
    names = ["verification.py", "faultlab.py", "multi_lab.py", "lab_service.py", "chain_lab.py", "dns_lab.py", "docker_lab.py", "resource_lab.py", "storage_lab.py"]
    runtime = {"platform": platform.system() + "/" + platform.machine(), "python": platform.python_version(), "implementation_sha256": digest({n: hashlib.sha256((source/n).read_bytes()).hexdigest() for n in names})}
    start = time.monotonic_ns()
    checks = dict(initial_fault="NOT_RUN", restoration="NOT_RUN", metadata_unchanged="NOT_RUN", cleanup="NOT_RUN")
    try:
        initial = lab.check(session)
        checks["initial_fault"] = "FAIL" if initial["passed"] or initial.get("components_passed", 0) else "PASS"
        if checks["initial_fault"] == "PASS":
            repair(session / "work")
            checks["metadata_unchanged"] = "PASS" if unchanged(snapshot) else "FAIL"
            if checks["metadata_unchanged"] == "PASS":
                checks["restoration"] = "PASS" if lab.check(session)["passed"] else "FAIL"
    finally:
        elapsed = (time.monotonic_ns() - start) // 1_000_000
        if unchanged(snapshot):
            try:
                lab.cleanup(session)
                checks["cleanup"] = "PASS"
            except Exception:
                checks["cleanup"] = "FAIL"
        else:
            checks["metadata_unchanged"] = "FAIL"
            checks["cleanup"] = "NOT_RUN"
            print("Fixture metadata changed: automatic cleanup withheld; operator must inspect the original fixture.", file=sys.stderr)
    return seal(definition("linux-fixture", case, checks), "local-observed", checks,
                elapsed_ms=elapsed, input_sha256=digest(snapshot), variant=variant, runtime=runtime)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    v = sub.add_parser("verify"); v.add_argument("file", type=Path); v.add_argument("--expected-sha256")
    r = sub.add_parser("linux"); r.add_argument("--base", type=Path, required=True); r.add_argument("--case", default="multi"); r.add_argument("--count", type=int, choices=(2,3), default=3); r.add_argument("--out", type=Path, required=True); r.add_argument("--seed", type=int)
    args = parser.parse_args(argv)
    try:
        if args.action == "verify":
            result = verify(read_json(args.file), args.expected_sha256)
            print(json.dumps(result, ensure_ascii=False))
            return 0
        require(not args.out.exists(), "Output already exists")
        def interact(work):
            print("Work directory:", work, file=sys.stderr)
            print((work / "MISSION.txt").read_text(), file=sys.stderr)
            input("Repair in another terminal; press Enter to verify: ")
        record = run_linux(args.base, args.case, args.count, interact, args.seed)
        write_new(args.out, record)
        print(json.dumps(verify(record), ensure_ascii=False))
        print("Retain digest independently:", record["sha256"])
        return 0 if record["payload"]["result"] == "PASS" else 1
    except (ValueError, TypeError, KeyError, OSError, RuntimeError, RecursionError) as e:
        print("Verification error:", e, file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
