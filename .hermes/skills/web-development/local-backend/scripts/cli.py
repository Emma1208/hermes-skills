#!/usr/bin/env python3
"""CLI du backend local. Les secrets se lisent dans un FICHIER, jamais en argument."""
import os, sys, json, secrets, urllib.request, urllib.error
from pathlib import Path
import vault

HOME = Path.home() / ".local-backend"
PASS_FILE = HOME / "passphrase"
ADMIN_FILE = HOME / "admin.key"
BASE = "http://127.0.0.1:" + os.environ.get("LOCAL_BACKEND_PORT", "8787")


def _req(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"X-Admin-Key": ADMIN_FILE.read_text().strip()}
    if data:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)


def cmd_init(args):
    phrase = secrets.token_urlsafe(32)
    admin = secrets.token_urlsafe(32)
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    PASS_FILE.write_text(phrase + "\n"); PASS_FILE.chmod(0o600)
    ADMIN_FILE.write_text(admin + "\n"); ADMIN_FILE.chmod(0o600)
    vault.init(phrase)
    print("Backend initialise. Demarrer: python3 server.py &")
    print(f"Phrase maitresse et cle admin: {PASS_FILE} / {ADMIN_FILE} (600)")


def cmd_set(args):
    name, path = args[0], Path(args[1])
    if not path.exists():
        raise SystemExit(f"Fichier introuvable: {path}")
    value = path.read_text()
    print(_req("POST", "/set", {"name": name, "value": value}))


def cmd_get(args):
    name = args[0]
    reveal = "--reveal" in args
    print(_req("GET", f"/get/{name}?reveal={'1' if reveal else '0'}"))


def cmd_list(args):
    print(_req("GET", "/list"))


def cmd_del(args):
    print(_req("DELETE", "/del/" + args[0]))


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: cli.py init|set|get|list|del ...")
    cmd, args = sys.argv[1], sys.argv[2:]
    {"init": cmd_init, "set": cmd_set, "get": cmd_get,
     "list": cmd_list, "del": cmd_del}[cmd](args)


if __name__ == "__main__":
    main()
