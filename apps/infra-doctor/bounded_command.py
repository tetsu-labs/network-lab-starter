"""Bounded subprocess output for diagnostics, with no shell."""
import locale
import os
import shutil
import subprocess
import threading

def command(args, *, env=None, timeout=8, max_bytes=16000):
    if type(max_bytes) is not int or not 1 <= max_bytes <= 1048576:
        raise ValueError("invalid output limit")
    if not args or not shutil.which(args[0]):
        return {"status":"UNKNOWN","detail":"command unavailable"}
    try:
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, env=env, shell=False)
    except OSError:
        return {"status":"UNKNOWN","detail":"command could not start"}
    captured = bytearray()
    overflow = threading.Event()
    failed = threading.Event()

    def stop():
        try:
            proc.kill()
        except OSError:
            pass

    def drain():
        # Read at most one small chunk beyond the cap, then terminate the direct child.
        try:
            with proc.stdout as stream:
                while True:
                    chunk = os.read(stream.fileno(), min(4096, max_bytes+1-len(captured)))
                    if not chunk:
                        return
                    remaining = max_bytes-len(captured)
                    captured.extend(chunk[:remaining])
                    if len(chunk)>remaining:
                        overflow.set()
                        stop()
                        return
        except (OSError, ValueError):
            failed.set()
            stop()

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        stop()
        try:
            proc.wait(timeout=1)
        except subprocess.TimeoutExpired:
            pass
        reader.join(timeout=0.25)
        return {"status":"UNKNOWN","detail":"command timed out","truncated":overflow.is_set()}
    # Descendants may retain a pipe. Never block forever waiting for EOF.
    reader.join(timeout=0.5)
    if reader.is_alive() or failed.is_set():
        return {"status":"UNKNOWN","detail":"command output incomplete","truncated":True}
    if overflow.is_set():
        return {"status":"UNKNOWN","returncode":proc.returncode,
                "detail":"command output limit exceeded","truncated":True}
    detail = captured.decode(locale.getpreferredencoding(False),errors="replace")
    return {"status":"OK" if proc.returncode==0 else "UNKNOWN",
            "returncode":proc.returncode,"detail":detail,"truncated":False}
