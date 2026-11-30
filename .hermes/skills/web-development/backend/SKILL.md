---
name: backend
description: "Use when a web app needs a server side: a serverless backend (Cloudflare Worker / Pages Functions), REST API routes, secret handling (PAT/API keys), data storage (KV/D1/R2), CORS, or an OAuth/proxy gateway for a static PWA. Covers auth, validation, error responses and deployment verification without a paid cloud account."
version: 1.0.0
author: Hermes Agent (pour Emmanuel)
license: MIT
platforms: [linux, android, termux]
metadata:
  hermes:
    tags: [backend, serverless, Cloudflare, Worker, API, REST, secrets, KV, D1, OAuth, CORS]
    related_skills: [web-app-github-pwa, local-storage, hermes-agent]
---

# Backend — API et services sans serveur

Procédure éprouvée pour ajouter un backend à une app statique (PWA) **sans carte bancaire ni serveur dédié**, avec secrets hors du code client et vérification réelle du déploiement.

## Quand l'utiliser
- Une app `index.html` doit appeler une API, lire/écrire des données partagées, ou cacher un secret (PAT GitHub, clé API) que le navigateur ne doit jamais voir.
- L'utilisateur refuse la facturation (Google Cloud etc.) → Cloudflare Worker / Pages Functions en gratuit.
- Migration d'un PAT saisi dans `localStorage` vers un proxy qui détient le secret (`GH_TOKEN`).
- Multi-utilisateurs : un jeu de données isolé par utilisateur via OAuth GitHub, passerelle Auth0 pour « Continuer avec Google ».

Ne pas confondre : `web-app-github-pwa` = déploiement Pages + pont `bdd.json` direct ; ce skill = **la couche serveur** quand le direct ne suffit plus (secret, CORS, logique, multi-user).

## Choisir la couche

| Besoin | Solution |
|---|---|
| Cacher un secret, proxy GitHub | Cloudflare Worker (1 fichier `worker.js`) |
| Routes API liées à une app Pages | Pages Functions (`/functions/api/*.js`) |
| Données clé-valeur simples | Workers KV |
| Données relationnelles (tables, users) | D1 (SQLite) |
| Fichiers / images | R2 |
| OAuth multi-user | GitHub OAuth + Worker, ou Auth0 pour Google |

Règle : commencer par le **plus simple qui fonctionne** (Worker unique) ; n'ajouter KV/D1 que si l'état dépasse un JSON.

## Worker minimal (patterns éprouvés)

```js
export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    // CORS — toujours explicite pour une PWA servie depuis Pages
    const cors = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type,X-App-Key,Authorization'
    };
    if (request.method === 'OPTIONS') return new Response(null, { headers: cors });

    try {
      if (url.pathname === '/api/data' && request.method === 'GET') {
        const key = request.headers.get('X-App-Key');
        if (!key || key !== env.APP_KEY)
          return json({ error: 'unauthorized' }, 401, cors);
        const val = await env.MY_KV.get('state');
        return json(val ? JSON.parse(val) : {}, 200, cors);
      }
      return json({ error: 'not found' }, 404, cors);
    } catch (e) {
      return json({ error: String(e && e.message || e) }, 500, cors);
    }
  }
};
function json(obj, status, headers) {
  return new Response(JSON.stringify(obj), { status,
    headers: { 'Content-Type': 'application/json', ...headers } });
}
```

Critère de fin : le Worker répond en JSON avec le bon code HTTP pour **chaque** branche (200/401/404/500) et gère `OPTIONS`.

## Secrets — règles absolues

