#!/usr/bin/env python3
"""Sequential local assessment; self-attested, not a tamper-proof examination."""
import argparse, json, os, random, secrets, time, subprocess, shlex
from pathlib import Path
import faultlab as lab

GROUPS = {'files': ['permission','link','directory','newline'], 'config':['config','git'], 'data':['restore','checksum','space','inode','log'], 'network':['service','port','dns-record','dns-missing'], 'resources':['cpu','memory'], 'dependencies':['compound','chain-upstream','chain-route','chain-double']}
POOL={k:g for g,ks in GROUPS.items() for k in ks}

def select(previous, rng=None):
    rng=rng or random.SystemRandom()
    fresh=[k for k in POOL if k not in previous]
    if len(fresh)<10: raise ValueError('未出題の課題が10種類未満です。復習試験には --repeat を指定。')
    picks=[rng.choice([k for k in ks if k in fresh]) for ks in GROUPS.values() if any(k in fresh for k in ks)]
    picks+=rng.sample([k for k in fresh if k not in picks],10-len(picks)); rng.shuffle(picks)
    return picks

def save(p,m):
    tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(m,ensure_ascii=False,indent=2)); tmp.replace(p)

def start(base,repeat=False):
    base=base.resolve(); base.mkdir(mode=0o700,parents=True,exist_ok=True)
    seen=set()
    for p in base.glob('exam-*/exam.json'):
        m=json.loads(p.read_text()); seen.update(m['queue'])
        if m['active'] is not None: raise ValueError('既存試験に未終了の課題があります: '+str(p.parent))
    queue=select(set() if repeat else seen)
    p=base/('exam-'+secrets.token_hex(6)); p.mkdir(mode=0o700)
    save(p/'exam.json',{'queue':queue,'results':[],'active':None,'repeat':repeat,'seen_before':sorted(seen),'active_events':[]})
    return p

def read(p): return json.loads((p/'exam.json').read_text())

def next_case(p):
    m=read(p)
    if m['active']: return p/m['active']
    i=len(m['results'])
    if i==10: raise ValueError('試験終了済み')
    s=lab.setup(p/'sessions',m['queue'][i]); m['active']=str(s.relative_to(p)); m['active_events']=[]; save(p/'exam.json',m)
    return s

def record_event(p, action, text):
    """Operator-supplied notes, not captured shell execution. First cause is immutable."""
    m=read(p)
    if not m['active']: raise ValueError('先に next を実行してください')
    if not text.strip() or len(text)>2000: raise ValueError('1–2000 characters required')
    events=m.setdefault('active_events',[])
    if action=='diagnosis' and any(e['action']=='diagnosis' for e in events): raise ValueError('原因仮説は確定済みです')
    if action=='diagnosis' and not any(e['action']=='observe' for e in events): raise ValueError('先に観測記録を残してください')
    if action=='diagnosis' and lab.check(p/m['active'])['passed']: raise ValueError('復旧後に原因特定時間は記録できません')
    if len(events)>=200: raise ValueError('Event limit reached')
    _,_,meta=lab.load(p/m['active'])
    events.append({'action':action,'text':text,'seconds':max(0,round(time.time()-meta['started'])),'source':'operator-note'})
    save(p/'exam.json',m)

def run_command(p, argv):
    """Record argv and actual exit status for an explicit command in the fixture."""
    m=read(p)
    if not m['active'] or not argv: raise ValueError('Active case and command required')
    events=m.setdefault('active_events',[])
    if len(events)>=200 or len(shlex.join(argv))>2000: raise ValueError('Event limit reached')
    _,work,meta=lab.load(p/m['active'])
    event={'action':'command','text':shlex.join(argv),'source':'local-executed-command',
           'seconds':max(0,round(time.time()-meta['started'])),'exit_code':None}
    events.append(event);save(p/'exam.json',m)
    try:
        event['exit_code']=subprocess.run(argv,cwd=work,timeout=120).returncode
    except (OSError,subprocess.TimeoutExpired) as e:
        event['error']=type(e).__name__
    finally:
        event['finished_seconds']=max(0,round(time.time()-meta['started']))
        save(p/'exam.json',m)
    return event['exit_code']

