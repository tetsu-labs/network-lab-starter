import copy
import json
from types import SimpleNamespace
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import verify_external as e
import verification as v
import evidence_signature as sig

class ExternalTests(unittest.TestCase):
    def test_sg_exact_and_extra(self):
        group="sg-12345678"
        rule={"IpProtocol":"tcp","FromPort":443,"ToPort":443,"IpRanges":[{"CidrIp":"192.0.2.0/24"}]}
        obj={"SecurityGroups":[{"GroupId":group,"IpPermissions":[rule]}]}
        def grade(x): return e.sg_checks(x,group,443,"192.0.2.0/24")["ingress_exact"]
        self.assertEqual(grade(obj),"PASS")
        for key,value in [("IpProtocol","-1"),("ToPort",444),("IpRanges",[{"CidrIp":"0.0.0.0/0"}]),("Ipv6Ranges",[{"CidrIpv6":"::/0"}]),("UserIdGroupPairs",[{"GroupId":"sg-12345678"}]),("PrefixListIds",[{"PrefixListId":"pl-123"}])]:
            x=copy.deepcopy(obj);x["SecurityGroups"][0]["IpPermissions"][0][key]=value
            self.assertEqual(grade(x),"FAIL")
        x=copy.deepcopy(obj);x["SecurityGroups"][0]["IpPermissions"].append(rule)
        self.assertEqual(grade(x),"FAIL")
    def test_external_contracts(self):
        r=e.record("aws-sg-mock","sg-ingress","mock-observed",{"group_match":"PASS","ingress_exact":"FAIL"},{"synthetic":True})
        self.assertEqual(v.verify(r)["result"],"FAIL")
        r["payload"]["mode"]="cloud-readonly";r["sha256"]=v.digest(r["payload"])
        with self.assertRaises(ValueError):v.verify(r)
        with self.assertRaises(ValueError):e.record("containerlab-link","link-recovery","local-observed",{"baseline":"PASS"},{})
    def test_readonly_aws_invocation(self):
        response={"SecurityGroups":[{"GroupId":"sg-12345678","IpPermissions":[{"IpProtocol":"tcp","FromPort":443,"ToPort":443,"IpRanges":[{"CidrIp":"192.0.2.0/24"}]}]}]}
        with patch.object(e,"cmd",return_value=SimpleNamespace(stdout=json.dumps(response).encode())) as c:
            proof=e.aws_read("sg-12345678","ap-northeast-1","lab",443,"192.0.2.0/24")
            args=c.call_args.args[0]
            self.assertEqual(args[:3],["aws","ec2","describe-security-groups"])
            self.assertEqual(args[args.index("--profile")+1],"lab")
            self.assertEqual(args[args.index("--endpoint-url")+1],"https://ec2.ap-northeast-1.amazonaws.com")
            self.assertEqual(v.verify(proof)["mode"],"cloud-readonly")
            self.assertEqual(v.verify(proof)["result"],"PASS")
    def test_invalid_aws_inputs_no_subprocess(self):
        with patch.object(e,"cmd") as c:
            for region,endpoint in [("invalid",None),("us-east-1","http://example.org")]:
                with self.assertRaises(ValueError):e.aws_read("sg-12345678",region,"test",443,"192.0.2.0/24",endpoint)
            c.assert_not_called()

@unittest.skipUnless(shutil.which("openssl"),"OpenSSL unavailable")
class SignatureTests(unittest.TestCase):
    def test_valid_wrong_key_rehash_tamper(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);private=d/"key.pem";public=d/"public.pem";other=d/"other.pem";otherpub=d/"otherpub.pem";proof=d/"evidence.json";signature=d/"signature"
            for pr,pu in [(private,public),(other,otherpub)]:
                sig.openssl("genpkey","-algorithm","ED25519","-out",pr)
                sig.openssl("pkey","-in",pr,"-pubout","-out",pu)
            r=e.record("terraform-local","local-lifecycle","local-observed",{k:"PASS" for k in ["lab-1","lab-5","lab-9"]},{"synthetic":True})
            v.write_new(proof,r);sig.sign(proof,private,signature)
            anchor=sig.fingerprint(public)
            self.assertEqual(sig.verify_signed(proof,signature,public,anchor)["signature"],"VALID_TRUSTED_KEY")
            with self.assertRaises(ValueError):sig.verify_signed(proof,signature,otherpub,anchor)
            with self.assertRaises(FileExistsError):sig.sign(proof,private,signature)
            r["payload"]["observations"]["lab-1"]="FAIL";r["payload"]["result"]="FAIL";r["sha256"]=v.digest(r["payload"]);proof.write_bytes(v.canonical(r))
            with self.assertRaises(Exception):sig.verify_signed(proof,signature,public,anchor)
