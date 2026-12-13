"""Loopback-only authoritative DNS exercise, no recursion or host DNS changes."""
import argparse, ipaddress, json, os, secrets, signal, socket, struct, subprocess, sys, time, shutil
from pathlib import Path
KINDS=('dns-record','dns-missing')

def name_wire(name):
    return b''.join(bytes([len(x)])+x.encode('ascii') for x in name.rstrip('.').lower().split('.'))+b'\0'

def read_name(packet):
    pos=12; labels=[]
    while pos<len(packet):
        n=packet[pos]; pos+=1
        if n==0: return '.'.join(labels),pos
        if n>63 or pos+n>len(packet): raise ValueError('invalid question')
        labels.append(packet[pos:pos+n].decode('ascii').lower()); pos+=n
    raise ValueError('truncated name')

def answer(packet, config):
    ident,flags,qd,_,_,_=struct.unpack('!6H',packet[:12])
    if qd!=1 or flags&0xf800: raise ValueError('unsupported query')
    name,end=read_name(packet); typ,cls=struct.unpack('!HH',packet[end:end+4]); question=packet[12:end+4]
    if cls!=1: raise ValueError('unsupported class')
    value=config.get(name); rcode=0 if value is not None else 3
    rr=b''
    if value is not None and typ==1:
        rr=b'\xc0\x0c'+struct.pack('!HHIH',1,1,0,4)+ipaddress.IPv4Address(value).packed
    return struct.pack('!6H',ident,0x8400|(flags&0x0100)|rcode,1,int(bool(rr)),0,0)+question+rr

def query(port,name):
    ident=secrets.randbelow(65536); question=name_wire(name)+struct.pack('!HH',1,1)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.settimeout(1); s.connect(('127.0.0.1',port)); s.send(struct.pack('!6H',ident,0x0100,1,0,0,0)+question); data=s.recv(4096)
    rid,flags,qd,an,_,_=struct.unpack('!6H',data[:12]); offset=12+len(question)
    if rid!=ident or not flags&0x8000 or qd!=1 or data[12:offset]!=question: raise ValueError('invalid response')
    if flags&15==3 and an==0: return 'NXDOMAIN'
    if flags&15==0 and an==1 and len(data)==offset+16 and data[offset:offset+12]==b'\xc0\x0c'+struct.pack('!HHIH',1,1,0,4): return str(ipaddress.IPv4Address(data[-4:]))
    raise ValueError('unexpected DNS response')

def serve(config,ready):
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        s.bind(('127.0.0.1',0)); s.settimeout(.3)
        ready.write_text(json.dumps({'port':s.getsockname()[1]})); end=time.monotonic()+3600
        while time.monotonic()<end:
            try:
                data,addr=s.recvfrom(4096)
                if config.stat().st_size>16384: continue
                records=json.loads(config.read_text()); s.sendto(answer(data,records),addr)
            except (OSError,ValueError,TypeError,AttributeError,struct.error): continue

def setup(w,meta,kind):
    token=meta['token']; name='app-'+token+'.test'; control='control-'+token+'.test'; records={control:'192.0.2.10'}
    if kind=='dns-record': records[name]='192.0.2.99'
    (w/'records.json').write_text(json.dumps(records,indent=2)+'\n'); shutil.copyfile(__file__,w/'dns_lab.py')
    ready=w.parent/'dns-ready.json'; proc=subprocess.Popen([sys.executable,str(w/'dns_lab.py'),'serve',str(w/'records.json'),str(ready)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
    try:
        for _ in range(100):
            if ready.exists():
                try: port=json.loads(ready.read_text())['port']; break
                except (ValueError,KeyError): pass
            if proc.poll() is not None: raise RuntimeError('DNS server failed')
            time.sleep(.03)
        else: raise RuntimeError('DNS startup timeout')
        meta.update(dns_port=port,dns_name=name,dns_control=control)
        (w/'DNS.txt').write_text(f'期待Aレコード: {name} = 192.0.2.42\n対照: {control} = 192.0.2.10\nDNS: 127.0.0.1:{port} (UDP)\n調査: dig @127.0.0.1 -p {port} {name} A +noedns\n代替: python3 dns_lab.py query {port} {name}\nrecords.json を修正すると即時反映。OSのDNS設定は変更不要。\n')
        return proc
    except BaseException:
        proc.terminate(); proc.wait(timeout=5); raise

def check(m):
    try: return query(m['dns_port'],m['dns_name'])=='192.0.2.42' and query(m['dns_port'],m['dns_control'])=='192.0.2.10' and query(m['dns_port'],'absent-'+m['token']+'.test')=='NXDOMAIN'
    except (OSError,ValueError,struct.error,KeyError): return False

def cleanup(w):
    if not hasattr(os,'pidfd_open') or not hasattr(signal,'pidfd_send_signal'): raise RuntimeError('pidfd unavailable; stop only the verified DNS fixture manually')
    count=0
    for p in Path('/proc').iterdir():
        if not p.name.isdigit(): continue
        fd=None
        try:
            fd=os.pidfd_open(int(p.name))
            if p.stat().st_uid!=os.getuid(): continue
            args=(p/'cmdline').read_bytes().split(b'\0')[:-1]
            expected=[os.fsencode(w/'dns_lab.py'),b'serve',os.fsencode(w/'records.json'),os.fsencode(w.parent/'dns-ready.json')]
            if args[1:]==expected:
                signal.pidfd_send_signal(fd,signal.SIGTERM); count+=1
        except OSError: pass
        finally:
            if fd is not None: os.close(fd)
    return count

if __name__=='__main__':
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True); a=sub.add_parser('serve'); a.add_argument('config',type=Path); a.add_argument('ready',type=Path); a=sub.add_parser('query'); a.add_argument('port',type=int); a.add_argument('name'); args=p.parse_args()
    if args.cmd=='serve': serve(args.config,args.ready)
    else:
        try: print(query(args.port,args.name))
        except (OSError,ValueError,struct.error) as e: p.error(str(e))
