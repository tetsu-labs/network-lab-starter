#!/usr/bin/env python3
"""Bounded, loopback-only HTTP fixture. No filesystem serving."""
import argparse, json, os, signal, time
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = self.server.body if self.path == '/health' else b'not found'
        self.send_response(200 if self.path == '/health' else 404)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def log_message(self, *args): pass
    def setup(self):
        self.request.settimeout(1); super().setup()

if __name__ == '__main__':
    p=argparse.ArgumentParser(); p.add_argument('--role',choices=['app','blocker'],required=True); p.add_argument('--port',type=int,required=True); p.add_argument('--token',required=True); p.add_argument('--ready',type=Path); a=p.parse_args()
    if a.port!=0 and not 1024<=a.port<=65535: p.error('invalid port')
    with HTTPServer(('127.0.0.1',a.port),Handler) as server:
        server.body=(a.role+':'+a.token).encode(); server.timeout=.3
        if a.ready: a.ready.write_text(json.dumps({'pid':os.getpid(),'port':server.server_port}))
        print('Listening on 127.0.0.1:'+str(server.server_port),flush=True)
        end=time.monotonic()+3600
        while time.monotonic()<end: server.handle_request()
