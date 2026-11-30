#!/usr/bin/env python3
"""Coffre chiffre via openssl CLI : AES-256-CBC + HMAC-SHA256 (encrypt-then-MAC).
Cle derivee par PBKDF2-HMAC-SHA256 (600 000 iterations). Dependances : openssl uniquement."""
import os, hashlib, hmac, subprocess, json
from pathlib import Path

HOME = Path.home() / ".local-backend"
VAULT = HOME / "vault.enc"
SALT_FILE = HOME / "salt.bin"
MAGIC = b"LCB1"  # Local Backend vault, version 1


def _derive(passphrase: str, salt: bytes) -> tuple[bytes, bytes]:
    dk = hashlib.pbkdf2_hmac("sha256", passphrase.encode(), salt, 600_000, dklen=64)
    return dk[:32], dk[32:]  # cle AES, cle HMAC


def init(passphrase: str):
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    salt = os.urandom(16)
    SALT_FILE.write_bytes(salt)
    SALT_FILE.chmod(0o600)
    enc_key, mac_key = _derive(passphrase, salt)
    VAULT.write_bytes(_seal(enc_key, mac_key, b"{}"))
    VAULT.chmod(0o600)
    return True


def _key(passphrase: str) -> tuple[bytes, bytes]:
    if not SALT_FILE.exists():
        raise RuntimeError("Coffre non initialise: lancer d'abord init")
    return _derive(passphrase, SALT_FILE.read_bytes())


def _seal(enc_key: bytes, mac_key: bytes, data: bytes) -> bytes:
    iv = os.urandom(16)
    ct = subprocess.run(
        ["openssl", "enc", "-aes-256-cbc", "-K", enc_key.hex(), "-iv", iv.hex()],
        input=data, capture_output=True, check=True,
    ).stdout
    body = MAGIC + iv + ct
    return body + hmac.new(mac_key, body, hashlib.sha256).digest()


def _open(enc_key: bytes, mac_key: bytes, blob: bytes) -> bytes:
    if not blob.startswith(MAGIC):
        raise RuntimeError("Format de coffre inconnu")
    iv, ct, mac = blob[4:20], blob[20:-32], blob[-32:]
    expected = hmac.new(mac_key, MAGIC + iv + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(mac, expected):
        raise RuntimeError("Coffre authentifie: mauvaise phrase ou donnees modifiees")
    return subprocess.run(
        ["openssl", "enc", "-d", "-aes-256-cbc", "-K", enc_key.hex(), "-iv", iv.hex()],
        input=ct, capture_output=True, check=True,
    ).stdout


def read(passphrase: str) -> dict:
    if not VAULT.exists():
        return {}
    ek, mk = _key(passphrase)
    return json.loads(_open(ek, mk, VAULT.read_bytes()).decode())


def write(passphrase: str, obj: dict):
    ek, mk = _key(passphrase)
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
    VAULT.write_bytes(_seal(ek, mk, data))
    VAULT.chmod(0o600)


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        print("usage: vault.py init|check <passphrase>", file=sys.stderr)
        raise SystemExit(2)
    cmd, phrase = sys.argv[1], sys.argv[2]
    if cmd == "init":
        init(phrase)
        print("coffre initialise")
    elif cmd == "check":
        try:
            read(phrase)
            print("OK")
        except Exception as e:
            print(f"ECHEC: {e}", file=sys.stderr)
            raise SystemExit(1)
