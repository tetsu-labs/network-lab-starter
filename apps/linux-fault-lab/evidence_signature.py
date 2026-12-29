"""Detached Ed25519 signature; verifier supplies independently trusted public key."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
import sys
import verification as v

def openssl(*args):
    r = subprocess.run(["openssl", *map(str,args)], capture_output=True, timeout=15, check=True)
    return r.stdout

def fingerprint(public):
    der=openssl("pkey","-pubin","-in",public,"-outform","DER")
    v.require(len(der)==44 and der.startswith(bytes.fromhex("302a300506032b6570032100")),"Ed25519 public key required")
    return hashlib.sha256(der).hexdigest()

def sign(evidence, private, output):
    data=v.read_json(evidence); v.verify(data)
    der=openssl("pkey","-in",private,"-pubout","-outform","DER")
    v.require(len(der)==44 and der.startswith(bytes.fromhex("302a300506032b6570032100")),"Ed25519 private key required")
    with tempfile.TemporaryDirectory() as t:
        p=Path(t); msg=p/"message"; sig=p/"signature"
        msg.write_bytes(v.canonical(data))
        openssl("pkeyutl","-sign","-rawin","-inkey",private,"-in",msg,"-out",sig)
        v.require(sig.stat().st_size==64,"Ed25519 key required")
        with Path(output).open("xb") as f: f.write(sig.read_bytes())

def verify_signed(evidence, signature, public, expected_fingerprint):
    data=v.read_json(evidence); result=v.verify(data)
    v.require(v.valid_hash(expected_fingerprint) and fingerprint(public)==expected_fingerprint,"Untrusted public key fingerprint")
    with Path(signature).open("rb") as f: raw=f.read(65)
    v.require(len(raw)==64,"Invalid Ed25519 signature length")
    with tempfile.TemporaryDirectory() as t:
        p=Path(t); msg=p/"message"; sig=p/"signature"
        msg.write_bytes(v.canonical(data)); sig.write_bytes(raw)
        openssl("pkeyutl","-verify","-rawin","-pubin","-inkey",public,"-in",msg,"-sigfile",sig)
    return dict(result,signature="VALID_TRUSTED_KEY",key_sha256=expected_fingerprint)

def main():
    import json
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest="cmd",required=True)
    f=sub.add_parser("fingerprint"); f.add_argument("public")
    s=sub.add_parser("sign"); s.add_argument("evidence"); s.add_argument("--private",required=True); s.add_argument("--out",required=True)
    vfy=sub.add_parser("verify"); vfy.add_argument("evidence"); vfy.add_argument("--signature",required=True); vfy.add_argument("--public",required=True); vfy.add_argument("--fingerprint",required=True)
    a=p.parse_args()
    try:
        if a.cmd=="fingerprint": print(fingerprint(a.public))
        elif a.cmd=="sign": sign(a.evidence,a.private,a.out)
        else: print(json.dumps(verify_signed(a.evidence,a.signature,a.public,a.fingerprint)))
        return 0
    except (ValueError,OSError,TypeError,KeyError,subprocess.SubprocessError) as e:
        print("Signature verification failed:",type(e).__name__,file=sys.stderr);return 2
if __name__=="__main__": raise SystemExit(main())