def submit(p,skip=False):
    m=read(p)
    if not m['active']: raise ValueError('先に next を実行してください')
    s=p/m['active']; r=lab.check(s); k=m['queue'][len(m['results'])]
    # Resource workers expire at 10 min. Other fixtures may have shorter lifetime than exam limit.
    limit=595 if k in ('cpu','memory') else 1800
    passed=not skip and r['passed'] and r['hints']==0 and r['seconds']<=limit
    result={'case':k,'domain':POOL[k],'passed':bool(passed),'restored':bool(r['passed'] and not skip),'seconds':r['seconds'],'hints':r['hints'],'skipped':skip,'limit':limit,'first_in_exam_history':k not in m['seen_before']}
    events=m.get('active_events',[])
    diagnosis=next((e for e in events if e['action']=='diagnosis'),None)
    # Exact fixture category comparison, not validation of technical reasoning.
    result.update({'diagnosis_seconds':diagnosis['seconds'] if diagnosis and diagnosis['text'].strip()==k else None,
                   'recovery_seconds':r['seconds'] if r['passed'] and not skip else None,
                   'events':events,'verification':'local-fixture-check','diagnosis_method':'self-attested category',
                   'check':r})
    lab.cleanup(s)
    m['active_events']=[]
    m['results'].append(result); m['active']=None; save(p/'exam.json',m); return result

def report(p):
    m=read(p); rs=m['results']; n=sum(r['passed'] for r in rs)
    lines=['# Linux Skill Assessment','',f'完了: {len(rs)}/10',f'自力・制限内復旧: {n}/10',f'判定: {"未完了" if len(rs)<10 else "合格" if n>=8 else "不合格"}',f'試験履歴上の未出題: {sum(r["first_in_exam_history"] for r in rs)}/{len(rs)}','', '| 分野 | 合格/受験 |','|---|---:|']
    for g in GROUPS:
        a=[r for r in rs if r['domain']==g]; lines.append(f'| {g} | {sum(r["passed"] for r in a)}/{len(a)} |')
    lines+=['','| 問題 | 判定 | 提出秒 | 原因特定秒（自己申告） | 復旧確認秒 | ヒント |','|---|---|---:|---:|---:|---:|']
    for r in rs: lines.append(f'| {r["case"]} | {"合格" if r["passed"] else "不合格"} | {r["seconds"]} | {r.get("diagnosis_seconds") if r.get("diagnosis_seconds") is not None else "—"} | {r.get("recovery_seconds") if r.get("recovery_seconds") is not None else "—"} | {r["hints"]} |')
    lines+=['','自己申告型ローカル試験。外部支援・状態ファイル改変・過去の通常練習は検出しない。原因分類の一致は自己申告であり、原因の説明・切り戻し・再発防止は別途評価する。']
    return '\n'.join(lines)+'\n'

def main():
    a=argparse.ArgumentParser(); sub=a.add_subparsers(dest='cmd',required=True); t=sub.add_parser('start'); t.add_argument('--base',type=Path,default=Path.home()/'linux-fault-assessments'); t.add_argument('--repeat',action='store_true')
    for k in ('next','submit','skip','report'):
        t=sub.add_parser(k); t.add_argument('exam',type=Path)
    for k in ('observe','diagnose','operation'):
        t=sub.add_parser(k); t.add_argument('exam',type=Path); t.add_argument('text')
    t=sub.add_parser('run'); t.add_argument('exam',type=Path); t.add_argument('argv',nargs=argparse.REMAINDER)
    args=a.parse_args()
    if os.geteuid()==0: a.error('rootでは実行しないでください')
    try:
        if args.cmd=='start': print(start(args.base,args.repeat)); return
        p=args.exam.resolve()
        if args.cmd=='next':
            s=next_case(p); print((s/'work'/'MISSION.txt').read_text()); print('作業場所:',s/'work'); print('セッション:',s)
        elif args.cmd=='run':
            argv=args.argv[1:] if args.argv[:1]==['--'] else args.argv
            print('exit:',run_command(p,argv))
        elif args.cmd in ('observe','diagnose','operation'):
            record_event(p,'diagnosis' if args.cmd=='diagnose' else args.cmd,args.text); print('記録しました（自己申告）')
        elif args.cmd in ('submit','skip'):
            r=submit(p,args.cmd=='skip'); print('合格' if r['passed'] else '不合格')
        else: print(report(p),end='')
    except (ValueError,OSError,RuntimeError) as e: a.error(str(e))
if __name__=='__main__': main()
