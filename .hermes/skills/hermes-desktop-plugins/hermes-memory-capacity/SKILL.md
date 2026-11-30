---
name: hermes-memory-capacity
description: Augmenter et gérer la capacité de la mémoire persistante Hermes (MEMORY.md / USER.md) — paramètres exacts, limites, redémarrage et stratégie skills.
version: 1.0.0
metadata:
  hermes:
    tags: [hermes, memory, configuration, capacity]
---

# Capacité mémoire Hermes — réglages et stratégie

## Paramètres exacts (vérifiés dans la version installée)

Fichier : `~/.hermes/config.yaml`, section `memory` :

```yaml
memory:
  memory_enabled: true
  user_profile_enabled: true
  memory_char_limit: 6000   # mémoire de l'agent (notes) — AUGMENTÉ de 2200
  user_char_limit: 1375     # profil utilisateur — inchangé
  nudge_interval: 10
  flush_min_turns: 6
```

## Commande pour modifier

```bash
hermes config set memory.memory_char_limit 6000
hermes config set memory.user_char_limit 1375
```

⚠️ **Redémarrage obligatoire** (`/new` ou relance du processus) : la limite est lue au démarrage. Tant que le processus tourne, l'ancienne valeur (2 200) reste active — l'outil `memory` refuse les ajouts au-delà.

## Vérification

```bash
grep -n "memory_char_limit\|user_char_limit" /root/.hermes/config.yaml
hermes memory status
```

## Coût

La mémoire est injectée dans **chaque message**. Passer de 2 200 → 6 000 augmente la consommation de tokens à chaque tour.

## Stratégie recommandée

1. **Mémoire active** (6 000) : faits stables, conventions, signaux, stack courante.
2. **Skills** (illimités) : détails longs, procédures, historique — chargés à la demande.
   - `emmanuel-collaboration` : profil complet + style de travail
   - `web-app-github-pwa` : procédure déploiement PWA
   - `hermes-memory-capacity` : ce skill
3. **Fichiers de référence** dans un skill (`references/*.md`) : docs volumineuses.

## Opérations batch

L'outil `memory` accepte un tableau `operations` (add/replace/remove) appliqué **atomiquement** — permet de libérer de la place et d'ajouter dans le même appel, même si un ajout seul dépasserait la limite.

## Sauvegarde

Convention utilisateur : `S` = sauvegarde mémoire + skills vers `Emma1208/hermes-skills` via `/root/.hermes/scripts/backup_skills_memory.py` (GITHUB_TOKEN en variable d'environnement).

Conventions associées : `p`/`P` = approuvé, `m` = resync depuis hermes-skills, `Suite` = reprendre là où on était.
