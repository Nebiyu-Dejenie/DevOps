#!/usr/bin/env python3
"""Tiny read-only Git server for the GitOps lab: python3 lab_git_server.py ADDRESS PORT REPOSITORY.git   No login: never use it outside a lab."""
import gzip, subprocess, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
addr, port, repo = sys.argv[1], int(sys.argv[2]), sys.argv[3]
class Git(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def answer(self, kind, data):
        self.send_response(200); self.send_header("Content-Type", f"application/x-git-upload-pack-{kind}"); self.send_header("Cache-Control", "no-cache"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def body(self):
        if self.headers.get("Transfer-Encoding", "").lower() == "chunked":
            out = b""
            while n := int(self.rfile.readline().split(b";")[0], 16): out += self.rfile.read(n); self.rfile.readline()
            self.rfile.readline()
        else: out = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        return gzip.decompress(out) if self.headers.get("Content-Encoding") == "gzip" else out
    def do_GET(self):
        if not self.path.endswith("/info/refs?service=git-upload-pack"): self.send_error(403); return
        out = subprocess.run(["git", "upload-pack", "--stateless-rpc", "--advertise-refs", repo], capture_output=True).stdout
        self.answer("advertisement", b"001e# service=git-upload-pack\n0000" + out)
    def do_POST(self):
        if not self.path.endswith("/git-upload-pack"): self.send_error(403); return
        self.answer("result", subprocess.run(["git", "upload-pack", "--stateless-rpc", repo], input=self.body(), capture_output=True).stdout)
    def log_message(self, *a): pass
ThreadingHTTPServer((addr, port), Git).serve_forever()
