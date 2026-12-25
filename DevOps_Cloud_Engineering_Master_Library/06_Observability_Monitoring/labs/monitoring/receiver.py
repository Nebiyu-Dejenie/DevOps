#!/usr/bin/env python3
"""Shows the notifications of Alertmanager. In production: PagerDuty, Opsgenie, SMS gateway, chat."""
import datetime as dt, json
from http.server import BaseHTTPRequestHandler, HTTPServer
class R(BaseHTTPRequestHandler):
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); self.send_response(200); self.send_header("Content-Length", "0"); self.end_headers()
        if self.path != "/dead-man":
            for a in d["alerts"]: print(f"  {dt.datetime.now():%H:%M:%S}  {self.path[1:]:8} {a['status'].upper():9} {a['labels']['alertname']}: {a['annotations'].get('summary', '')}", flush=True)
    def log_message(self, *a): pass
HTTPServer(("127.0.0.1", 9380), R).serve_forever()
