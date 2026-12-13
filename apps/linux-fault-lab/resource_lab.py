"""Bounded, local resource exercises. No global resource exhaustion."""
import os, sys, time, signal, subprocess, shutil, select
from pathlib import Path
KINDS=('cpu','memory')

def worker(kind):
    # Hard wall-clock deadline, including when the learner does nothing.
    signal.signal(signal.SIGALRM, lambda *_: sys.exit(0)); signal.alarm(600)
    if kind=='memory':
        data=bytearray(32*1024*1024)
        for i in range(0,len(data),4096): data[i]=1
    print('READY',flush=True)
    while True:
        if kind=='cpu':
            end=time.monotonic()+.025
            while time.monotonic()<end: pass
            time.sleep(.225)
        else: time.sleep(.25)

def setup(w,m,kind):
    if not hasattr(os,'pidfd_open') or not hasattr(signal,'pidfd_send_signal'): raise RuntimeError('pidfd required for safe cleanup')
    script=w/'resource_worker.py'; shutil.copyfile(__file__,script)
    with (w/'resource.log').open('w') as log:
        p=subprocess.Popen([sys.executable,str(script),kind,m['token']],stdout=subprocess.PIPE,stderr=log,start_new_session=True)
        try:
            if not select.select([p.stdout],[],[],5)[0] or p.stdout.readline().strip()!=b'READY': raise RuntimeError('worker startup failed')
        except BaseException:
            p.terminate(); p.wait(timeout=5); raise
        finally: p.stdout.close()
    m['resource_pid']=p.pid
    m['resource_executable']=sys.executable
    m['resource_start']=start_ticks(p.pid)
    (w/'RESOURCE.txt').write_text('演習専用プロセスの異常な資源消費を調査し、対象だけを停止せよ。\nCPUは約10%の1論理CPU、メモリは32MiBの追加割当。自動終了は10分。\nps -u $(id -u) -o pid,pcpu,rss,args / top / free -h / vmstat を利用。\nこの課題はホスト全体の枯渇を起こさない。\n')
    return p

def start_ticks(pid):
    return Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()[19]

def matches(w,m):
    p=Path('/proc')/str(m['resource_pid'])
    try:
        return p.stat().st_uid==os.getuid() and start_ticks(m['resource_pid'])==m['resource_start'] and (p/'cmdline').read_bytes().split(b'\0')[:-1]==[os.fsencode(m['resource_executable']),os.fsencode(w/'resource_worker.py'),m['kind'].encode(),m['token'].encode()]
    except (OSError,ValueError,IndexError): return False

def check(w,m):
    # Expiration is not a successful repair; distinguish it conservatively.
    return time.time()-m['started']<595 and not matches(w,m)

def cleanup(w,m):
    try: fd=os.pidfd_open(m['resource_pid'])
    except ProcessLookupError: return 0
    try:
        if not matches(w,m): return 0
        signal.pidfd_send_signal(fd,signal.SIGTERM); return 1
    except ProcessLookupError: return 0
    finally: os.close(fd)

if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1] not in KINDS: sys.exit(2)
    worker(sys.argv[1])
