---
name: local-domain-emk
description: "Use when the user wants friendly .emk names for apps on their own phone while keeping the public URL on GitHub Pages (*.github.io). Sets up a local web server plus dnsmasq resolving *.emk to 127.0.0.1, with /etc/hosts entries for CLI tools and Android private DNS instructions. .emk is not a real TLD (absent from IANA) so it can only work locally."
version: 1.0.0
author: Hermes Agent (pour Emmanuel)
license: MIT
platforms: [linux, android, termux]
metadata:
  hermes:
    tags: [domain, DNS, dnsmasq, local, GitHub Pages, emk, reverse-proxy, mobile]
    related_skills: [web-app-github-pwa, backend, local-backend]
---

# Domaine local `.emk` — privé chez soi, `.github.io` en public

`.emk` **n'existe pas** dans la liste IANA des TLD → aucun registrar ne le vend. Mais rien n'empêche de le résoudre **sur son propre appareil** via un DNS local. Résultat : `gestion.emk` ouvre l'app chez toi, et `https://emma1208.github.io/gestion-de-classe` reste l'adresse publique.

## Quand l'utiliser
- L'utilisateur veut « exemple.emk chez moi, github.io en public ».
- Il veut des noms courts mémorisables pour ses PWA sur son téléphone.
- Il veut tester une app avec une URL qui ressemble à un domaine réel sans payer.

Ne pas confondre : c'est un **réseau local**, pas un vrai domaine public.

## architecture
```
Navigateur Android
   |  (DNS: Private DNS = 127.0.0.1 ou dnsmasq local)
   v
dnsmasq (127.0.0.1:53)  ->  *.emk = 127.0.0.1
   |
serveur web local (127.0.0.1:8080) -> sert les HTML
   |
fichiers /root/*.html
```

## Étapes (ordre strict)

### 1. Vérifier l'environnement
```bash
id -u                       # 0 = root dans PRoot
cat /system/etc/hosts       # lu par Chrome Android, souvent non modifiable
command -v dnsmasq || apt-get install -y dnsmasq
```
-Si `/system` est plein ou readonly (cas réel : 867M/867M), **ne pas essayer d'écrire** `/system/etc/hosts`. Passer par le DNS local.

### 2. Créer le serveur web local
`scripts/serve_emk.py` : `http.server` sur `127.0.0.1:8080`, sert un dossier de HTML, et route par nom d'hôte (`gestion.emk` → `gestion-de-classe-operationnel-index.html`, etc.). Table de routage dans `scripts/routes.json` (modifiable sans toucher au code).

### 3. Résolution — ce qui MARCHE réellement ici
**`/etc/hosts` du PRoot suffit** pour tous les outils en ligne de commande (`curl`, `wget`, scripts). Vérifié : `curl http://compta.emk:8080` → HTTP 200 avec le bon HTML. C'est la méthode à utiliser en priorité.

**dnsmasq est optionnel et limité** : dans ce PRoot, le port 53 est refusé (`failed to create listening socket for port 53: Permission denied`). Passer au port 5353 si besoin, mais Chrome Android (hôte) n'utilise pas le DNS du conteneur de toute façon — donc dnsmasq n'apporte rien pour le navigateur du téléphone. Ne pas insister ; documenter la limite.

### 4. `/etc/hosts` du PRoot (outils CLI seulement)
Ajouter `127.0.0.1 gestion.emk compta.emk cv.emk`. **Ne remplace pas le DNS Android** : Chrome utilise `/system/etc/hosts`. C'est pour `curl`, `wget`, les scripts dans le conteneur.

### 5. Pont public (reste inchangé)
Le déploiement GitHub Pages continue normalement via `web-app-github-pwa` : `https://<owner>.github.io/<repo>/`. Le nom `.emk` est **uniquement local** — ne jamais le mettre dans un CNAME ni dans la config Pages.

### 6. Android — faire résoudre `.emk` par Chrome
Deux options :
- **Option A (recommandée, sans root)** : réglage Android *Réseau privé DNS* → *Nom d'hôte privé* → `dns.emk` (nécessite que dnsmasq écoute sur l'IP du téléphone, pas seulement 127.0.0.1) — sinon :
- **Option B (la plus simple ici)** : ouvrir `http://gestion.emk:8080` depuis un navigateur **dans le conteneur** (Termux : `am start -a android.intent.action.VIEW -d http://gestion.emk:8080`), ou utiliser le proxy HTTP local.

Note véridique : sur un Android non rooté, Chrome utilise `/system/etc/hosts` et le DNS système. Un dnsmasq qui n'écoute que sur `127.0.0.1` du conteneur ne sera **pas** utilisé par Chrome sur le réseau hôte. Pour que ça marche vraiment sur le téléphone, il faut soit (a) un DNS sur l'IP de l'interface du conteneur + Private DNS pointant dessus, soit (b) modifier `/system/etc/hosts` (root Android). Vérifier ce qui est faisable avant de promettre.

## Pièges rencontrés
1. **`.emk` n'est pas un TLD réel** : IANA ne le connaît pas. Le dire clairement, ne pas laisser croire qu'on a acheté un domaine.
2. **`/system/etc/hosts` non modifiable** : `/system` readonly/plein. Ne pas insister ; utiliser le DNS ou le navigateur du conteneur.
3. **dnsmasq démarré par systemd échoue en PRoot** : `policy-rc.d denied`. Le lancer manuellement avec `--no-daemon &`.
4. **Port 53 déjà pris** : vérifier avant ; sinon `dnsmasq -p 5353` et configurer Private DNS en conséquence.
5. **Mélanger local et public** : ne jamais pousser un CNAME `.emk` vers GitHub Pages — ça casserait l'URL publique.

## Checklist de vérification
- [ ] `curl http://compta.emk:8080` → contenu de ma compta syscohada (HTTP 200).
- [ ] `/etc/hosts` PRoot contient les noms `.emk`.
- [ ] `https://<owner>.github.io/<repo>/` répond toujours HTTP 200 (public intact).
- [ ] Aucun CNAME `.emk` dans le dépôt Pages.
- [ ] Limite du DNS local expliquée à l'utilisateur (privé, pas Internet).
