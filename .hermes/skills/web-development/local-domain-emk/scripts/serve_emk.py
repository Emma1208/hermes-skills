#!/usr/bin/env python3
"""Serveur web local : route par nom d'hote .emk vers un fichier HTML."""
import json, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUTES = json.loads((HERE / "routes.json").read_text())
PORT = int(os.environ.get("EMK_PORT", "8080"))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        target = ROUTES.get(host)
        if not target or not Path(target).exists():
            self.send_response(404)
            body = f"Pas de route .emk pour '{host}'. Routes: {', '.join(ROUTES)}".encode()
        else:
            body = Path(target).read_bytes()
            self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"emk local pret sur http://127.0.0.1:{PORT} ({', '.join(ROUTES)})", flush=True)
    srv.serve_forever()
