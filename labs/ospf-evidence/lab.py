"""OSPF Packet Tracer evidence workspace. No network execution or automatic grading."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import os
from observations import neighbors, validate_output
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BASE = REPO / 'dist/original/network-lab'
RID = {'R1': '1.1.1.1', 'R2': '2.2.2.2', 'R3': '3.3.3.3'}
SPECS = []
def check(stage, name, device, command, expected):
    SPECS.append(dict(id=f'{stage}.{name}', stage=stage, device=device, command=command,
                      expected=expected, file=f'evidence/{stage}/{name}.txt'))
for stage in ('baseline', 'recovery', 'rollback', 'final'):
    for router in RID:
        check(stage, f'neighbors-{router}', router, 'show ip ospf neighbor',
              'FULL neighbors: ' + ', '.join(v for k,v in RID.items() if k != router))
    check(stage, 'ping-HQ-A', 'PC-HQ', 'ping 192.168.20.10', 'ARP解決・収束後に再試行し4/4受信。初回ロスは別記録。')
for router in ('R2', 'R3'):
    check('fault', f'timers-{router}', router, 'show ip ospf interface GigabitEthernet0/2',
          'R2 Hello 20 / R3 Hello 10。不一致を両端で観測。Deadは実測値を記録。')
    check('fault', f'neighbors-{router}', router, 'show ip ospf neighbor', '1.1.1.1のみFULL。R2—R3隣接なし。')
check('fault', 'ping-HQ-A', 'PC-HQ', 'ping 192.168.20.10', 'R1—R2は健全なので収束後に疎通を維持。')
for stage in ('baseline', 'final'):
    check(stage, 'acl-B-HQ', 'PC-B + R3', 'ping 192.168.10.10; show access-lists BRANCHB-IN',
          'PC-B→HQは拒否。拒否カウンタ増加を確認。既存仕様の拒否は正常。')
check('failover', 'neighbors-R1', 'R1', 'show ip ospf neighbor', 'R1 Gi0/1停止中、3.3.3.3のみFULL。')
check('failover', 'route-R1', 'R1', 'show ip route', '192.168.20.0/24のOSPF経路が10.0.0.10経由。')
check('failover', 'trace-HQ-A', 'PC-HQ', 'tracert 192.168.20.10', 'HQからR1→R3→R2を経由。各hopを構成表と照合。')
check('failover', 'ping-HQ-A', 'PC-HQ', 'ping 192.168.20.10', 'OSPF収束後に疎通回復。通信断の開始・終了を記録。')

DIFFS = {
 '01-fault-R2.txt': 'configure terminal\ninterface GigabitEthernet0/2\nip ospf hello-interval 20\nend\n',
 '02-recover-R2.txt': 'configure terminal\ninterface GigabitEthernet0/2\nip ospf hello-interval 10\nend\n',
 '03-rollback-R2.txt': 'configure terminal\ninterface GigabitEthernet0/2\nno ip ospf hello-interval\nend\n',
 '04-failover-R1.txt': 'configure terminal\ninterface GigabitEthernet0/1\nshutdown\nend\n',
 '05-final-R1.txt': 'configure terminal\ninterface GigabitEthernet0/1\nno shutdown\nend\n',
}

def now():
    return datetime.now(timezone.utc).isoformat()

def inside(root, relative):
    if not isinstance(relative, str) or not relative:
        raise ValueError('空の証跡パス')
    root = root.resolve()
    p = (root / relative).resolve()
    if p == root or root not in p.parents:
        raise ValueError('証跡パスは作業フォルダー内に指定してください')
    return p

def init(root):
    if root.exists() and any(root.iterdir()):
        raise ValueError('空の出力フォルダーを指定してください。既存記録は上書きしません。')
    # Check all inputs before creating a workspace.
    baseline = {n: (BASE/'configs'/n).read_text(encoding='utf-8')
                for n in ('R1-HQ.txt', 'R2-BranchA.txt', 'R3-BranchB.txt')}
    root.mkdir(parents=True, exist_ok=True)
    for name, content in {**{f'baseline-{n}':v for n,v in baseline.items()}, **DIFFS}.items():
        p = root/'configs'/name
        p.parent.mkdir(exist_ok=True)
        p.write_text(content, encoding='utf-8')
    for spec in SPECS:
        inside(root, spec['file']).parent.mkdir(parents=True, exist_ok=True)
    worksheet=['# OSPF実測チェックリスト（全項目未実施）', '\nstatusとnoteはsession.jsonで記録します。以下は期待値であり実測結果ではありません。', '\n|ID|機器|コマンド|期待結果|保存先|\n|---|---|---|---|---|']
    worksheet += [f'|{s["id"]}|{s["device"]}|{s["command"]}|{s["expected"]}|{s["file"]}|' for s in SPECS]
    (root/'CHECKLIST.md').write_text('\n'.join(worksheet)+'\n', encoding='utf-8')
    data = dict(schema=1, lab='ospf-evidence-v1', created=now(), environment='Packet Tracer',
                software_version='', operator='', started_at='', finished_at='',
                hints_used=0, cause='', recovery_steps='', rollback_condition='',
                outage_observation='', limitations='', pkt_file='topology.pkt',
                checks=[dict(id=s['id'], status='NOT_RUN', note='') for s in SPECS],
                diagnosis_log=[], follow_ups=[])
    (root/'session.json').write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (root/'INCIDENT.md').write_text('# 実測障害記録（未実施）\n\nsession.jsonと各CLI出力を記録し、reportコマンドで報告書を生成してください。\n', encoding='utf-8')
    return data

def load(root):
    data = json.loads((root/'session.json').read_text(encoding='utf-8'))
    if not isinstance(data, dict) or data.get('schema') != 1 or data.get('lab') != 'ospf-evidence-v1':
        raise ValueError('対応していないセッション形式')
    rows=data.get('checks')
    ids=[s['id'] for s in SPECS]
    if not isinstance(rows, list) or len(rows)!=len(ids) or any(not isinstance(r,dict) for r in rows):
        raise ValueError('試験項目が欠落または不正です')
    if len({r.get('id') for r in rows})!=len(ids) or set(r.get('id') for r in rows)!=set(ids):
        raise ValueError('試験IDの欠落・重複・未知の項目があります')
    if any(r.get('status') not in ('NOT_RUN','PASS','FAIL') or not isinstance(r.get('note',''),str) for r in rows):
        raise ValueError('試験判定はNOT_RUN / PASS / FAILです')
    logs=data.get('diagnosis_log', [])
    actions=data.get('follow_ups', [])
    if not isinstance(logs,list) or not isinstance(actions,list):
        raise ValueError('仮説ログと再発防止策は配列で指定してください')
    for step in logs:
        if not isinstance(step,dict) or step.get('check_id') not in ids or any(not isinstance(step.get(k),str) or not step[k].strip() for k in ('at','hypothesis','observation','conclusion')):
            raise ValueError('仮説ログの形式が不正です')
    seen=set()
    from datetime import date
    for action in actions:
        if not isinstance(action,dict) or any(not isinstance(action.get(k),str) or not action[k].strip() for k in ('id','owner','due','priority','acceptance','status')):
            raise ValueError('再発防止策の形式が不正です')
        if action['id'] in seen or action['priority'] not in ('P0','P1','P2') or action['status'] not in ('OPEN','DONE_SELF_REPORTED'):
            raise ValueError('再発防止策のID・優先度・状態が不正です')
        date.fromisoformat(action['due']);seen.add(action['id'])
        if action['status']=='DONE_SELF_REPORTED' and action.get('evidence') not in ids:
            raise ValueError('完了した再発防止策に再試験の参照がありません')
    return data


def review(root):
    data=load(root)
    rows={r['id']:r for r in data['checks']}
    issues=[]; manifest=[]; results=[]; assertions=[]
    for field in ('operator','software_version','cause','recovery_steps','rollback_condition','outage_observation'):
        if not isinstance(data.get(field),str) or not data[field].strip():
            issues.append(f'未記録: {field}')
    try:
        times=[datetime.fromisoformat(data[k].replace('Z','+00:00')) for k in ('started_at','finished_at')]
        if any(t.tzinfo is None for t in times) or times[1]<times[0]:
            raise ValueError()
        seconds=int((times[1]-times[0]).total_seconds())
    except (ValueError,KeyError,AttributeError,TypeError):
        issues.append('開始・終了日時をタイムゾーン付きISO形式で順番どおり記録してください')
        seconds=None
    h=data.get('hints_used')
    if type(h) is not int or h<0:
        issues.append('hints_usedは0以上の整数です')
    for spec in SPECS:
        row=rows[spec['id']];p=inside(root,spec['file']);text=''
        if row['status']!='PASS':
            issues.append(f'{spec["id"]}: {row["status"]}')
        if not row.get('note','').strip():
            issues.append(f'{spec["id"]}: 実測判定根拠が未記録')
        if not p.is_file() or not p.stat().st_size:
            issues.append(f'証跡未保存: {spec["file"]}')
        else:
            raw=p.read_bytes();text=raw.decode('utf-8-sig',errors='replace')
            if row.get('sha256') and row['sha256'] != hashlib.sha256(raw).hexdigest():
                issues.append(f"{spec['id']}: record後に証跡が変更されています")
            manifest.append(dict(path=spec['file'],bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
            if len(text.strip())<20 or text.strip().lower() in ('todo','not run'):
                issues.append(f'{spec["id"]}: CLI出力が不足')
            assertion = dict(id=spec['id'], **validate_output(spec, text))
            assertions.append(assertion)
            if assertion['status'] != 'PASS':
                issues.append(f"{spec['id']}: {assertion['status']} / {assertion['reason']}")
        results.append({**spec,**row})
    pkt=inside(root,data.get('pkt_file'))
    if pkt.suffix.lower()!='.pkt' or not pkt.is_file() or not pkt.stat().st_size:
        issues.append('保存した非空の.pktファイルが必要です')
    else:
        raw=pkt.read_bytes();manifest.append(dict(path=str(pkt.relative_to(root.resolve())),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
    return dict(schema=1, generated=now(), classification='SELF_REPORTED_COMPLETE' if not issues else 'INCOMPLETE',
                independent_verification=False, packet_tracer_executed_by_tool=False,
                seconds=seconds, hints=h, total=len(SPECS), passed=sum(r['status']=='PASS' for r in rows.values()),
                issues=issues, files=manifest, checks=results, assertions=assertions, session=data)

def report(root, output):
    result=review(root)
    # The output is a sibling directory; never overwrite session evidence.
    if output.resolve()==root.resolve() or root.resolve() in output.resolve().parents:
        raise ValueError('報告書の出力先はセッションの外にしてください')
    output.mkdir(parents=True,exist_ok=True)
    (output/'manifest.json').write_text(json.dumps({k:v for k,v in result.items() if k!='session'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    d=result['session']
    lines=['# OSPF実測記録レビュー',f'\n状態: {result["classification"]}',
           '\nこれは本人申告とファイルの充足確認です。Packet Tracer実行・出力の真正性・.pktの内容・実務経験を保証しません。',
           f'\n本人申告PASS: {result["passed"]}/{result["total"]}（正答率ではありません）',
           f'\n所要時間: {result["seconds"]}秒 / ヒント: {result["hints"]}回',
           '\n## 原因\n'+d.get('cause',''), '\n## 復旧手順\n'+d.get('recovery_steps',''),
           '\n## 切り戻し判断\n'+d.get('rollback_condition',''),
           '\n## 収束・停止時間の観測\n'+d.get('outage_observation',''),
           '\n## 版数・制約\n'+d.get('software_version','')+'\n'+d.get('limitations',''),
           '\n## 要確認\n'+('\n'.join('- '+s for s in result['issues']) or '充足チェック上の不足なし。第三者検証は未実施。'),
           '\n## 証跡一覧\n|項目|本人判定|ファイル|\n|---|---|---|']
    lines += [f'|{r["id"]}|{r["status"]}|{r["file"]}|' for r in result['checks']]
    lines += ['\n## 自動比較（保存テキストに対する検査）', '|項目|結果|根拠|', '|---|---|---|']
    lines += [f"|{r['id']}|{r['status']}|{r['reason']}|" for r in result['assertions']]
    lines += ['\n## 仮説・観測・判断の時系列']
    for step in d.get('diagnosis_log', []):
        lines.append(f"- {step['at']} / {step['check_id']} / 仮説: {step['hypothesis']} / 観測: {step['observation']} / 判断: {step['conclusion']}")
    lines += ['\n## 再発防止策（本人が記入）', '|ID|優先度|担当|期限|状態|検証可能な完了条件|', '|---|---|---|---|---|---|']
    for action in d.get('follow_ups', []):
        lines.append(f"|{action['id']}|{action['priority']}|{action['owner']}|{action['due']}|{action['status']}|{action['acceptance']}|")
    if not d.get('follow_ups'):
        lines.append('未記録。原因を防ぐ設定チェックや再試験を、担当・期限・完了条件とともに記入してください。')
    (output/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return result


def write_session(root, data):
    # Serialize before writing, then atomically replace only the session file.
    raw = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
    tmp = root / 'session.json.tmp'
    tmp.write_text(raw, encoding='utf-8')
    os.replace(tmp, root / 'session.json')


def record(root, check_id, source, status, note, replace=False):
    data = load(root)
    spec = next((s for s in SPECS if s['id'] == check_id), None)
    if spec is None or status not in ('NOT_RUN', 'PASS', 'FAIL') or not note.strip():
        raise ValueError('既知の試験ID・判定・観測根拠を指定してください')
    raw = source.read_bytes()
    text = raw.decode('utf-8-sig', errors='strict')
    assertion = validate_output(spec, text)
    if status == 'PASS' and assertion['status'] != 'PASS':
        raise ValueError(f"PASSを記録できません: {assertion['status']} / {assertion['reason']}")
    dest = inside(root, spec['file'])
    if dest.exists() and not replace:
        raise ValueError('既存の証跡があります。再測定を置換する場合だけ--replaceを指定してください')
    if source.resolve() == dest.resolve():
        raise ValueError('入力には別のCLI出力ファイルを指定してください')
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    row = next(r for r in data['checks'] if r['id'] == check_id)
    row.update(status=status, note=note.strip(), recorded_at=now(), sha256=hashlib.sha256(raw).hexdigest())
    write_session(root, data)
    return assertion


def hypothesis(root, check_id, statement, observation, conclusion):
    data = load(root)
    if check_id not in {s['id'] for s in SPECS} or not all(isinstance(v, str) and v.strip() for v in (statement, observation, conclusion)):
        raise ValueError('試験ID・仮説・観測・判断を記録してください')
    data.setdefault('diagnosis_log', []).append(dict(at=now(), check_id=check_id,
        hypothesis=statement.strip(), observation=observation.strip(), conclusion=conclusion.strip()))
    write_session(root, data)


def follow_up(root, action_id, owner, due, priority, acceptance):
    data = load(root)
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,39}', action_id) or not owner.strip() or not acceptance.strip():
        raise ValueError('再発防止策のID・担当・検証可能な完了条件が必要です')
    from datetime import date
    date.fromisoformat(due)
    if priority not in ('P0', 'P1', 'P2'):
        raise ValueError('優先度はP0/P1/P2です')
    if any(a['id'] == action_id for a in data.get('follow_ups', [])):
        raise ValueError('同じIDの再発防止策があります')
    data.setdefault('follow_ups', []).append(dict(id=action_id, owner=owner.strip(), due=due,
        priority=priority, acceptance=acceptance.strip(), status='OPEN'))
    write_session(root, data)


def close_action(root, action_id, check_id):
    data = load(root)
    action = next((a for a in data.get('follow_ups', []) if a['id'] == action_id), None)
    spec = next((s for s in SPECS if s['id'] == check_id), None)
    row = next((r for r in data['checks'] if r['id'] == check_id), None)
    if action is None or spec is None or row['status'] != 'PASS':
        raise ValueError('再発防止策と、再試験のPASS記録を指定してください')
    path = inside(root, spec['file'])
    if not path.is_file() or validate_output(spec, path.read_text(encoding='utf-8-sig'))['status'] != 'PASS':
        raise ValueError('再試験の出力を確認できません')
    if row.get('sha256') != hashlib.sha256(path.read_bytes()).hexdigest():
        raise ValueError('record後に証跡が変更されています。再確認してください')
    action.update(status='DONE_SELF_REPORTED', evidence=check_id, closed_at=now())
    write_session(root, data)

def main():
    # Saved evidence and redirected Japanese CLI output use UTF-8 on every OS.
    import sys
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(encoding='utf-8')
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='action',required=True)
    sub.add_parser('init').add_argument('folder',type=Path)
    r=sub.add_parser('report');r.add_argument('folder',type=Path);r.add_argument('--out',type=Path,required=True)
    c=sub.add_parser('record');c.add_argument('folder',type=Path);c.add_argument('check_id');c.add_argument('--input',type=Path,required=True);c.add_argument('--status',choices=['PASS','FAIL','NOT_RUN'],required=True);c.add_argument('--note',required=True);c.add_argument('--replace',action='store_true')
    h=sub.add_parser('hypothesis');h.add_argument('folder',type=Path);h.add_argument('check_id');h.add_argument('--statement',required=True);h.add_argument('--observation',required=True);h.add_argument('--conclusion',required=True)
    a=sub.add_parser('action');a.add_argument('folder',type=Path);a.add_argument('action_id');a.add_argument('--owner',required=True);a.add_argument('--due',required=True);a.add_argument('--priority',choices=['P0','P1','P2'],default='P1');a.add_argument('--acceptance',required=True)
    a=sub.add_parser('close-action');a.add_argument('folder',type=Path);a.add_argument('action_id');a.add_argument('--check',required=True)
    args=ap.parse_args()
    try:
        if args.action=='init':
            init(args.folder);print(f'未実施の作業フォルダーを作成: {args.folder}');return 0
        if args.action=='record':
            a=record(args.folder,args.check_id,args.input,args.status,args.note,args.replace)
            print(f"記録済み / 保存出力の比較: {a['status']} / {a['reason']}");return 0
        if args.action=='hypothesis':
            hypothesis(args.folder,args.check_id,args.statement,args.observation,args.conclusion);print('仮説・観測・判断を追記しました');return 0
        if args.action=='action':
            follow_up(args.folder,args.action_id,args.owner,args.due,args.priority,args.acceptance);print('再発防止策をOPENで登録しました');return 0
        if args.action=='close-action':
            close_action(args.folder,args.action_id,args.check);print('再試験の記録に基づき本人完了として記録しました');return 0
        result=report(args.folder,args.out)
        print(f'{result["classification"]}: 本人申告PASS {result["passed"]}/{result["total"]} / 不足 {len(result["issues"])}件')
        return 0 if not result['issues'] else 2
    except (OSError,ValueError,TypeError) as e:
        ap.exit(1,f'エラー: {e}\n')
if __name__=='__main__':
    raise SystemExit(main())

