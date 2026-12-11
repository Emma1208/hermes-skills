---
name: pwa-github-data-sync
description: "Ship a single-file HTML app to GitHub Pages with a PAT-synced data.json (gzip+base64), plus manifest and service worker."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [GitHub, PWA, data.json, PAT, Deployment, base64, GitHub Pages]
    related_skills: [github-repo-management, github-auth]
---

# PWA + GitHub data.json Sync

Package a self-contained HTML application as an installable PWA whose data lives in `data.json` at the repository root, read and written by the app itself with a personal access token (PAT). Proven on `Emma1208/pedahp` (4 MB single-file app, French UI).

## When to use

- The user hands over one large `index.html` and wants it deployed to GitHub.
- The app must persist state in the repository, not only in `localStorage`.
- The user asks for a "sync" button, a PAT, base64 data, or mobile installation.

## Repository layout

| Path | Purpose |
| --- | --- |
| `index.html` | The whole app. All UI, sync module and boot code. |
| `data.json` | Envelope holding the app state as base64. |
| `manifest.webmanifest` | Name, icons, `standalone` display, relative scope. |
| `sw.js` | Service worker: shell cache, offline start. |
| `icons/icon-{180,192,512}.png`, `icons/icon-maskable-512.png` | Launcher icons. |
| `README.md` | Format of `data.json`, PAT scope, install steps. |

Create the repo with `auto_init: true` so `main` exists before the first PUT.

## Deploying files

- Create or replace: `PUT /repos/{owner}/{repo}/contents/{path}` with `message`, `content` (base64), `branch`.
- Updating an existing file **requires its current `sha`**; read it first with `GET .../contents/{path}`. Without it GitHub answers `422`.
- **Never PUT two files to the same branch in parallel**: the second request answers `409 ... is at <new head> but expected <old head>`. Upload sequentially, or create blobs plus one tree/commit.
- A multi-megabyte `index.html` cannot be passed inline by an agent. Read it from disk inside the request body: `"content": {"_fetchBase64": "local:/agent/current/generated/index.html"}` on a custom tool for that endpoint. The runtime encodes the file, so the model never emits 5 MB of base64. Icons and other binaries go the same way.
- Publish with `POST /repos/{owner}/{repo}/pages` (`source: {branch: main, path: /}`); the site lands on `https://<user>.github.io/<repo>/`.

## Envelope written by the app

```json
{
  "app": "pedahp",
  "schema": 1,
  "encoding": "gzip+base64",
  "updatedAt": "2026-12-11T18:40:00.000Z",
  "device": "Linux · Mozilla/5.0 …",
  "counts": { "lots": 12, "sources": 4, "options": 6, "classes": 3 },
  "payload": "H4sIAAAA…"
}
```

- Build the payload with the app's own export function (refactor `pedExport()` into `pedDataPayload()` returning the object) so the synced file matches what the app's importer expects.
- Encode: `JSON.stringify(payload)` → `TextEncoder` → `CompressionStream('gzip')` → base64. Fall back to plain `base64` when `CompressionStream` is missing, and record which one was used in `encoding`.
- Decode: base64 → bytes → `DecompressionStream('gzip')` when `encoding === 'gzip+base64'` → `TextDecoder` → hand the text to the existing importer (`new File([json], 'data.json')`), so archives and preferences are restored through the same path as a manual import.
- Keep accepting a plain readable export: if there is no `payload`, stringify the object itself.

## In-app sync module

- Config key `pedahp_gh_cfg_v1` holds `{repo, branch, pat, lastSyncAt, lastRemoteAt}` in `localStorage` only. **The PAT is never written to the repo, to `data.json`, or to the page source.**
- Read remote: `GET /repos/{owner}/{repo}/contents/data.json?ref=<branch>`, base64 content arrives with newlines — strip `\s+` before `atob`.
- Write: read the current `sha` (ignore `404` on a fresh repo), then `PUT` with `content: btoa(utf8(json))` and `sha`.
- `Synchroniser`: compare the remote `updatedAt` with the local `lastSyncAt`. If the repo is newer, ask for confirmation before pulling (a pull overwrites the device); otherwise push.
- Map errors to actionable French copy: `401` wrong PAT, `403` no write right or rate limit, `404` wrong repo/branch, `409` conflict, `422` bad request.
- Wire a header button plus a full settings card (repo, branch, PAT, three actions, state line). Disable the buttons while a sync runs.
- UTF-8 safe base64: chunk `String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000))`; never `btoa(unescape(encodeURIComponent(x)))` on large payloads.

## PWA files

- `manifest.webmanifest`: `name`, `short_name`, `id: "./"`, `start_url: "./index.html"`, `scope: "./"`, `display: standalone`, `theme_color`, `background_color`, `lang`, plus 192/512 `any` and one `maskable`. **All paths relative** — Pages serves the app from `/<repo>/`.
- Head tags: `link rel=manifest`, `apple-touch-icon`, `apple-mobile-web-app-capable`, `apple-mobile-web-app-title`, `theme-color`.
- `sw.js`: precache `./`, `index.html`, manifest and icons; `network-first` for navigations and `data.json`; `cache-first` with background refresh for other same-origin assets; return early for non-GET and cross-origin requests so the GitHub API and AI providers are never cached.
- Register only on `https:` or `localhost`, and bump the cache name (`pedahp-v1` → `v2`) whenever the shell changes, otherwise installed clients keep the old app.
- Keep the app a single file: the service worker only has to cache one document, and offline start works on the first visit after install.

## Verification checklist

1. `GET .../contents/{path}` for every file, compare `size` with the local bytes.
2. Load the Pages URL and confirm the app boots (title, tabs, settings card).
3. In the app: save repo/branch/PAT, press *Envoyer vers GitHub*, then `GET data.json` and confirm `payload` is non-empty and `updatedAt` is fresh.
4. Change something locally, press *Synchroniser*, confirm the remote `updatedAt` moves and the commit appears.
5. Install on a phone (Chrome: Install app / Safari: Share → Add to Home Screen) and reopen offline.

## Pitfalls

- A failed shell command discards every file it wrote: generate assets in a command that exits 0, or write them with a separate step.
- Public repo means `data.json` is world-readable: warn about student or customer data and suggest a private repo.
- Do not include the API-key vault in the export; the app keeps provider keys device-side.
- `has_pages` is false until Pages is enabled; enabling returns `html_url`, which is the URL to hand to the user.
