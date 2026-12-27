#!/usr/bin/env python3
"""Privacy-minimized, read-only evidence adapter for InfraDoctor v0.1."""
import argparse, datetime, json, os, sys
from pathlib import Path
import faultlab as lab
import assessment

SCHEMA='infra-evidence/v1'
STATUS={'OK','FAIL','UNKNOWN'}

def envelope(source, kind, checks, **extra):
    return {'schema':SCHEMA,'source':source,'kind':kind,'captured_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checks':checks,**extra}

def diagnostic(data):
    if not isinstance(data,dict) or data.get('source')!='live-local':
        raise ValueError('InfraDoctor live-local diagnose JSON required')
    checks={}
    for key in ('interfaces','routes','dns','tcp'):
        item=data.get(key)
        if not isinstance(item,dict) or item.get('status') not in STATUS:
            raise ValueError('Invalid diagnostic status: '+key)
        checks[key]=item['status']
    return envelope('live-local','diagnostic',checks,limitations=['TCP success does not establish application health','Root cause unverified','Raw addresses, hostnames and logs omitted'])

def session(path):
    _,_,m=lab.load(path)
    r=lab.check(path)
    return envelope('training','session',{'restoration':'OK' if r['passed'] else 'FAIL'},case=m['kind'],seconds=r['seconds'],hints=r['hints'],limitations=['Fixture state only; not production health'])

def exam(path):
    m=assessment.read(path); rs=m['results']; n=sum(r['passed'] for r in rs)
    return envelope('training','assessment',{'assessment':'UNKNOWN' if len(rs)<10 else 'OK' if n>=8 else 'FAIL'},completed=len(rs),passed=n,total=10,timed_passed=sum(r.get('timed_pass',False) for r in rs),timings=[{k:r.get(k) for k in ('case','diagnosis_seconds','recovery_seconds','timed_pass','verification','transcript')} for r in rs],domains={g:{'completed':sum(r['domain']==g for r in rs),'passed':sum(r['domain']==g and r['passed'] for r in rs)} for g in assessment.GROUPS},limitations=['Self-attested local assessment; not professional certification'])

def main():
    p=argparse.ArgumentParser(); p.add_argument('mode',choices=['diagnostic','session','assessment']); p.add_argument('path',type=Path); a=p.parse_args()
    try:
        if a.mode=='diagnostic':
            with a.path.open('rb') as f: raw=f.read(2_000_001)
            if len(raw)>2_000_000: raise ValueError('Input exceeds 2 MB')
            result=diagnostic(json.loads(raw))
        elif a.mode=='session':
            if os.geteuid()==0: raise ValueError('Do not run as root')
            result=session(a.path)
        else: result=exam(a.path)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (ValueError,OSError,KeyError,TypeError,RuntimeError) as e: p.error(str(e))
if __name__=='__main__': main()

