#!/usr/bin/env python3
"""Backend local : API REST sur 127.0.0.1:8787 servant un coffre chiffre.
La phrase maîtresse est lue dans ~/.local-backend/passphrase (600), jamais en argument."""
import os, json, hashlib, hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path
import vault

HOME = Path.home() / ".local-backend"
PASS_FILE = HOME / "passphrase"
ADMIN_FILE = HOME / "admin.key"
PID_FILE = HOME / "server.pid"
PORT = int(os.environ.get("LOCAL_BACKEND_PORT", "8787"))


def _passphrase() -> str:
    return PASS_FILE.read_text().strip()


def _admin_key() -> str:
    return ADMIN_FILE.read_text().strip()


def preview(value: str) -> str:
    # Apercu sans ambiguite : jamais de '...' (l'utilisateur pourrait le recopier).
    if len(value) <= 12:
        return "*" * len(value)
    return value[:4] + "*" * (len(value) - 8) + value[-4:]


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self) -> bool:
        supplied = self.headers.get("X-Admin-Key", "")
        return hmac.compare_digest(supplied, _admin_key())

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/health":
            try:
                n = len(vault.read(_passphrase()))
                return self._send(200, {"ok": True, "secrets": n})
            except Exception as e:
                return self._send(500, {"ok": False, "error": str(e)})
        if not self._authorized():
            return self._send(401, {"error": "unauthorized"})
        try:
            data = vault.read(_passphrase())
        except Exception as e:
            return self._send(500, {"error": str(e)})
        if u.path == "/list":
            return self._send(200, {"keys": sorted(data.keys())})
        if u.path.startswith("/get/"):
            name = u.path[len("/get/"):]
            if name not in data:
                return self._send(404, {"error": "not found"})
            reveal = parse_qs(u.query).get("reveal", ["0"])[0] == "1"
            val = data[name] if reveal else preview(str(data[name]))
            return self._send(200, {"name": name, "value": val, "revealed": reveal})
        if u.path == "/env":
            return self._send(200, {"template": {"GH_TOKEN": "<from vault: name>", "APP_KEY": "<public>"}})
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        if not self._authorized():
            return self._send(401, {"error": "unauthorized"})
        if urlparse(self.path).path != "/set":
            return self._send(404, {"error": "not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode())
            name, value = payload["name"], str(payload["value"])
            if not name or not isinstance(name, str):
                raise ValueError("name invalide")
            data = vault.read(_passphrase())
            data[name] = value
            vault.write(_passphrase(), data)
            return self._send(200, {"ok": True, "name": name})
        except Exception as e:
            return self._send(400, {"error": str(e)})

    def do_DELETE(self):
        if not self._authorized():
            return self._send(401, {"error": "unauthorized"})
        u = urlparse(self.path)
        if not u.path.startswith("/del/"):
            return self._send(404, {"error": "not found"})
        name = u.path[len("/del/"):]
        try:
            data = vault.read(_passphrase())
            if name not in data:
                return self._send(404, {"error": "not found"})
            del data[name]
            vault.write(_passphrase(), data)
            return self._send(200, {"ok": True, "deleted": name})
        except Exception as e:
            return self._send(400, {"error": str(e)})

    def log_message(self, fmt, *args):
        pass  # silence : ne pas logger les valeurs


def main():
    if not PASS_FILE.exists() or not ADMIN_FILE.exists():
        raise SystemExit("Backend non initialise: lancer cli.py init d'abord")
    PID_FILE.write_text(str(os.getpid()))
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"local-backend pret sur http://127.0.0.1:{PORT}", flush=True)
    try:
        srv.serve_forever()
    finally:
        PID_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
