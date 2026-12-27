#!/usr/bin/env python3
"""Sequential local assessment; self-attested, not a tamper-proof examination."""
import argparse, hashlib, json, os, random, secrets, time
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
    save(p/'exam.json',{'queue':queue,'results':[],'active':None,'repeat':repeat,'seen_before':sorted(seen)})
    return p

def read(p): return json.loads((p/'exam.json').read_text())

def next_case(p):
    m=read(p)
    if m['active']: return p/m['active']
    i=len(m['results'])
    if i==10: raise ValueError('試験終了済み')
    s=lab.setup(p/'sessions',m['queue'][i]); m['active']=str(s.relative_to(p)); save(p/'exam.json',m)
    return s

def log_event(p, action, value):
    m=read(p)
    if not m['active']: raise ValueError('先に next を実行してください')
    s=p/m['active']; _,_,meta=lab.load(s)
    if not value.strip() or len(value)>2000: raise ValueError('記録は1〜2000文字')
    events=m.setdefault('events',[])
    if action=='diagnosis':
        if value not in POOL: raise ValueError('原因コードが不正です')
        if any(e['action']=='diagnosis' for e in events): raise ValueError('原因確定は一度だけ')
        if lab.check(s)['passed']: raise ValueError('復旧前に原因を確定してください')
    events.append({'action':action,'value':value,'seconds':max(0,round(time.time()-meta['started']))})
    save(p/'exam.json',m)

def transcript_metadata(session):
    # Only the exercise's own fixed transcript, never arbitrary paths.
    f=session/'terminal.log'
    if f.is_symlink() or not f.is_file(): raise ValueError('terminal.log がありません')
    with f.open('rb') as stream: raw=stream.read(5_000_001)
    if not raw or len(raw)>5_000_000: raise ValueError('ログは1〜5000000 bytes')
    return {'name':'terminal.log','sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'source':'user-supplied-terminal-transcript'}

def attach_log(p):
    m=read(p)
    if not m['active']: raise ValueError('先に next を実行してください')
    m['transcript']=transcript_metadata(p/m['active'])
    save(p/'exam.json',m)

def submit(p,skip=False):
    m=read(p)
    if not m['active']: raise ValueError('先に next を実行してください')
    s=p/m['active']; r=lab.check(s); k=m['queue'][len(m['results'])]
    # Resource workers expire at 10 min. Other fixtures may have shorter lifetime than exam limit.
    limit=595 if k in ('cpu','memory') else 1800
    passed=not skip and r['passed'] and r['hints']==0 and r['seconds']<=limit
    if m.get('transcript') and transcript_metadata(s)!=m['transcript']:
        raise ValueError('ログが変更されました。attach-log を再実行してから提出してください')
    events=m.pop('events',[]); transcript=m.pop('transcript',None); diagnosis=next((e for e in events if e['action']=='diagnosis'),None)
    correct=bool(diagnosis and diagnosis['value']==k)
    result={'case':k,'domain':POOL[k],'passed':bool(passed),'restored':bool(r['passed'] and not skip),'seconds':r['seconds'],'hints':r['hints'],'skipped':skip,'limit':limit,'first_in_exam_history':k not in m['seen_before'],'diagnosis_correct':correct if diagnosis else None,'diagnosis_seconds':diagnosis['seconds'] if correct and not skip else None,'recovery_seconds':r['seconds'] if r['passed'] and not skip else None,'timed_pass':bool(passed and correct),'events':events,'transcript':transcript,'session':m['active'],'verification':'local-fixture-check'}
    lab.cleanup(s)
    m['results'].append(result); m['active']=None; save(p/'exam.json',m); return result

def report(p):
    m=read(p); rs=m['results']; n=sum(r['passed'] for r in rs)
    lines=['# Linux Skill Assessment','',f'完了: {len(rs)}/10',f'自力・制限内復旧: {n}/10',f'判定: {"未完了" if len(rs)<10 else "合格" if n>=8 else "不合格"}',f'試験履歴上の未出題: {sum(r["first_in_exam_history"] for r in rs)}/{len(rs)}','', '| 分野 | 合格/受験 |','|---|---:|']
    for g in GROUPS:
        a=[r for r in rs if r['domain']==g]; lines.append(f'| {g} | {sum(r["passed"] for r in a)}/{len(a)} |')
    lines+=['','| 問題 | 復旧判定 | 提出秒 | ヒント | 原因特定秒 | 復旧確認秒 | 定量合格 |','|---|---|---:|---:|---:|---:|---|']
    for r in rs:
        ds=r.get('diagnosis_seconds'); rs_sec=r.get('recovery_seconds')
        lines.append(f'| {r["case"]} | {"合格" if r["passed"] else "不合格"} | {r["seconds"]} | {r["hints"]} | {ds if ds is not None else "—"} | {rs_sec if rs_sec is not None else "—"} | {"合格" if r.get("timed_pass") else "—"} |')
    lines+=['','自己申告型ローカル試験。外部支援・状態ファイル改変・過去の通常練習は検出しない。原因コードの照合は原因説明の妥当性を保証しない。操作メモは自己申告。復旧秒は提出時の実ファイル等の採点時刻。']
    return '\n'.join(lines)+'\n'

def main():
    a=argparse.ArgumentParser(); sub=a.add_subparsers(dest='cmd',required=True); t=sub.add_parser('start'); t.add_argument('--base',type=Path,default=Path.home()/'linux-fault-assessments'); t.add_argument('--repeat',action='store_true')
    for k in ('diagnose','note'):
        t=sub.add_parser(k); t.add_argument('exam',type=Path); t.add_argument('value')
    for k in ('next','submit','skip','report','attach-log'):
        t=sub.add_parser(k); t.add_argument('exam',type=Path)
    args=a.parse_args()
    if os.geteuid()==0: a.error('rootでは実行しないでください')
    try:
        if args.cmd=='start': print(start(args.base,args.repeat)); return
        p=args.exam.resolve()
        if args.cmd=='next':
            s=next_case(p); print((s/'work'/'MISSION.txt').read_text()); print('作業場所:',s/'work'); print('セッション:',s)
        elif args.cmd=='attach-log':
            attach_log(p); print('ログのSHA-256を記録しました')
        elif args.cmd in ('diagnose','note'):
            log_event(p,'diagnosis' if args.cmd=='diagnose' else 'note',args.value); print('記録しました（採点は提出時）')
        elif args.cmd in ('submit','skip'):
            r=submit(p,args.cmd=='skip'); print('合格' if r['passed'] else '不合格')
        else: print(report(p),end='')
    except (ValueError,OSError,RuntimeError) as e: a.error(str(e))
if __name__=='__main__': main()

