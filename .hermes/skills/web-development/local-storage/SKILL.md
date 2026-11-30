---
name: local-storage
description: "Use when an HTML/JS web app stores data in the browser localStorage and needs durable saves, versioned keys, safe migrations, quota handling, or a sync bridge to a shared JSON store. Covers read/write helpers, multi-key state, timestamp conflict rules, and avoiding data loss on PWA/mobile."
version: 1.0.0
author: Hermes Agent (pour Emmanuel)
license: MIT
platforms: [linux, android, termux]
metadata:
  hermes:
    tags: [localStorage, browser, persistence, PWA, JSON, sync, mobile, Termux]
    related_skills: [web-app-github-pwa]
---

# localStorage — persistance navigateur robuste

Procédure éprouvée pour stocker l'état d'une app HTML/JS dans le `localStorage` du navigateur **sans perdre de données**, et pour préparer le terrain vers une synchronisation `bdd.json` (voir `web-app-github-pwa`).

## Quand l'utiliser
- Une app isolée (`index.html`, souvent livrée via WhatsApp) persiste dans `localStorage` et l'utilisateur veut fiabiliser les sauvegardes.
- Migration d'une clé ancienne vers une nouvelle, ou passage d'une à **plusieurs** clés (ex. éditeur CV + module candidatures).
- Ajout d'un pont de synchro GitHub/`bdd.json` : il faut exposer l'état et maîtriser `ts` / `dirty`.
- PWA installée sur téléphone où le service worker peut servir un ancien code et faire croire à une perte de données.

Ne pas confondre avec `web-app-github-pwa` : ce skill couvre **le stockage local lui-même** ; l'autre couvre le déploiement GitHub Pages, OAuth et le pont distant complet.

## Règles de base (à appliquer dès la création)

1. **Helpers uniques** — Always lire/écrire via deux fonctions, jamais `localStorage.getItem` éparpillé :
   ```js
   function loadState(key, fallback) {
     try { const raw = localStorage.getItem(key); return raw ? JSON.parse(raw) : fallback; }
     catch (e) { return fallback; } // JSON corrompu -> repli, pas de crash
   }
   function saveState(key, value) {
     try { localStorage.setItem(key, JSON.stringify(value)); return true; }
     catch (e) { /* QuotaExceededError */ setStatus('Stockage plein'); return false; }
   }
   ```
   Critère de fin : aucun accès direct à `localStorage` hors de ces deux fonctions.

2. **Clé versionnée** — Utiliser `app-name-v1` ; quand la structure change, lire l'ancienne clé, fusionner, écrire la nouvelle, garder l'ancienne en secours. Ne jamais écraser silencieusement.

3. **`ts` dans l'état** — Horodatage `Date.now()` à chaque sauvegarde. C'est la **seule** source de vérité pour arbitrer local vs distant. Comparer toujours les `ts`, jamais l'ordre d'arrivée réseau.

4. **Plusieurs clés** — Repérer TOUTES les clés (`grep -o 'localStorage.getItem([^)]*)' fichier.html`). Exposer un état agrégé `window.__appState = () => ({ a: loadState(K1), b: loadState(K2) })` et appeler le pont de synchro dans **chaque** fonction de persistance.

## Anti-perte de données (OBLIGATOIRE avant tout pont distant)

Quatre bugs classiques détruisent les saisies ; les corriger dès la création du pont (détails : `web-app-github-pwa` → `references/sync-data-loss.md`) :

1. `push()` doit **aligner le `ts` local** sur celui envoyé, sinon le `pull()` auto croit le distant plus récent et écrase les saisies non envoyées.
2. Un drapeau `dirty` marque les modifs locales, mais **ne doit JAMAIS bloquer `pull()`** : il sert seulement au statut et à la logique d'envoi. La comparaison des `ts` suffit. Cas réel : deux navigateurs différents ne retrouvent pas les données parce que `dirty` restait vrai.
3. `schedulePush()` ne doit **pas** faire `clearTimeout` à chaque frappe : garder le premier timer (`if (timer) return`) sinon rien n'est jamais envoyé.
4. En cas d'échec réseau : garder les données locales, l'indiquer dans le statut, **et remettre `dirty = false`**. Le drapeau ne fait pas partie du `pull()`.

## Quota et fiabilité mobile

- `localStorage` ≈ 5 Mo par origine ; stocker des données, pas des blobs. Pour des fichiers, passer par IndexedDB.
- Toujours `try/catch` sur `setItem` : sur PWA/Android le quota peut être atteint sans prévenir.
- Ne jamais stocker de secret (PAT, token) en dur dans le HTML. Si un PAT saisi est conservé, c'est dans `localStorage` **par appareil** — ou mieux, derrière un Worker (voir `web-app-github-pwa` → `references/pat-proxy-worker.md`).
- Après correction d'une app installée, incrémenter `CACHE_NAME` du `sw.js` : un SW périmé sert l'ancien `index.html` et fait croire à une perte de données alors que le code est bon.

## Procédure de migration de clé

1. Lire l'ancienne clé avec `loadState`, vérifier la structure.
2. Fusionner avec la structure cible (ajouter les champs manquants avec leurs valeurs par défaut) — **étendre les clés, ne pas les renommer** (piège réel : renommer casse le `compute()` d'une app de compta).
3. Écrire la nouvelle clé via `saveState`.
4. Garder l'ancienne clé intacte comme copie de sécurité pendant une version.
5. Vérifier : recharger la page deux fois, comparer `loadState()` avant/après.

## Pièges rencontrés
1. **JSON corrompu** : un `getItem` non protégé fait planter toute l'app au chargement. Toujours `try/catch` + fallback.
2. **Clé en dur dupliquée** : la même chaîne `app-v1` copiée dans 6 endroits ; un correctif n'en change que 5 → données fantômes. Centraliser `const KEY = 'app-v1'`.
3. **`JSON.stringify(undefined)`** renvoie `undefined` et `setItem` stocke la chaîne `"undefined"`. Valider l'objet avant écriture.
4. **Casse du nom de fichier distant** : GitHub distingue `bdd.json` de `BDD.json` — harmoniser les références avant de brancher le pont (voir `web-app-github-pwa`).
5. **Annoncer « fait » sans preuve** : recharger réellement la page et relire la valeur avant de rapporter le résultat.

## Checklist de vérification
- [ ] Tous les accès passent par `loadState`/`saveState` avec `try/catch`.
- [ ] Clé versionnée, `ts` présent et mis à jour à chaque sauvegarde.
- [ ] Toutes les clés de l'app recensées et exposées si synchro.
- [ ] `dirty` jamais utilisé pour bloquer `pull()`.
- [ ] Timer de `schedulePush()` non réinitialisé à chaque frappe.
- [ ] Échec réseau → données locales conservées + `dirty=false` + statut.
- [ ] Aucun secret en dur dans le HTML.
- [ ] `sw.js` `CACHE_NAME` incrémenté après correction d'une app installée.
- [ ] Rechargement réel effectué et valeur relue avant de dire « fait ».
