"""Bounded storage exercises. Local mode models quotas; Docker mode uses real tmpfs."""
import json, os, stat, subprocess
from pathlib import Path
import docker_lab as d
LOCAL=('space','inode')
DOCKER=('docker-space','docker-inode')
KINDS=LOCAL+DOCKER
LIMIT=1024*1024
COUNT=64

def local_usage(w):
    files=list((w/'data').iterdir())
    if any(not stat.S_ISREG(p.lstat().st_mode) for p in files): raise ValueError('unexpected data entry')
    return sum(p.stat().st_size for p in files),len(files)

def cfg(m,kind):
    service=d.config(m,'docker-stop')['services']['web']
    service.update(command=['sleep','3600'],tmpfs=['/tmp:size=4m,nr_inodes=128,mode=1777'])
    return {'services':{'web':service}}

def setup(w,m,kind):
    token=m['token']; payload='KEEP:'+token+'\n'
    if kind in LOCAL:
        data=w/'data'; data.mkdir(); (data/'important.txt').write_text(payload)
        if kind=='space':
            for i in range(3): (data/f'cache-{i}.bin').write_bytes(b'x'*(384*1024))
        else:
            for i in range(COUNT): (data/f'cache-{i:03}.tmp').touch()
        (w/'STORAGE.txt').write_text('ローカル教材の仮想予算（OSの実容量制限ではない）\n容量1MiB、ファイル数64。data/important.txt を保持し、不要なcacheを整理。復旧条件: 256KiB以上と8ファイル以上の余裕。du -ab data、find data -type f 等で調査。\n')
        return
    (w/'compose.yaml').write_text(json.dumps(cfg(m,kind),indent=2))
    (w/'lab-compose.sh').write_text('#!/bin/bash\ncd -- "$(dirname -- "$0")" || exit 1\nexec env -u DOCKER_HOST -u DOCKER_CONTEXT -u COMPOSE_FILE -u COMPOSE_PROJECT_NAME docker --host unix:///var/run/docker.sock compose -p '+d.project(m)+' -f compose.yaml "$@"\n')
    (w/'STORAGE.txt').write_text('演習専用tmpfs /tmp の障害。important.txt を保持し、不要なcacheを整理。\nbash lab-compose.sh exec web sh\nコンテナ内で df -h /tmp; df -i /tmp; du -ah /tmp; ls -la /tmp を使用。\n再作成ではなく稼働中のコンテナで復旧すること。\n')
    try:
        d.compose(w,m,'up','-d','--pull','never','--no-build')
        ident,=d.ids(m); m['storage_id']=ident
        d.run('exec',ident,'sh','-ec','printf "KEEP:%s\\n" "$1" > /tmp/important.txt','sh',token)
        # Writes are bounded even if the mount options were ignored.
        fill='dd if=/dev/zero of=/tmp/cache.bin bs=65536 count=80 2>/dev/null' if kind=='docker-space' else 'i=0; while [ "$i" -lt 160 ]; do touch /tmp/cache-$i || exit 1; i=$((i+1)); done'
        result=d.run('exec',ident,'sh','-c',fill,check=False)
        if result.returncode==0 or check(w,m): raise RuntimeError('expected bounded tmpfs exhaustion not observed')
        # Distinguish ENOSPC from a generic command failure using df counters.
        flag='-Pk' if kind=='docker-space' else '-Pi'
        df=d.run('exec',ident,'df',flag,'/tmp').stdout.splitlines()[-1].split()
        if int(df[3])!=0: raise RuntimeError('expected zero available blocks/inodes')
    except BaseException:
        d.cleanup(m); raise

def check(w,m):
    kind=m['kind']; payload='KEEP:'+m['token']+'\n'
    if kind in LOCAL:
        p=w/'data'/'important.txt'
        if p.is_symlink() or not p.is_file() or p.read_text()!=payload: return False
        size,count=local_usage(w)
        return size<=LIMIT-256*1024 and count<=COUNT-8
    matches=d.ids(m)
    if matches!=[m['storage_id']]: return False
    ident=matches[0]
    # Same container, actual free capacity and file slots, protected content.
    for flag,minimum in [('-Pk',256),('-Pi',8)]:
        r=d.run('exec',ident,'df',flag,'/tmp',check=False)
        if r.returncode or int(r.stdout.splitlines()[-1].split()[3])<minimum: return False
    r=d.run('exec',ident,'cat','/tmp/important.txt',check=False)
    return r.returncode==0 and r.stdout==payload