- Secrets dans `env` du Worker (`wrangler secret put GH_TOKEN`), **jamais** dans le HTML ni dans le dépôt.
- Le client n'envoie qu'une `X-App-Key` publique (ou son token OAuth), jamais le PAT.
- Ne jamais tronquer un secret avec « ... » quand on le donne à l'utilisateur : le donner **complet et exact**, sinon il le retape et perd des heures.
- Un secret collé en clair dans une conversation doit être **révoqué/régénéré** immédiatement (GitHub : https://github.com/settings/tokens).
- Après tout changement de secret, redéployer le Worker et sonder à nouveau.

## Validation et réponses

- Toujours valider la charge utile côté serveur (types, tailles, champs requis) avant d'écrire — le client n'est pas fiable.
- Réponses d'erreur uniformes `{ error: message }` avec un code HTTP parlant (400 validation, 401 auth, 404 route, 500 serveur).
- Ne jamais renvoyer une stack trace complète au client en production.
- Sur un long code collé dans un éditeur mobile (Cloudflare UI), fournir une version **courte et compacte** (~27 lignes fonctionnent ; ~100 lignes se font tronquer et créent un SyntaxError).

## CORS et PWA

- Mettre `Access-Control-Allow-Origin` explicite et gérer `OPTIONS` en premier (sinon le navigateur bloque avant même d'atteindre la logique).
- Le service worker de la PWA doit **toujours `fetch` les appels API** (jamais de cache des données) — voir `web-app-github-pwa`.
- Après correction du backend, incrémenter `CACHE_NAME` du `sw.js` si l'app est déjà installée, sinon l'ancien code continue d'appeler la vieille URL.

## Déploiement et vérification (OBLIGATOIRE)

1. Déployer : `npx wrangler deploy` (Worker) ou `wrangler pages deploy` (Functions).
2. **Sonder réellement** avant d'annoncer — utiliser `scripts/probe_worker.sh <URL> [CLIENT_ID]` de `web-app-github-pwa` comme modèle :
   - CORS : `curl -i -X OPTIONS -H 'Origin: https://exemple.pages.dev' <URL>` → en-têtes présents.
   - Sans clé : `curl -i <URL>/api/data` → **401**.
   - Mauvais corps : `curl -i -X POST -d '{' ...` → **400**.
   - Route inconnue : **404**.
   - Ne jamais envoyer de vrai secret pendant le sondage.
3. Si OAuth : vérifier le Client ID **caractère par caractère** (cas réel : `O` vs `0`, `li` vs `1i` → « redirect_uri is not associated »). `curl -D` sur `/login/oauth/authorize?client_id=...` doit donner 302 vers login.
4. Confirmer le titre/contenu distant avec un cache-buster avant de dire « fait ».

## Pièges rencontrés
1. **Secret dans le HTML** : un PAT en dur est visible par n'importe qui. Toujours derrière le Worker.
2. **`OPTIONS` non géré** : requête pré-flight bloquée, l'app échoue sans erreur serveur visible.
3. **Client ID tronqué/erroné** : erreur OAuth même avec une config correcte ; auditer dans l'ordre (code servi → authorize → callback → sw.js).
4. **Faux-positive de sous-agent** : un rapport « completed » peut cacher un échec d'API. Vérifier l'artefact réel (`curl`, statut HTTP, contenu) avant de rapporter.
5. **Reset OAuth** : nouveau Client + nouveau Worker + nouveau dépôt `*-reset` ; retirer d'abord le bouton/pont de l'app. Voir `web-app-github-pwa` → `references/oauth-reset.md`.

## Checklist de vérification
- [ ] Secrets dans `env`, aucun en clair dans le code/dépôt.
- [ ] CORS + `OPTIONS` gérés en premier.
- [ ] Chaque branche renvoie un code HTTP et un corps `{ error }` cohérents.
- [ ] Charge utile validée côté serveur avant écriture.
- [ ] `wrangler deploy` réussi et sondage réel (401/400/404/CORS) effectué.
- [ ] `sw.js` `CACHE_NAME` incrémenté si l'app est déjà installée.
- [ ] Aucun secret réel utilisé pendant le sondage.
- [ ] Artefact distant vérifié avant d'annoncer « fait ».
