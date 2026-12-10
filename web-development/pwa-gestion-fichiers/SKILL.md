---
name: pwa-gestion-fichiers
description: Use when building a PWA for file management with encrypted vault, AI assistant, and GitHub sync. Provides complete project structure with IndexedDB storage, AES-GCM vault (passphrase or 4-digit PIN), multi-provider AI chat, and GitHub API sync via PAT.
category: web-development
tags:
  - pwa
  - indexeddb
  - encryption
  - ai-assistant
  - github-sync
  - offline-first
---

# PWA Gestion de Fichiers IA

Complete Progressive Web App for local file management with AI assistant and GitHub synchronization.

## Features

- **File Library**: Import HTML/TXT files, static preview, download, copy
- **Encrypted Vault**: AES-GCM + PBKDF2 (600k iterations) for API keys
  - Passphrase (12+ chars) or 4-digit PIN (with security warning)
  - Auto-locks on reload
- **Memos**: Local plaintext notes
- **AI Assistant**: Multi-provider (OpenRouter, Groq, Gemini, DeepSeek, Cloudflare, GitHub, etc.)
  - Local search across files/memos/keys
  - Remote chat with selected provider
  - Free-model filtering
- **GitHub Sync**: Push/pull `data.json` via GitHub Contents API
  - PAT stored in vault (provider: "github")
  - Configurable repo/branch/path
- **PWA Ready**: manifest.json, service worker, icons, installable

## Project Structure

```
gestion-fichiers-pwa/
├── index.html          # Main app (single-file, ~60KB)
├── manifest.json       # PWA manifest
├── sw.js               # Service worker (cache-first + network-first for data.json)
├── data.json           # Exported data (files, memos, vault meta, connection, sync config)
├── icon-192.png        # PWA icon
└── icon-512.png        # PWA icon
```

## Deployment

```bash
# Clone repo
gh repo create Emma1208/gestion-fichiers-pwa --public --clone
cd gestion-fichiers-pwa

# Add files (index.html, manifest.json, sw.js, data.json, icons)
git add . && git commit -m "Add PWA" && git push

# Enable GitHub Pages (root, main branch)
gh api repos/Emma1208/gestion-fichiers-pwa/pages -X POST -f source[branch]=main -f source[path]=/
```

Live at: `https://emma1208.github.io/gestion-fichiers-pwa/`

## Usage in Hermes

This skill documents the complete project. To recreate or extend:

1. Copy `index.html` as base
2. Modify providers in `DIRECT` array
3. Adjust vault derivation parameters if needed
4. Add new sync targets in sync section

## Security Notes

- Vault uses Web Crypto API (AES-GCM, PBKDF2)
- Passphrase/PIN never stored; only salt+IV+ciphertext in IndexedDB
- 4-digit PIN = 10,000 combinations → **warn users** (UI shows warning)
- GitHub PAT has `repo` scope → full repo access; use dedicated token
- Service worker caches static assets only; `data.json` uses network-first
- All AI requests go direct from browser (no proxy); CORS must allow

## Extending

### Add New AI Provider

Add to `DIRECT` array in `index.html`:
```js
{id:'myprovider',name:'My Provider',base:'https://api.myprovider.com/v1',portal:'https://myprovider.com/keys',free:['model-id']}
```

### Add New Sync Target

Extend sync section with new `syncTarget` config and adapter function.

### Custom Vault Iterations

Change `iterations:600000` in `derive()` function (higher = slower unlock, more secure).