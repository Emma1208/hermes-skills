---
name: local-backend
description: "Use when the user wants a private backend on this machine to store API tokens, keys and endpoints without pasting them into chat. Provides an encrypted local vault (AES-256-GCM) + a loopback-only REST API with token auth, plus a CLI to register/read secrets via files so secrets never enter command strings."
version: 1.0.0
author: Hermes Agent (pour Emmanuel)
license: MIT
platforms: [linux, termux]
metadata:
  hermes:
    tags: [backend, vault, secrets, REST, localhost, encryption, openssl, privacy]
    related_skills: [backend, agent-secret-handling, local-storage]
---

# Local Backend — coffre + API privée

Backend **local** qui stocke tokens, clés API et endpoints dans un coffre chiffré et les expose via une API REST sur `127.0.0.1` seulement. But : l'utilisateur n'a jamais besoin de coller un secret dans le chat — il écrit son secret dans un fichier local, le CLI le lit, le serveur le chiffre.

## Quand l'utiliser
- L'utilisateur veut « ton propre backend ici » avec « enregistrer des tokens et des APIs ».
- Un secret a été collé en clair dans le chat (comme un `ghp_...`) → ne jamais le réutiliser ; fournir un mécanisme sûr pour les suivants.
- Une app locale doit consommer des secrets sans les embarquer dans le HTML (`localStorage`, code source).

Ne pas confondre : `backend` = serveur distant (Cloudflare Worker) ; ce skill = **coffre local chiffré + API loopback**.

## Architecture
- `scripts/server.py` — serveur `http.server` sur `127.0.0.1:8787`, routes REST, auth par jeton `X-Admin-Key`.
- `scripts/vault.py` — chiffrement **AES-256-CBC + HMAC-SHA256** (encrypt-then-MAC) via `openssl enc` (GCM n'est pas supporté par `openssl enc` : « AEAD ciphers not supported »). Clé dérivée d'une phrase maîtresse avec `PBKDF2` (600 000 itérations, sel aléatoire). Deux clés issues du PBKDF2 : une pour AES, une pour le HMAC.
- `scripts/cli.py` — registre/lit/supprime un secret **depuis un fichier**, jamais depuis un argument de commande.
- Données : `~/.local-backend/vault.enc` (binaire chiffré) + `~/.local-backend/config.json` (hash du jeton admin, sel — jamais de secret en clair).

## Démarrage (une seule commande à la fois sur Termux)
```bash
python3 <skill>/scripts/server.py &
# le serveur écrit son pid dans ~/.local-backend/server.pid
curl -s http://127.0.0.1:8787/health   # -> {"ok":true,"secrets":N}
```

## Enregistrer un secret SANS le coller dans le chat
1. L'utilisateur crée un fichier local (ex. avec un éditeur sur son téléphone) :
   ```
   /sdcard/mon_token.txt   ->  contenu = le secret, une seule ligne
   ```
2. Le CLI lit le fichier et appelle l'API :
   ```bash
   python3 <skill>/scripts/cli.py set github_pat /sdcard/mon_token.txt
   ```
   Le secret ne passe **jamais** dans la ligne de commande ni dans l'historique du shell.
3. Lire une valeur (retourne seulement un aperçu `ghp_•••abc` par défaut) :
   ```bash
   python3 <skill>/scripts/cli.py get github_pat --reveal   # complet, sur demande explicite
   ```
4. Enregistrer un endpoint :
   ```bash
   python3 <skill>/scripts/cli.py set api_gestion https://exemple.pages.dev/api
   ```

## Routes REST
| Méthode | Route | Effet |
|---|---|---|
| GET | `/health` | `{"ok":true,"secrets":N}` |
| GET | `/list` | noms des clés (jamais les valeurs) |
| GET | `/get/<nom>?reveal=1` | valeur (protégée par `X-Admin-Key`) |
| POST | `/set` | `{name, value}` — chiffre et persiste |
| DELETE | `/del/<nom>` | supprime |
| GET | `/env` | modèle d'injection `env` pour un Worker (sans valeurs) |

Toutes les routes sauf `/health` exigent l'en-tête `X-Admin-Key`. Le jeton admin est généré au premier lancement et écrit **avec les droits 600** dans `~/.local-backend/admin.key` — le CLI le lit automatiquement.

## Sécurité — règles absolues
- **Loopback uniquement** : le serveur écoute `127.0.0.1`, jamais `0.0.0.0`.
- **Aucun secret dans la ligne de commande** : le CLI prend un *chemin de fichier*, pas une valeur. Le scanner de sécurité n'a rien à flagger.
- **Aucun secret dans le dépôt** : `vault.enc`, `admin.key`, `config.json` sont dans `.gitignore`.
- **Chiffrement au repos** : AES-256-CBC + HMAC-SHA256 (encrypt-then-MAC, donc intégrité vérifiée avant déchiffrement). Sans la phrase maîtresse, le fichier est inintelligible et toute modification est détectée.
- **Rotation** : tout secret déjà collé dans le chat doit être révoqué chez le fournisseur (GitHub : https://github.com/settings/tokens). Le coffre ne rend pas un token exposé sûr.
- **Aperçu par défaut** : `get` sans `--reveal` masque la valeur avec des `*` (jamais de « ... » pour ne pas laisser croire qu'une valeur est complète). Ne donner le complet que sur demande explicite `--reveal` et **jamais tronqué** (piège classique : l'utilisateur le recopie mal).

## Pièges rencontrés
1. **Secret en argument de commande** → le scanner bloque et l'historique le garde. Toujours passer par un fichier.
2. **`0.0.0.0`** → expose le coffre sur le réseau. Forcer `127.0.0.1`.
3. **Révoquer oublié** → un token collé reste valable. Rappel.systematique.
4. **Passer le base64/secret en `python3 -c`** → `Argument list too long` ou historique. Le CLI lit le fichier lui-même.
5. **Longueur du token** : PAT classique `ghp_` = 40 chars ; fin `github_pat_` ≈ 93. Un token tronqué est inutilisable — vérifier la longueur avant de stocker.
6. **Serveur déjà lancé** → vérifier `~/.local-backend/server.pid` avant de redémarrer, sinon double bind.

## Vérification (checklist)
- [ ] Serveur répond `/health` sur `127.0.0.1:8787`.
- [ ] `curl` sans `X-Admin-Key` sur `/list` → **401**.
- [ ] Écriture d'un secret factice via fichier puis lecture → valeur correcte.
- [ ] `vault.enc` est binaire et ne contient pas le secret en clair (`grep -a` échoue).
- [ ] Aucun secret dans l'historique ni dans les arguments de commande.
- [ ] Rappel de révocation fait si un token a été collé dans le chat.
