"""Independent, bounded fault fixtures grouped into one incident.
No Docker or resource workers in multi mode (avoid aggregate load/cleanup risks).
"""
import json, random, secrets, time
from pathlib import Path

GROUPS = (
 ('service','port','dns-record','dns-missing'),
 ('permission','config','link','directory','newline'),
 ('restore','checksum','space','inode','git'),
)
SYMPTOMS = {
 'service':'HTTPのヘルスチェックに失敗する。SERVICE.txtを参照。',
 'port':'HTTPのヘルスチェックに失敗する。SERVICE.txtを参照。',
 'dns-record':'名前解決の結果が仕様と一致しない。DNS.txtを参照。',
 'dns-missing':'名前解決の結果が仕様と一致しない。DNS.txtを参照。',
 'permission':'起動スクリプトが正常に動作しない。',
 'newline':'起動スクリプトが正常に動作しない。',
 'config':'設定が仕様と一致しない。README.txtを参照。',
 'link':'current.txt から公開データを取得できない。',
 'directory':'uploads に書き込めない。',
 'restore':'data.txt の内容が仕様と一致しない。',
 'checksum':'payload.txt の整合性検証に失敗する。',
 'space':'保存領域の運用基準に違反している。STORAGE.txtを参照。',
 'inode':'保存領域の運用基準に違反している。STORAGE.txtを参照。',
 'git':'作業ツリーに意図しない変更がある。HEADを保持して復旧。',
}
MISSION='複数の構成要素で異常が発生。全要素を復旧し、正常性を確認せよ。'

def choose(count=3, rng=None):
    if count not in (2,3): raise ValueError('count must be 2 or 3')
    rng=rng or random.SystemRandom()
    kinds=[rng.choice(g) for g in rng.sample(GROUPS,count)]
    rng.shuffle(kinds)
    return kinds

def setup(base, setup_one, cleanup_one, count=3, rng=None):
    base=base.resolve(); base.mkdir(mode=0o700,parents=True,exist_ok=True)
    s=base/('lab-'+secrets.token_hex(6)); s.mkdir(mode=0o700)
    w=s/'work'; w.mkdir(mode=0o700)
    children=[]
    try:
        for i,k in enumerate(choose(count, rng),1):
            # Keep state outside learner work directory; no moving live fixtures.
            child=setup_one(s/'components',k); children.append(child)
            name=f'component-{i}'
            (w/name).symlink_to(child/'work',target_is_directory=True)
            (child/'work'/'MISSION.txt').write_text(SYMPTOMS[k]+'\n')
        m={'kind':'multi','started':time.time(),'hints':0,'children':[str(p.relative_to(s)) for p in children]}
        (s/'state.json').write_text(json.dumps(m))
        (w/'MISSION.txt').write_text(MISSION+'\n'+'\n'.join(f'component-{i}: '+SYMPTOMS[k] for i,k in enumerate([json.loads((p/'state.json').read_text())['kind'] for p in children],1))+'\n')
        return s
    except BaseException:
        for p in children:
            try: cleanup_one(p)
            except Exception as e: print(f'cleanup failed: {p}: {e}',file=__import__('sys').stderr)
        raise

def paths(s,m):
    out=[]
    for rel in m['children']:
        p=(s/rel).resolve()
        if p.parent != (s/'components').resolve() or not p.name.startswith('lab-'): raise ValueError('invalid component path')
        out.append(p)
    if len(out) not in (2,3) or len(set(out))!=len(out): raise ValueError('invalid components')
    return out

def check(s,m,check_one):
    results=[check_one(p) for p in paths(s,m)]
    elapsed=max(0,round(time.time()-m['started']))
    hints=m['hints']+sum(r['hints'] for r in results)
    return {'passed':all(r['passed'] for r in results),'seconds':elapsed,'hints':hints,'within_30min':elapsed<=1800,'unassisted':hints==0,'components_total':len(results),'components_passed':sum(r['passed'] for r in results)}

def cleanup(s,m,cleanup_one):
    total=0; failures=[]
    for p in paths(s,m):
        try: total+=cleanup_one(p)
        except Exception as e: failures.append(f'{p}: {e}')
    if failures: raise RuntimeError('; '.join(failures))
    return total
