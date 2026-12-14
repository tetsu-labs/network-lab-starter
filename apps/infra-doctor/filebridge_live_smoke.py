"""Opt-in cross-project runtime contract test using a trusted FileBridge binary.

Never runs during ordinary unittest discovery. Creates only temporary test
configuration and a disposable server process. Use an isolated test host:
FileBridge binds all IPv4 interfaces, not just loopback.
"""
import argparse
import http.client
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time

from filebridge_adapter import MAX_BYTES, parse_snapshot

PAYLOAD_SIZE = 4 * 1024 * 1024

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def startup(proc, timeout=20):
    # Drain all subsequent console output without storing pairing codes or URLs.
    lines = queue.Queue(maxsize=32)
    def reader():
        for line in proc.stdout:
            try:
                lines.put_nowait(line[:2048])
            except queue.Full:
                pass
    threading.Thread(target=reader, daemon=True).start()
    port = code = None
    deadline = time.monotonic()+timeout
    while time.monotonic()<deadline:
        try:
            line = lines.get(timeout=min(0.25,max(0.01,deadline-time.monotonic())))
        except queue.Empty:
            if proc.poll() is not None:
                break
            continue
        match = re.fullmatch(r"Windows: http://127\.0\.0\.1:(\d+)\s*",line)
        if match:
            port = int(match[1])
        match = re.fullmatch(r"Pairing code: ([0-9]{8})\s*",line)
        if match:
            code = match[1]
        if port is not None and code is not None:
            return port,code
    raise RuntimeError("FileBridge startup contract unavailable")

def request(port, method, path, *, body=None, cookie=None, expected=200, limit=MAX_BYTES):
    headers = {"X-IFB-Request":"1"} if method=="POST" else {}
    if cookie:
        headers["Cookie"] = cookie
    if isinstance(body,dict):
        headers["Content-Type"]="application/json"
        body=json.dumps(body).encode("utf-8")
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=10)
    try:
        conn.request(method,path,body=body,headers=headers)
        response=conn.getresponse()
        require(response.status==expected,"unexpected HTTP status: "+str(response.status))
        data=response.read(limit+1)
        require(len(data)<=limit,"HTTP response exceeds limit")
        return data,response.getheader("Set-Cookie","")
    finally:
        conn.close()

def run(binary):
    with tempfile.TemporaryDirectory(prefix="infradoctor-ifb-") as td:
        env=dict(os.environ, XDG_CONFIG_HOME=td, APPDATA=td, LOCALAPPDATA=td)
        proc=subprocess.Popen([str(Path(binary).resolve(strict=True)),"-port","0","-dir",
                               str(Path(td)/"received"),"-no-browser"],
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL,text=True,errors="replace",env=env)
        try:
            port,code=startup(proc)
            request(port,"GET","/api/diagnostics",expected=401)
            _,session=request(port,"POST","/api/login",body={"code":code})
            cookie=session.split(";",1)[0]
            require(cookie.startswith("ifb_session="),"session cookie unavailable")
            raw,_=request(port,"GET","/api/diagnostics",cookie=cookie)
            result=parse_snapshot(json.loads(raw))
            require(result["source"]=="imported-filebridge","unexpected adapter source")
            require(result["local_tcp"]=="OK","FileBridge local TCP not confirmed")
            require(result["scheme"]=="http","unexpected test scheme")
            require("PLAINTEXT_HTTP_CONFIGURED" in result["findings"],"HTTP warning missing")
            # The fixed-size diagnostic endpoint does not upload real files.
            payload,_=request(port,"GET","/api/diagnostics?op=download",cookie=cookie,limit=PAYLOAD_SIZE)
            require(len(payload)==PAYLOAD_SIZE,"download fixture length mismatch")
            raw,_=request(port,"POST","/api/diagnostics?op=upload",body=bytes(PAYLOAD_SIZE),cookie=cookie)
            require(json.loads(raw).get("bytes")==PAYLOAD_SIZE,"upload fixture length mismatch")
            request(port,"POST","/api/diagnostics?op=upload",body=b"x",cookie=cookie,expected=400)
            print("PASS: FileBridge authentication, diagnostic snapshot and 4 MiB transfer contract")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
            proc.stdout.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("binary",type=Path)
    p.add_argument("--isolated-test-host",action="store_true")
    a=p.parse_args()
    if not a.isolated_test_host:
        p.error("explicit isolated test host confirmation required")
    run(a.binary)

if __name__=="__main__":
    main()
