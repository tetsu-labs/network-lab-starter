#!/usr/bin/env python3
"""Local practice fixtures; not a security sandbox. Python 3.9+."""
import argparse, json, os, random, secrets, stat, subprocess, time, socket, http.client, sys, shutil, signal, shlex
from pathlib import Path
import docker_lab
import dns_lab
import storage_lab
import resource_lab
import multi_lab
import chain_lab

_children = {}

CASES = {
 **{k:("frontend の正常性確認が失敗。SERVICE.txt を参照して依存サービスも復旧せよ。", "frontend と backend の HTTP 応答、待受ポート、route.json を比較。") for k in chain_lab.KINDS},
 'cpu': ('演習用プロセスのCPU消費が異常。RESOURCE.txtを確認。', 'ps、topで演習専用プロセスを特定。'),
 'memory': ('演習用プロセスのメモリ消費が異常。RESOURCE.txtを確認。', 'psのRSSを確認し、演習専用プロセスだけ停止。'),
 'space': ('データ保存領域の容量予算を超過。STORAGE.txt を確認。', 'du で大きい不要ファイルを特定。'),
 'inode': ('データ保存領域のファイル数予算を超過。STORAGE.txt を確認。', 'find で不要な小ファイルを調査。'),
 'docker-space': ('コンテナの保存領域に空きがない。STORAGE.txt を確認。', 'df -h と du を比較。'),
 'docker-inode': ('コンテナで新規ファイルを作れない。STORAGE.txt を確認。', 'df -i と df -h を比較。'),
 'dns-record': ('演習用ホスト名が誤ったIPv4アドレスを返す。DNS.txtの仕様に復旧せよ。', 'DNS.txtのクエリを実行し、records.jsonと期待値を比較。'),
 'dns-missing': ('演習用ホスト名が名前解決できない。DNS.txtの仕様に復旧せよ。', '対照ホストの名前解決と対象のNXDOMAINを比較し、レコードを調べる。'),
 'docker-stop': ('Composeのwebサービスが停止している。SERVICE.txtを確認し復旧せよ。', 'lab-compose.sh ps -a と logs を確認。'),
 'docker-config': ('Compose設定の検証に失敗する。SERVICE.txtを確認し復旧せよ。', 'bash lab-compose.sh config で構文エラーを調べる。'),
 'docker-response': ('webサービスの応答が仕様と異なる。SERVICE.txtを確認し復旧せよ。', 'Composeのcommandと期待応答を比較し、変更後に再作成する。'),
 'service': ('練習用HTTPサービスに接続できない。SERVICE.txt の仕様を確認し復旧せよ。', 'ps、ss -lntp、サービスログを確認。起動スクリプトを利用できる。'),
 'port': ('練習用HTTPサービスが起動できない。SERVICE.txt とログを確認し復旧せよ。', 'ss -lntp と ps で競合プロセスを特定。演習専用プロセスだけを停止する。'),
 'permission': ('アプリの起動スクリプトを直接実行できない。', 'ls -l と実行権限を確認。'),
 'config': ('サービスの設定検証が失敗する。設定仕様は README.txt。', '設定を JSON として解析し、仕様と照合。'),
 'link': ('current.txt 経由で公開データを読めない。', 'ls -l、readlink でリンク先を確認。'),
 'restore': ('data.txt の内容が失われた。バックアップから復元せよ。', 'backup.txt と data.txt を比較。'),
 'log': ('ログの ERROR 行だけを errors.txt に抽出せよ。順序を維持する。', 'grep を利用。'),
 'directory': ('アプリの保存先 uploads に一般ユーザーが書き込めない。', 'ディレクトリの所有者権限を確認。'),
 'newline': ('起動スクリプトの直接実行が失敗する。', 'file、od などで改行コードを確認。'),
 'checksum': ('配布ファイル payload.txt の整合性検証に失敗する。正規コピーから復元せよ。', 'sha256sum と reference.txt を確認。'),
 'git': ('Git の作業ツリーに誤った設定変更がある。HEAD の内容に戻せ。履歴は維持。', 'git status、git diff、git restore。'),
 'compound': ('公開データへのアクセスと起動スクリプトの両方に問題がある。', 'リンク先と実行権限を別々に確認。'),
}

