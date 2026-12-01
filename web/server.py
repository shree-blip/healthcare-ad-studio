#!/usr/bin/env python3
"""Run the studio on your own computer: python3 web/server.py"""
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from studio.http_app import dispatch


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self._handle()

    def do_POST(self):
        self._handle()

    def _handle(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        try:
            status, headers, payload = dispatch(self.command, self.path, dict(self.headers), body)
        except ValueError as exc:
            status, headers, payload = 400, {"Content-Type": "application/json"}, str(exc).encode("utf-8")
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        sys.stderr.write("studio %s\n" % (fmt % args))


def main():
    port = int(os.environ.get("PORT") or "8787")
    if not os.environ.get("STUDIO_ACCESS_TOKEN"):
        sys.stderr.write("Set STUDIO_ACCESS_TOKEN before starting. There is no default password.\n")
        sys.exit(1)
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print(f"Studio is on http://127.0.0.1:{port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
