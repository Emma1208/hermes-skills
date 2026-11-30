---
name: secret-via-file
description: "Use when the user must provide a token, PAT, API key or password. Defines the safe handoff: the user writes the secret into a local file and sends only its path; the agent reads the file, stores the value in the local-backend vault, and never echoes it into chat. Covers Termux/Android paths, file hygiene, and revocation of tokens already leaked in conversation."
version: 1.0.0
author: Hermes Agent (pour Emmanuel)
license: MIT
platforms: [linux, android, termux]
metadata:
  hermes:
    tags: [secrets, credentials, file-handoff, privacy, chat-hygiene, local-backend, Termux]
    related_skills: [agent-secret-handling, local-backend]
---

# Secret via fichier — protocole de remise

Protocole pour qu'un utilisateur fournisse un secret **sans jamais le coller dans la conversation**. Le secret reste sur son appareil dans un fichier ; seul le **chemin** est communiqué à l'agent.

## Quand l'utiliser
- L'utilisateur doit donner un token GitHub (`ghp_...`, `github_pat_...`), une clé API, un mot de passe.
- Un secret a déjà été collé dans le chat → ne pas le réutiliser, expliquer la révocation.
- L'utilisateur demande « où je mets mon token pour que tu le voies ? », « comment tu veux que je te donne la clé ? ».

Ne pas confondre : `agent-secret-handling` = garder le secret hors des commandes une fois qu'on l'a ; `local-backend` = le coffre chiffré qui le stocke ; ce skill = **la remise utilisateur → agent**.

## Protocole côté utilisateur (à énoncer tel quel)

1. Écrire le secret dans un fichier avec un éditeur sur le téléphone, une seule ligne, sans espaces autour :
   ```
   ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
   ```
2. N'envoyer **que le chemin** du fichier dans le chat, jamais son contenu :
   ```
   /sdcard/token.txt
   ```
3. Le fichier peut être supprimé après import si l'agent n'a pas pu le faire lui-même.

**Chemins** : utiliser un chemin réellement visible depuis le shell qui exécute l'agent. Sur Termux, `/sdcard/...` fonctionne souvent ; dans un conteneur PRoot, vérifier d'abord avec `test -f <chemin> && echo ok`. Si le stockage externe n'est pas monté, écrire le fichier dans le conteneur (ex. `~/secrets/token.txt`).

## Protocole côté agent (ordre strict)

1. **Ne jamais demander** « colle le token ici ». Demander le chemin du fichier.
2. Vérifier l'existence et la taille du fichier **sans afficher son contenu** :
   ```bash
   test -s "<chemin>" && echo "fichier present" || echo "fichier absent"
   ```
3. Lire le fichier **en silence** — ne jamais le printer dans le chat ni dans une commande visible avec la valeur.
4. Enregistrer via le CLI du coffre (la valeur est lue par le CLI, pas passée en argument) :
   ```bash
   python3 ~/.hermes/skills/web-development/local-backend/scripts/cli.py set <nom> <chemin>
   ```
5. Confirmer **sans révéler la valeur** : nom enregistré + longueur du secret suffisent.
6. Si le secret avait été collé dans le chat avant : rappeler la révocation — GitHub : https://github.com/settings/tokens.
7. Proposer la suppression du fichier source. Si le scanner bloque la suppression, dire à l'utilisateur de le supprimer lui-même — ne pas contourner.

## Ce qu'on dit à l'utilisateur (formulation courte)

> Tu ne mets le token nulle part ici. Mets-le dans un fichier sur ton téléphone et envoie-moi seulement le chemin du fichier. Je le lis et je le range dans le coffre chiffré. Le secret ne passe jamais par le chat.

## Pièges rencontrés
1. **Demander le secret dans le chat** → il persiste dans l'historique. Toujours passer par le fichier.
2. **Passer la valeur en argument de commande** (`cli.py set name ghp_xxx`) →historique + scanner. Le CLI prend un **chemin**.
3. **Tronquer avec « ... »** en montrant un extrait → l'utilisateur le recopie mal. Aperçu avec `*` ou valeur complète sur `--reveal`.
4. **Oublier la révocation** d'un token déjà exposé → le coffre ne rend pas un token compromis sûr.
5. **Suppression bloquée par le scanner** : ne pas insister ni chercher un contournement ; demander à l'utilisateur de supprimer le fichier.
6. **Fichier vide ou tronqué** (messagerie qui coupe) : vérifier la longueur attendue — PAT classique `ghp_` = 40 chars, fin `github_pat_` ≈ 93.

## Checklist de vérification
- [ ] Le chat ne contient aucune valeur de secret, seulement un chemin.
- [ ] `test -s` effectué sans afficher le contenu.
- [ ] Enregistrement via `cli.py set <nom> <chemin>` (jamais la valeur en argument).
- [ ] Confirmation sans révélation, avec longueur ou nom seulement.
- [ ] Révocation rappelée si le secret a déjà été collé.
- [ ] Suppression du fichier source proposée (ou déléguée à l'utilisateur si bloquée).
