"""OSPF Packet Tracer evidence workspace. No network execution or automatic grading."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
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
                checks=[dict(id=s['id'], status='NOT_RUN', note='') for s in SPECS])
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
    return data

def neighbors(text):
    # Only lines with an OSPF neighbor ID in column 1 and FULL in the state count.
    return sorted(set(m.group(1) for line in text.splitlines()
                      if (m:=re.match(r'^\s*(\d+\.\d+\.\d+\.\d+)\s+\d+\s+FULL(?:/\S+)?\s+',line))))

def review(root):
    data=load(root)
    rows={r['id']:r for r in data['checks']}
    issues=[]; manifest=[]; results=[]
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
            manifest.append(dict(path=spec['file'],bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
            if len(text.strip())<20 or text.strip().lower() in ('todo','not run'):
                issues.append(f'{spec["id"]}: CLI出力が不足')
            if 'neighbors-' in spec['id']:
                expected=sorted(v for k,v in RID.items() if k!=spec['device'])
                if spec['stage'] in ('fault','failover'):
                    expected=['1.1.1.1'] if spec['stage']=='fault' else ['3.3.3.3']
                if neighbors(text)!=expected:
                    issues.append(f'{spec["id"]}: FULL隣接の抜粋が期待集合と一致しません（手動再確認）')
        results.append({**spec,**row})
    pkt=inside(root,data.get('pkt_file'))
    if pkt.suffix.lower()!='.pkt' or not pkt.is_file() or not pkt.stat().st_size:
        issues.append('保存した非空の.pktファイルが必要です')
    else:
        raw=pkt.read_bytes();manifest.append(dict(path=str(pkt.relative_to(root.resolve())),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
    return dict(schema=1, generated=now(), classification='SELF_REPORTED_COMPLETE' if not issues else 'INCOMPLETE',
                independent_verification=False, packet_tracer_executed_by_tool=False,
                seconds=seconds, hints=h, total=len(SPECS), passed=sum(r['status']=='PASS' for r in rows.values()),
                issues=issues, files=manifest, checks=results, session=data)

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
    (output/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='action',required=True)
    sub.add_parser('init').add_argument('folder',type=Path)
    r=sub.add_parser('report');r.add_argument('folder',type=Path);r.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    try:
        if args.action=='init':
            init(args.folder);print(f'未実施の作業フォルダーを作成: {args.folder}');return 0
        result=report(args.folder,args.out)
        print(f'{result["classification"]}: 本人申告PASS {result["passed"]}/{result["total"]} / 不足 {len(result["issues"])}件')
        return 0 if not result['issues'] else 2
    except (OSError,ValueError,TypeError) as e:
        ap.exit(1,f'エラー: {e}\n')
if __name__=='__main__':
    raise SystemExit(main())
