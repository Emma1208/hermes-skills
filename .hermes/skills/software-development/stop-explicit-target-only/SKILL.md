---
name: stop-explicit-target-only
description: "Use when the user says 'stop it', 'arrête le', 'kill that' about a background process, server or job. Stops ONLY the explicitly designated target, audits what is running first, reads the referent from context, and leaves all other background services untouched unless named. Prevents collateral damage from over-eager cleanup."
version: 1.0.0
author: Hermes Agent (pour Emmanuel)
license: MIT
platforms: [linux, android, termux]
metadata:
  hermes:
    tags: [sessions, background-processes, cleanup, precision, user-intent, stop]
    related_skills: [local-backend, local-domain-emk, cronjob]
---

# Stop — cible explicite uniquement

Règle de précision pour les arrêts de processus : **on arrête ce qui est désigné, rien d'autre.**

## Quand l'utiliser
- « Arrête le », « stop », « arrête ça », « kill le serveur », « stoppe le job ».
- Toute demande d'arrêt d'un processus de fond, serveur, watcher ou tâche planifiée.
- Cas réel : l'utilisateur voulait arrêter le serveur `.emk` (port 8080) ; j'ai aussi coupé le backend local (port 8787) qui n'était pas visé → protestation justifiée.

Ne pas confondre : « arrête tout » est une demande globale explicite (rare) ; sans ce mot, le périmètre est **la cible mentionnée**.

## Procédure (ordre strict)

1. **Auditer avant d'agir** — lister les processus de fond pour connaître l'état réel :
   ```
   process(action='list')
   ```
   Noter PID, commande, port, session_id de chaque processus actif.

2. **Déterminer le référent depuis le contexte immédiat** :
   - Quel serveur/job a été mentionné en dernier dans la conversation ?
   - Quel est le seul processus qui correspond au mot utilisé ?
   - Si le message est ambigu (plusieurs candidats), **demander** avant de couper. Ne jamais deviner.

3. **Arrêter UNIQUEMENT la cible** :
   ```
   process(action='kill', session_id='<cible>')
   ```
   Un seul `kill` par demande, sauf si l'utilisateur a nommé plusieurs cibles.

4. **Ne pas « aider » en nettoyant le reste** — pas de `pkill` large, pas de boucle sur tous les sessions, pas de kill des « autres serveurs oubliés ». Le backend, les cron et les watchers restent en place s'ils ne sont pas nommés.

5. **Vérifier le périmètre** : confirmer que la cible est arrêtée **et** que les autres processus actifs tournent toujours. C'est cette contre-vérification qui manquait dans le cas réel.

6. **En cas d'erreur** : si un autre processus a été arrêté par erreur, le **relancer immédiatement** et le dire clairement, puis enregistrer la leçon (mémoire + ce skill).

## Exemple — cas réel

Contexte : serveur `.emk` (8080, session `proc_26d...`) et backend local (8787, session `proc_b35...`) actifs.
User : « Oui, arrête le. »

- ✅ Correct : `kill proc_26d...` (le serveur `.emk` mentionné), puis vérifier que `proc_b35...` tourne encore.
- ❌ Erreur commise : tuer `proc_26d...` **et** `proc_b35...` → backend coupé alors que personne ne l'avait demandé.

## Pièges
1. **Sur-interpréter « arrête le » comme un nettoyage global** : non, le périmètre est la cible.
2. **`pkill -f python` ou équivalent large** : tue tout, y compris les services non visés.
3. **Oublier de vérifier les survivants** : l'arrêt réussi de la cible ne justifie pas de toucher au reste.
4. **Ne pas relancer en cas d'erreur** : si un service a été coupé à tort, le remettre en ligne avant de répondre.
5. **Confondre « arrête le serveur web » et « arrête le backend »** : ce sont deux processus distincts (ports 8080 vs 8787).

## Checklist de vérification
- [ ] `process(action='list')` effectué avant l'arrêt.
- [ ] Référent identifié depuis le contexte (ou demande si ambigu).
- [ ] Un seul `kill`, sur la cible explicite.
- [ ] Aucun `pkill`/kill en masse.
- [ ] Vérification : cible arrêtée **et** autres processus toujours actifs.
- [ ] En cas d'erreur : service non visé relancé et le dit clairement.
