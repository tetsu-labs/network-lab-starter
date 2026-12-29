import json
from pathlib import Path
import subprocess
import unittest
import verify_evidence as a
import verification as v

class AdapterTests(unittest.TestCase):
    def test_packet_templates(self):
        for lab in range(4):
            d=v.read_json(a.ROOT/"labs"/f"packet-lab{lab}"/"session-template.json")
            r=a.imported("packet-tracer",d)
            self.assertEqual(v.verify(r)["result"],"UNVERIFIED")
            d["results"][0]["status"]="PASS"
            with self.assertRaises(ValueError): a.imported("packet-tracer",d)
            d["results"][0].update(actual="synthetic",evidence="synthetic")
            self.assertEqual(v.verify(a.imported("packet-tracer",d))["result"],"UNVERIFIED")
            d["results"].pop()
            with self.assertRaises(ValueError): a.imported("packet-tracer",d)
    def test_legacy_never_passes(self):
        for adapter,data in [
            ("it-quest",{"format":"IT-QUEST-1","records":{"gitQuest.v1":"{}"}}),
            ("netlab",{"records":[{"passed":True}]}),
            ("legacy-linux",{"schema":"infra-evidence/v1","checks":{"assessment":"OK"}})
        ]:
            self.assertEqual(v.verify(a.imported(adapter,data))["result"],"UNVERIFIED")
    def test_replay_existing_models(self):
        js="""import {cases,startBlind,stepBlind,finishBlind} from './dist/aws-blind.js';
import {faults} from './dist/terraform-data.js';
let out=[];
for(const pool of [cases,faults]){
 for(const right of [true,false]){
 const s=startBlind([],0,()=>0,[],pool);
 const c=pool[0],wrong=pool[1];
 stepBlind(s,'observe','',1,pool);
 stepBlind(s,'diagnose',right?c.cause:wrong.cause,2,pool);
 stepBlind(s,'repair',c.fix,3,pool);
 stepBlind(s,'verify','',4,pool);
 out.push(pool===cases?finishBlind(s,5):finishBlind(s,5,pool,'Terraform模擬','ローカル模擬（Terraform未実行）'));
 }}
console.log(JSON.stringify(out));"""
        records=json.loads(subprocess.check_output(["node","--input-type=module","-e",js],cwd=a.ROOT))
        for data in records:
            r=a.replay(data)
            self.assertEqual(v.verify(r)["mode"],"simulation-replay")
            self.assertEqual(v.verify(r)["result"],"PASS" if data["pass"] else "FAIL")
            self.assertEqual(a.compare_replay(r, a.replay(data), r["sha256"])["replay"],"MATCH")
            with self.assertRaises(ValueError): a.compare_replay(r, a.replay(data), "0"*64)
            data["pass"]=not data["pass"]
            with self.assertRaises(ValueError): a.replay(data)
