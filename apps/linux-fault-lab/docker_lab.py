"""Opt-in Docker exercises; local Unix socket only, no host mounts or published ports."""
import json, os, re, subprocess
from pathlib import Path
IMAGE='busybox:1.37.0'
KINDS=('docker-stop','docker-config','docker-response')
DOCKER=['docker','--host','unix:///var/run/docker.sock']

def run(*args, cwd=None, check=True):
    env={k:v for k,v in os.environ.items() if not k.startswith(('DOCKER_','COMPOSE_'))}
    return subprocess.run([*DOCKER,*args],cwd=cwd,env=env,text=True,capture_output=True,timeout=45,check=check)

def available():
    try:
        run('info','--format','{{.ServerVersion}}'); run('compose','version'); run('image','inspect',IMAGE)
        return True
    except (OSError,subprocess.SubprocessError): return False

def project(m):
    t=m['token']
    if not re.fullmatch('[0-9a-f]{10}',t): raise ValueError('invalid lab token')
    return 'faultlab-'+t

def compose(w,m,*args,check=True):
    return run('compose','-p',project(m),'-f',str(w/'compose.yaml'),*args,cwd=w,check=check)

def config(m,kind):
    token=m['token']; project(m)
    response='broken' if kind=='docker-response' else 'app:'+token
    # JSON is valid YAML; no interpolation, no external network or published ports.
    return {'services':{'web':{'image':IMAGE,'command':['sh','-c',f'printf %s {response} > /tmp/health; exec httpd -f -p 8080 -h /tmp'], 'network_mode':'none','read_only':True,'tmpfs':['/tmp:size=1m,mode=1777'],'user':'65534:65534','cap_drop':['ALL'],'security_opt':['no-new-privileges:true'],'mem_limit':'64m','cpus':0.25,'pids_limit':32,'restart':'no','labels':{'io.faultlab.session':token}}}}

def setup(w,m,kind):
    if not available(): raise RuntimeError('Docker/Compose またはローカルの '+IMAGE+' がありません。READMEを確認してください。')
    p=project(m)
    (w/'compose.yaml').write_text(json.dumps(config(m,kind),indent=2)+'\n')
    (w/'SERVICE.txt').write_text(f'web サービス /health の期待応答: app:{m["token"]}\n内部ポート: 8080。外部ポート公開なし。\n操作: bash lab-compose.sh ps -a / logs / config / up -d --pull never\n')
    (w/'lab-compose.sh').write_text('#!/bin/bash\ncd -- "$(dirname -- "$0")" || exit 1\nexec env -u DOCKER_HOST -u DOCKER_CONTEXT -u COMPOSE_FILE -u COMPOSE_PROJECT_NAME docker --host unix:///var/run/docker.sock compose -p '+p+' -f compose.yaml "$@"\n')
    try:
        if kind=='docker-config':
            (w/'compose.yaml').write_text((w/'compose.yaml').read_text()[:-3]+'\n')
            if compose(w,m,'config','--quiet',check=False).returncode==0: raise RuntimeError('expected invalid configuration')
        else:
            compose(w,m,'up','-d','--pull','never','--no-build')
            if kind=='docker-stop': compose(w,m,'stop','web')
    except BaseException:
        cleanup(m)
        raise

def ids(m):
    p=project(m)
    out=run('ps','-aq','--filter','label=com.docker.compose.project='+p,'--filter','label=io.faultlab.session='+m['token']).stdout.split()
    if any(not re.fullmatch('[0-9a-f]{12,64}',x) for x in out): raise ValueError('unexpected container ID')
    return out

def check(w,m):
    if compose(w,m,'config','--quiet',check=False).returncode: return False
    matches=ids(m)
    if len(matches)!=1: return False
    ident=matches[0]
    info=json.loads(run('inspect',ident).stdout)[0]
    if not info['State']['Running'] or info['Config']['Labels'].get('com.docker.compose.service')!='web': return False
    # Health verified inside container; does not expose host ports.
    out=run('exec',ident,'wget','-qO-','http://127.0.0.1:8080/health',check=False)
    return out.returncode==0 and out.stdout=='app:'+m['token']

def cleanup(m):
    matches=ids(m)
    for ident in matches: run('rm','-f',ident)
    return len(matches)
