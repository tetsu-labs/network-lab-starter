"""Loopback HTTP dependency chain; no host service changes."""
import argparse, http.client, json, os, secrets, shutil, signal, socket, subprocess, sys, time
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
KINDS=('chain-upstream','chain-route','chain-double')
def request(port):
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=1)
    try:
        c.request('GET','/health'); r=c.getresponse(); return r.status,r.read(256).decode()
    finally: c.close()
def serve(role,port,token):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(2); super().setup()
        def log_message(self,*args): pass
        def do_GET(self):
            status,body=404,'not found'
            if self.path=='/health':
                if role=='backend': status,body=200,'backend:'+token
                else:
                    try:
                        target=json.loads(Path('route.json').read_text())['backend_port']
                        if type(target) is not int or not 1024<=target<=65535: raise ValueError()
                        # Only the exercise's designated upstream may be contacted.
                        if target!=json.loads(Path('contract.json').read_text())['backend_port']: raise ValueError()
                        code,answer=request(target)
                        if (code,answer)!=(200,'backend:'+token): raise ValueError()
                        status,body=200,'frontend:'+token
                    except (OSError,ValueError,KeyError,TypeError,http.client.HTTPException): status,body=503,'upstream unavailable'
            b=body.encode(); self.send_response(status); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    with HTTPServer(('127.0.0.1',port),Handler) as server:
        server.timeout=.25; end=time.monotonic()+1800
        while time.monotonic()<end: server.handle_request()
def setup(w,m,k):
    with socket.socket() as a, socket.socket() as b:
        a.bind(('127.0.0.1',0)); b.bind(('127.0.0.1',0)); bp=a.getsockname()[1]; fp=b.getsockname()[1]
    m.update(backend_port=bp,frontend_port=fp)
    shutil.copyfile(__file__,w/'chain_lab.py')
    (w/'contract.json').write_text(json.dumps({'backend_port':bp,'frontend_port':fp}))
    (w/'route.json').write_text(json.dumps({'backend_port':bp if k=='chain-upstream' else 0}))
    (w/'SERVICE.txt').write_text(f'frontend: http://127.0.0.1:{fp}/health\nbackend: http://127.0.0.1:{bp}/health\nExpected: frontend:{m["token"]}, backend:{m["token"]}\n起動: bash start-backend.sh / bash start-frontend.sh (別端末)\nroute.json は backend_port を指定する。\n')
    for role,port in [('backend',bp),('frontend',fp)]:
        (w/f'start-{role}.sh').write_text(f'#!/bin/sh\ncd -- "$(dirname -- "$0")" || exit 1\nexec python3 chain_lab.py {role} {port} {m["token"]}\n')
    procs=[]
    try:
        for role,port in ([('backend',bp)] if k=='chain-route' else [])+[('frontend',fp)]:
            with (w/f'{role}.log').open('w') as log:
                p=subprocess.Popen(['bash',f'start-{role}.sh'],cwd=w,stdout=log,stderr=subprocess.STDOUT,start_new_session=True); procs.append(p)
            for _ in range(60):
                if p.poll() is not None: raise RuntimeError('chain startup failed')
                try: request(port); break
                except (OSError,http.client.HTTPException): time.sleep(.05)
            else: raise RuntimeError('chain startup timeout')
    except BaseException:
        for p in procs:
            p.terminate(); p.wait(timeout=5)
        raise
    return procs

def check(w,m):
    result={}
    for role in ('backend','frontend'):
        try: result[role]=request(m[role+'_port'])==(200,role+':'+m['token'])
        except (OSError,ValueError,http.client.HTTPException): result[role]=False
    try: result['route']=json.loads((w/'route.json').read_text())=={'backend_port':m['backend_port']}
    except (OSError,ValueError): result['route']=False
    return result

def cleanup(w,m):
    if not hasattr(os,'pidfd_open') or not hasattr(signal,'pidfd_send_signal'): raise RuntimeError('pidfd unavailable; stop exercise terminals manually')
    count=0
    for p in Path('/proc').iterdir():
        if not p.name.isdigit(): continue
        fd=None
        try:
            fd=os.pidfd_open(int(p.name))
            if p.stat().st_uid!=os.getuid() or (p/'cwd').resolve()!=w: continue
            args=(p/'cmdline').read_bytes().decode().split('\0')[:-1]
            if len(args)!=5 or args[1]!='chain_lab.py' or args[2] not in ('backend','frontend') or args[3:]!=[str(m[args[2]+'_port']),m['token']]: continue
            signal.pidfd_send_signal(fd,signal.SIGTERM); count+=1
        except (OSError,UnicodeError,ValueError): pass
        finally:
            if fd is not None: os.close(fd)
    return count
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('role',choices=['frontend','backend']); a.add_argument('port',type=int); a.add_argument('token'); x=a.parse_args()
    if not 1024<=x.port<=65535: a.error('invalid port')
    serve(x.role,x.port,x.token)