def git(p,*args):
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null',GIT_TERMINAL_PROMPT='0')
    return subprocess.run(['git','-c','core.hooksPath=/dev/null','-c','init.templateDir=','-C',str(p),*args],env=env,capture_output=True,text=True,timeout=10,check=True).stdout

def setup(base,kind,count=3, *, rng=None):
    if kind=='multi': return multi_lab.setup(base,setup,cleanup,count,rng)
    if kind in docker_lab.KINDS+storage_lab.DOCKER and not docker_lab.available(): raise RuntimeError('Docker/Compose とローカル練習イメージが必要です。READMEを参照。')
    base=base.resolve(); base.mkdir(mode=0o700,parents=True,exist_ok=True)
    session=base/('lab-'+secrets.token_hex(6)); session.mkdir(mode=0o700)
    w=session/'work'; w.mkdir(mode=0o700)
    token=secrets.token_hex(5); payload='DATA '+token+'\n'; script='#!/bin/sh\nprintf "READY\\n"\n'
    def put(name,data): (w/name).write_text(data)
    if kind in ('permission','newline','compound'):
        put('start.sh',script if kind!='newline' else script.replace('\n','\r\n')); (w/'start.sh').chmod(0o600 if kind!='newline' else 0o700)
    if kind in ('link','compound'):
        put('release-'+token+'.txt',payload); (w/'current.txt').symlink_to('missing.txt')
    if kind=='config':
        put('README.txt','JSON object: enabled=true, port=8080 (integer).\n'); put('config.json','{"enabled": false, "port": "8080",}\n')
    if kind=='restore': put('backup.txt',payload); put('data.txt','CORRUPT\n')
    if kind=='log': put('app.log',f'INFO boot\nERROR {token}\nWARN retry\nERROR failed\nINFO end\n')
    if kind=='directory': (w/'uploads').mkdir(mode=0o500)
    if kind=='checksum':
        import hashlib
        put('reference.txt',payload); put('payload.txt','CORRUPT\n'); put('SHA256SUMS',hashlib.sha256(payload.encode()).hexdigest()+'  payload.txt\n')
    head=None
    if kind=='git':
        git(w,'init','-q'); put('config.txt',payload); git(w,'add','config.txt'); git(w,'-c','user.name=Lab','-c','user.email=lab@example.invalid','commit','-qm','baseline'); head=git(w,'rev-parse','HEAD').strip(); put('config.txt','BROKEN\n')
    extra={}
    if kind in ('service','port'):
        shutil.copyfile(Path(__file__).with_name('lab_service.py'),w/'lab_service.py')
        if kind=='port':
            ready=session/'ready.json'
            with (w/'blocker.log').open('w') as log:
                proc=subprocess.Popen([sys.executable,str(w/'lab_service.py'),'--role','blocker','--port','0','--token',token,'--ready',str(ready)],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            try:
                for _ in range(100):
                    if ready.exists():
                        try: port=json.loads(ready.read_text())['port']; break
                        except (ValueError,KeyError): pass
                    if proc.poll() is not None: raise RuntimeError('blocker failed')
                    time.sleep(.03)
                else: raise RuntimeError('blocker timeout')
            except BaseException:
                proc.terminate(); proc.wait(timeout=5); raise
        else:
            with socket.socket() as sock:
                sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
        put('SERVICE.txt',f'HTTP 127.0.0.1:{port}/health\n期待応答: app:{token}\n起動: bash start.sh （別ターミナルで実行）\n')
        put('start.sh',f'#!/bin/sh\ncd -- {shlex.quote(str(w))} || exit 1\nexec python3 lab_service.py --role app --port {port} --token {token}\n')
        if kind=='port':
            with (w/'service.log').open('w') as log:
                subprocess.run(['bash','start.sh'],cwd=w,stdout=log,stderr=subprocess.STDOUT,timeout=5)
        else: put('service.log','Service is not running.\n')
        if kind=='port': _children[str(session)]=proc
        extra={'port':port}
    meta={'kind':kind,'token':token,'started':time.time(),'head':head,'hints':0,**extra}
    if kind in docker_lab.KINDS: docker_lab.setup(w,meta,kind)
    if kind in storage_lab.KINDS: storage_lab.setup(w,meta,kind)
    if kind in dns_lab.KINDS: _children[str(session)]=dns_lab.setup(w,meta,kind)
    if kind in chain_lab.KINDS: _children[str(session)]=chain_lab.setup(w,meta,kind)
    if kind in resource_lab.KINDS: _children[str(session)]=resource_lab.setup(w,meta,kind)
    (session/'state.json').write_text(json.dumps(meta)); put('MISSION.txt',CASES[kind][0]+'\n'); return session

def load(session):
    s=Path(session).resolve(); w=s/'work'; m=json.loads((s/'state.json').read_text()); return s,w,m

def check(session):
    s,w,m=load(session); k=m['kind'];
    if k=='multi': return multi_lab.check(s,m,check)
    t=m['token']; payload='DATA '+t+'\n'; script='#!/bin/sh\nprintf "READY\\n"\n'
    def same(n,data):
        p=w/n; return not p.is_symlink() and p.is_file() and p.read_bytes()==data.encode()
    def executable(): return same('start.sh',script) and bool((w/'start.sh').stat().st_mode & stat.S_IXUSR)
    def link():
        p=w/'current.txt'; target=w/('release-'+t+'.txt'); return p.is_symlink() and p.resolve()==target and same(target.name,payload)
    try:
        if k in chain_lab.KINDS: ok=all(chain_lab.check(w,m).values())
        elif k in resource_lab.KINDS: ok=resource_lab.check(w,m)
        elif k in storage_lab.KINDS: ok=storage_lab.check(w,m)
        elif k in docker_lab.KINDS: ok=docker_lab.check(w,m)
        elif k in dns_lab.KINDS: ok=dns_lab.check(m)
        elif k in ('service','port'):
            conn=http.client.HTTPConnection('127.0.0.1',m['port'],timeout=2)
            try:
                conn.request('GET','/health'); response=conn.getresponse(); ok=response.status==200 and response.read(256)==('app:'+t).encode()
            finally: conn.close()
        elif k in ('permission','newline'): ok=executable()
        elif k=='compound': ok=executable() and link()
        elif k=='link': ok=link()
        elif k=='config':
            p=w/'config.json'; d=json.loads(p.read_text()) if p.is_file() and not p.is_symlink() else {}; ok=d=={'enabled':True,'port':8080} and type(d['enabled']) is bool and type(d['port']) is int
        elif k=='restore': ok=same('data.txt',payload) and same('backup.txt',payload)
        elif k=='log': ok=same('errors.txt',f'ERROR {t}\nERROR failed\n')
        elif k=='directory':
            p=w/'uploads'; ok=p.is_dir() and not p.is_symlink() and p.stat().st_uid==os.getuid() and (p.stat().st_mode & 0o300)==0o300
        elif k=='checksum': ok=same('payload.txt',payload) and same('reference.txt',payload)
        elif k=='git': ok=same('config.txt',payload) and git(w,'rev-parse','HEAD').strip()==m['head'] and not git(w,'status','--porcelain','--untracked-files=no').strip()
        else: ok=False
    except (OSError,ValueError,KeyError,subprocess.SubprocessError,http.client.HTTPException,TypeError,IndexError): ok=False
    elapsed=max(0,round(time.time()-m['started'])); return {'passed':bool(ok),'seconds':elapsed,'hints':m['hints'],'within_30min':elapsed<=1800,'unassisted':m['hints']==0}

def cleanup(session):
    """Signal only same-UID processes with the exact session fixture argv.
    pidfd prevents signaling a reused PID. No fallback to unsafe PID kill.
    """
    s,w,m=load(session)
    if m['kind']=='multi': return multi_lab.cleanup(s,m,cleanup)
    if m['kind'] in docker_lab.KINDS+storage_lab.DOCKER: return docker_lab.cleanup(m)
    if m['kind'] in chain_lab.KINDS:
        count=chain_lab.cleanup(w,m)
        for child in _children.pop(str(s),[]): child.wait(timeout=5)
        return count
    if m['kind'] in resource_lab.KINDS:
        count=resource_lab.cleanup(w,m)
        child=_children.pop(str(s),None)
        if child is not None: child.wait(timeout=5)
        return count
    if m['kind'] in dns_lab.KINDS:
        count=dns_lab.cleanup(w)
        child=_children.pop(str(s),None)
        if child is not None: child.wait(timeout=5)
        return count
    if m['kind'] not in ('service','port'): return 0
    if not hasattr(os,'pidfd_open') or not hasattr(signal,'pidfd_send_signal'):
        raise RuntimeError('pidfd unavailable; stop the fixture manually using its terminal or verified PID')
    count=0
    for p in Path('/proc').iterdir():
        if not p.name.isdigit(): continue
        fd=None
        try:
            fd=os.pidfd_open(int(p.name))
            if p.stat().st_uid!=os.getuid(): continue
            args=(p/'cmdline').read_bytes().decode().split('\0')[:-1]
            if len(args)<8 or args[2:4] != ['--role', 'app'] and args[2:4] != ['--role','blocker']: continue
            if args[4:8] != ['--port',str(m['port']),'--token',m['token']] and args[4:8] != ['--port','0','--token',m['token']]: continue
            script=Path(args[1]); script=script if script.is_absolute() else (p/'cwd').resolve()/script
            if script.resolve()!=w/'lab_service.py': continue
            signal.pidfd_send_signal(fd,signal.SIGTERM); count+=1
        except (OSError,UnicodeError,ValueError): pass
        finally:
            if fd is not None: os.close(fd)
    child=_children.pop(str(s),None)
    if child is not None:
        try: child.wait(timeout=3)
        except subprocess.TimeoutExpired: _children[str(s)]=child
    return count

def main():
    a=argparse.ArgumentParser(); sub=a.add_subparsers(dest='cmd',required=True); p=sub.add_parser('start'); p.add_argument('--base',type=Path,default=Path.home()/'linux-fault-lab'); p.add_argument('--case',choices=list(CASES)+['multi']); p.add_argument('--count',type=int,choices=[2,3],default=3,help='複合課題の構成要素数'); p.add_argument('--include-docker',action='store_true',help='Docker課題もランダム出題に含める');
    for cmd in ('check','hint','report','cleanup'):
        p=sub.add_parser(cmd); p.add_argument('session',type=Path)
    args=a.parse_args()
    if os.geteuid()==0: a.error('rootでは実行しないでください。')
    if args.cmd=='start':
        try: s=setup(args.base,args.case or random.SystemRandom().choice([k for k in CASES if k not in docker_lab.KINDS+storage_lab.DOCKER or args.include_docker and docker_lab.available()]+['multi']),args.count)
        except (RuntimeError,OSError,subprocess.SubprocessError) as exc: a.error(str(exc))
        print((s/'work'/'MISSION.txt').read_text()); print('作業場所:',s/'work'); print('採点用セッション:',s); return
    s,w,m=load(args.session)
    if args.cmd=='cleanup': print('停止要求:',cleanup(s)); return
    if args.cmd=='hint':
        m['hints']+=1; (s/'state.json').write_text(json.dumps(m)); print('各構成要素の仕様・ログ・正常性を個別に比較。復旧後に全体を再確認。' if m['kind']=='multi' else CASES[m['kind']][1]); return
    r=check(s)
    if args.cmd=='check': print(json.dumps(r,ensure_ascii=False))
    if args.cmd=='report':
        if m['kind']=='multi': print(f"<!-- 構成要素の復旧: {r['components_passed']}/{r['components_total']} -->")
        print('\n# 障害対応記録\n\n症状: '+(multi_lab.MISSION if m['kind']=='multi' else CASES[m['kind']][0])+'\n\n自動確認: '+('合格' if r['passed'] else '未達成')+f"\n\n経過秒: {r['seconds']} / ヒント: {r['hints']}\n\n## 原因\n未記入\n\n## 調査・復旧コマンド\n未記入\n\n## 正常性確認・切り戻し・再発防止\n未記入\n")
    elif not r['passed']: raise SystemExit(1)
if __name__=='__main__': main()
