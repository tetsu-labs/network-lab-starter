"""Real local probes, static analysis and read-only cloud checks; no cloud writes."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import parse_qs

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"apps/linux-fault-lab"))
import verification as v

def cmd(args, *, data=None, timeout=120, check=True, env=None):
    return subprocess.run(args,input=data,capture_output=True,timeout=timeout,check=check,env=env,cwd=ROOT)

def record(adapter,case,mode,checks,inputs):
    return v.seal(v.definition(adapter,case,checks),mode,checks,input_sha256=v.digest(inputs))

def states(checks):
    v.require(all(type(x) is bool for x in checks.values()),"Invalid probe output")
    return {k:"PASS" if x else "FAIL" for k,x in checks.items()}

def containerlab():
    # Run only on a disposable host with Docker and Containerlab preinstalled.
    name="netlab"+secrets.token_hex(5)
    topology={"name":name,"topology":{"nodes":{"a":{"kind":"linux","image":"busybox:1.37.0","cmd":"sleep 600"},"b":{"kind":"linux","image":"busybox:1.37.0","cmd":"sleep 600"}},"links":[{"endpoints":["a:eth1","b:eth1"]}]}}
    checks=dict.fromkeys(["baseline","fault","restoration","cleanup"],"NOT_RUN")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"trial.clab.yml";path.write_text(json.dumps(topology))
        prefix=[] if os.geteuid()==0 else ["sudo","-n"]
        clab=prefix+["containerlab"]
        docker=prefix+["docker"]
        a="clab-"+name+"-a";b="clab-"+name+"-b"
        def execute(node,*args,check=True):
            return cmd(docker+["exec",node,*args],check=check,timeout=20)
        def ping():
            r=execute(a,"ping","-I","eth1","-c","1","-W","1","192.0.2.2",check=False)
            v.require(r.returncode in (0,1),"Unexpected ping error")
            return r.returncode==0
        try:
            cmd(clab+["deploy","-t",str(path)],timeout=180)
            for node,ip in ((a,"192.0.2.1/30"),(b,"192.0.2.2/30")):
                execute(node,"ip","addr","add",ip,"dev","eth1")
                execute(node,"ip","link","set","eth1","up")
            checks["baseline"]="PASS" if ping() else "FAIL"
            execute(a,"ip","link","set","eth1","down")
            checks["fault"]="PASS" if not ping() else "FAIL"
            execute(a,"ip","link","set","eth1","up")
            checks["restoration"]="PASS" if ping() else "FAIL"
        finally:
            r=cmd(clab+["destroy","-t",str(path),"--cleanup"],check=False,timeout=180)
            # Check owned node names no longer appear.
            ls=cmd(docker+["ps","-a","--format","{{.Names}}"]).stdout.decode().splitlines()
            checks["cleanup"]="PASS" if r.returncode==0 and a not in ls and b not in ls else "FAIL"
    return record("containerlab-link","link-recovery","local-observed",checks,topology)

def batfish():
    image="batfish/allinone@sha256:b84bccae9a506619e0aeb9f228595e838810c2e26a426d1ec48c25d5a1c4276c"
    name="netlab-batfish-"+secrets.token_hex(5)
    configs={p.name:p.read_text() for p in sorted((ROOT/"dist/original/network-lab/configs").glob("R*.txt"))}
    v.require(len(configs)==3,"Missing original OSPF configurations")
    # Probe/code are trusted repository source; configurations remain local to the container.
    with tempfile.TemporaryDirectory() as t:
        path=Path(t)/"configs.json";path.write_bytes(v.canonical(configs))
        def bf_command(args,**kwargs):
            try:
                return cmd(args,**kwargs)
            except subprocess.CalledProcessError as exc:
                # Only this synthetic probe: errors contain no cloud credentials or user evidence.
                print("Batfish stage:",args[:2],file=sys.stderr)
                print(exc.stderr.decode(errors="replace")[-4000:],file=sys.stderr)
                print(exc.stdout.decode(errors="replace")[-2000:],file=sys.stderr)
                raise
        bf_command(["docker","run","-d","--name",name,image],timeout=180)
        try:
            bf_command(["docker","cp",str(ROOT/"scripts/batfish_probe.py"),name+":/tmp/probe.py"])
            bf_command(["docker","cp",str(path),name+":/tmp/configs.json"])
            r=bf_command(["docker","exec",name,"sh","-c","python3 -u /tmp/probe.py < /tmp/configs.json"],timeout=240)
            # Client may print initialization status; parse last line only.
            result=json.loads(r.stdout.decode().strip().splitlines()[-1])
            v.require(set(result)=={"baseline","fault","restoration"},"Incomplete Batfish result")
            checks=states(result)
        finally:
            cmd(["docker","rm","-f",name],timeout=60)
    return record("batfish-ospf","ospf-route-recovery","static-analysis",checks,{"image":image,"configs":configs})

def terraform():
    r=cmd(["node",str(ROOT/"scripts/validate_terraform.mjs"),"--local-only","--json"],timeout=300)
    checks=json.loads(r.stdout)
    v.require(set(checks)=={"lab-1","lab-5","lab-9"},"Incomplete local lifecycle")
    return record("terraform-local","local-lifecycle","local-observed",checks,{"source":v.digest((ROOT/"dist/terraform-data.js").read_text()),"version":cmd(["terraform","version","-json"]).stdout.decode()})

def sg_checks(data, group, port, cidr):
    v.require(type(port) is int and 1<=port<=65535,"Invalid port")
    network=str(ipaddress.IPv4Network(cidr,strict=True))
    groups=data.get("SecurityGroups",[])
    match=type(groups) is list and len(groups)==1 and groups[0].get("GroupId")==group
    # Exact single IPv4 TCP rule; reject additional sources, ranges, IPv6, groups, prefixes.
    exact=False
    if match:
        rules=groups[0].get("IpPermissions",[])
        if type(rules) is list and len(rules)==1:
            r=rules[0]
            ranges=r.get("IpRanges",[])
            exact=(r.get("IpProtocol")=="tcp" and r.get("FromPort")==port and r.get("ToPort")==port
                   and len(ranges)==1 and ranges[0].get("CidrIp")==network
                   and not any(r.get(k) for k in ("Ipv6Ranges","UserIdGroupPairs","PrefixListIds")))
    return states({"group_match":match,"ingress_exact":bool(exact)})

def aws_read(group,region,profile,port,cidr,endpoint=None):
    v.require(re.fullmatch(r"sg-[a-f0-9]{8,17}",group) is not None,"Invalid SG ID")
    v.require(re.fullmatch(r"(us|eu|ap|sa|ca|me|af|il|mx)-[a-z]+-[0-9]",region) and not region.startswith("us-gov"),"Standard commercial region required")
    v.require(type(port) is int and 1<=port<=65535,"Invalid port")
    cidr=str(ipaddress.IPv4Network(cidr,strict=True))
    args=["aws","ec2","describe-security-groups","--group-ids",group,"--region",region,"--output","json","--no-cli-pager","--cli-connect-timeout","5","--cli-read-timeout","10"]
    env={k:w for k,w in os.environ.items() if not k.startswith("AWS_ENDPOINT_URL")}
    env["AWS_MAX_ATTEMPTS"]="1"
    if endpoint is None:
        v.require(bool(profile) and not profile.startswith("-"),"Explicit AWS profile required")
        args+=["--profile",profile,"--endpoint-url",f"https://ec2.{region}.amazonaws.com"]
    else:
        v.require(re.fullmatch(r"http://127\.0\.0\.1:[0-9]+",endpoint),"Mock endpoint must be loopback")
        args+=["--no-sign-request","--endpoint-url",endpoint]
        env={k:w for k,w in env.items() if not k.startswith("AWS_")}
        env.update(AWS_EC2_METADATA_DISABLED="true",AWS_MAX_ATTEMPTS="1",NO_PROXY="127.0.0.1")
    r=cmd(args,env=env,timeout=30)
    data=json.loads(r.stdout)
    checks=sg_checks(data,group,port,cidr)
    mode="mock-observed" if endpoint else "cloud-readonly"
    return record("aws-sg-mock" if endpoint else "aws-sg-readonly","sg-ingress",mode,checks,{"group":group,"region":region,"port":port,"cidr":cidr,"response":data})

def aws_mock(fault=False):
    group="sg-12345678"
    cidr="0.0.0.0/0" if fault else "192.0.2.0/24"
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            params=parse_qs(self.rfile.read(int(self.headers["Content-Length"])).decode())
            if params.get("Action")!=["DescribeSecurityGroups"] or params.get("GroupId.1")!=[group]:
                self.send_error(400);return
            raw=f"""<DescribeSecurityGroupsResponse xmlns="http://ec2.amazonaws.com/doc/2016-11-15/"><requestId>mock</requestId><securityGroupInfo><item><groupId>{group}</groupId><groupName>mock</groupName><ipPermissions><item><ipProtocol>tcp</ipProtocol><fromPort>443</fromPort><toPort>443</toPort><ipRanges><item><cidrIp>{cidr}</cidrIp></item></ipRanges></item></ipPermissions></item></securityGroupInfo></DescribeSecurityGroupsResponse>""".encode()
            self.send_response(200);self.send_header("Content-Type","text/xml");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
        def log_message(self,*args): pass
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
        try: return aws_read(group,"us-east-1",None,443,"192.0.2.0/24",f"http://127.0.0.1:{server.server_port}")
        finally: server.shutdown();t.join()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("adapter",choices=["containerlab","batfish","terraform","aws-mock","aws-readonly"])
    p.add_argument("--out",type=Path,required=True);p.add_argument("--fault",action="store_true")
    p.add_argument("--group");p.add_argument("--region");p.add_argument("--profile");p.add_argument("--port",type=int,default=443);p.add_argument("--cidr")
    a=p.parse_args()
    try:
        v.require(not a.out.exists(),"Output already exists")
        if a.adapter=="aws-readonly":
            v.require(all((a.group,a.region,a.profile,a.cidr)),"Explicit group, region, profile, CIDR required")
            result=aws_read(a.group,a.region,a.profile,a.port,a.cidr)
        elif a.adapter=="aws-mock": result=aws_mock(a.fault)
        else: result={"containerlab":containerlab,"batfish":batfish,"terraform":terraform}[a.adapter]()
        v.write_new(a.out,result); print(json.dumps(v.verify(result)))
        return 0 if result["payload"]["result"]=="PASS" else 1
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as e:
        print("Probe failed:",type(e).__name__,file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
