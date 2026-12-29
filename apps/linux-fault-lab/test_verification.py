import copy
import json
import os
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch
import verification as v

class ContractTests(unittest.TestCase):
    def record(self):
        return v.seal(v.definition("aws-blind", "iam", ["model_result"]), "simulation-replay", {"model_result": "PASS"})

    def test_anchor_and_tamper(self):
        r = self.record()
        anchor = r["sha256"]
        self.assertEqual(v.verify(r, anchor)["integrity"], "EXTERNAL_DIGEST_MATCH")
        self.assertEqual(v.verify(r)["authorship"], "UNVERIFIED")
        self.assertEqual(v.verify(r)["execution_authenticity"], "UNVERIFIED")
        r["payload"]["observations"]["model_result"] = "FAIL"
        with self.assertRaises(ValueError): v.verify(r)
        r["payload"]["result"] = "FAIL"
        r["sha256"] = v.digest(r["payload"])
        self.assertEqual(v.verify(r)["result"], "FAIL")
        with self.assertRaises(ValueError): v.verify(r, anchor)

    def test_grade_mismatch_with_new_digest(self):
        r = self.record()
        r["payload"]["result"] = "FAIL"
        r["sha256"] = v.digest(r["payload"])
        with self.assertRaises(ValueError): v.verify(r)

    def test_claim_never_upgraded(self):
        d = v.definition("packet-tracer", "packet-lab0", ["N01"])
        r = v.seal(d, "self-reported", {"N01": "PASS"})
        self.assertEqual(v.verify(r)["result"], "UNVERIFIED")
        with self.assertRaises(ValueError): v.seal(d, "local-observed", {"N01": "PASS"})

    def test_incomplete_missing_unknown(self):
        d = v.definition("aws-blind", "iam", ["model_result"])
        self.assertEqual(v.grade(d, "simulation-replay", {"model_result":"NOT_RUN"}), "INCOMPLETE")
        for checks in ({}, {"model_result":True}, {"model_result":"PASS", "extra":"PASS"}):
            with self.assertRaises(ValueError): v.grade(d, "simulation-replay", checks)

    def test_duplicate_json_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)/"record.json"
            v.write_new(p, self.record())
            with self.assertRaises(FileExistsError): v.write_new(p, self.record())
            self.assertEqual(v.verify(v.read_json(p))["result"], "PASS")
            p.write_text('{"a":1,"a":2}')
            with self.assertRaises(ValueError): v.read_json(p)

@unittest.skipUnless(sys.platform.startswith("linux") and os.geteuid()!=0, "non-root Linux required")
class RealTests(unittest.TestCase):
    def test_real_permission(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)/"new"
            r = v.run_linux(base,"permission",3,lambda w:(w/"start.sh").chmod(0o700))
            self.assertEqual(v.verify(r)["result"], "PASS")
            self.assertEqual(v.verify(r)["mode"], "local-observed")
            with self.assertRaises(ValueError): v.run_linux(base,"permission",3,lambda w:None)

    def test_unrestored_and_metadata(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)
            self.assertEqual(v.run_linux(base/"a","permission",3,lambda w:None)["payload"]["result"],"FAIL")
            def change(w):
                p=w.parent/"state.json"
                m=json.loads(p.read_text()); m["hints"]=100; p.write_text(json.dumps(m))
                (w/"start.sh").chmod(0o700)
            r=v.run_linux(base/"b","permission",3,change)["payload"]
            self.assertEqual(r["result"],"FAIL")
            self.assertEqual(r["observations"]["restoration"],"NOT_RUN")

    def test_seed_and_partial_multi(self):
        import multi_lab
        seed=next(i for i in range(1000) if set(multi_lab.choose(2,random.Random(i)))=={"permission","restore"})
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)
            def fix(w, all_cases):
                for child in w.glob("component-*"):
                    if (child/"start.sh").exists(): (child/"start.sh").chmod(0o700)
                    elif all_cases: (child/"data.txt").write_bytes((child/"backup.txt").read_bytes())
            first=v.run_linux(base/"a","multi",2,lambda w:fix(w,False),seed)["payload"]
            second=v.run_linux(base/"b","multi",2,lambda w:fix(w,True),seed)["payload"]
            self.assertEqual(first["variant"],second["variant"])
            self.assertEqual(first["result"],"FAIL")
            self.assertEqual(second["result"],"PASS")
