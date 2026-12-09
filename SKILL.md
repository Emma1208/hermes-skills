---
name: django-framework-analysis
description: Analyse et débogage d'applications Django.
version: 0.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [django, python, web]
    related_skills: [rea-reverse-engineering]
---

# Analyse Django

## When to Use

- "Analyse cette application Django".
- "Débogue ce projet Django".
- "Trouve la faille dans ce code Django".
- "Optimise les performances Django".

---

### Cibler le problème

1. **Identifie le type** : erreur serveur, lenteur, faille de sécurité, configuration erronée.
2. **Localise le module** : app, view, modèle, URL, template.
3. **Vérifie la configuration** : settings.py, urls.py, wsgi/asgi.

### Problèmes courants

| Symptôme | Cause probable | Investigation |
| --- | --- | --- |
| Erreur 500 | Exception non attrapée | Traceback Django, settings DEBUG=True |
| Lenteur | Requêtes N+1, queries non optimisées | `django-debug-toolbar`, `q` sur queryset |
| Faille XSS | `mark_safe` sans escaping | Passer par `escape()` ou templates auto |
| Problème de migration | Somme de contrôle DB en conflit | `showmigrations`, `makemigrations` |
| Erreur de sécurité | SECRET_KEY exposé, DEBUG en prod | Rotation des clés, environnement |

### Méthode de travail

1. Activer le mode debug : `python manage.py runserver --noreload`
2. Capturer le traceback complet
3. Identifier l'app et la view en cause
4. Vérifier les querysets et les relations DB
5. Tester les entrées utilisateur en isolement
6. Consulter la docs Django pour le pattern concerné

### Outils utiles

- `django-debug-toolbar` : affichage des queries, temps de rendu
- `python manage.py check` : validation de la configuration
- `python manage.py shell` : test interactif du code
- `loguru` ou Django logging personnalisé
- `sentry` : capture d'erreurs en production

### Format de réponse

Réponds en français, commence par la cause identifiée, donne les étapes de dépannage, termine par ce qui n'a pas pu être vérifié ou qui nécessite un contexte supplémentaire.

## Erreurs fréquentes

- **`django.core.exceptions.SuspiciousOperation`** : middleware de sécurité déclenché, souvent lié à des entrées utilisateur malformées.
- **`OperationalError`** : problème de connexion DB, verrouillage ou migration en cours.
- **`ImportError`** : module manquant dans l'environnement virtuel ou version incompatibile.
- **`TemplateSyntaxError`** : erreur de syntaxe dans un template `.html`, souvent un `{` ou `{%` manquant.

## Sources

Documentation officielle : docs.djangoproject.com, Django REST framework, packages Django sur PyPI. Pour les analyses de sécurité, CERT-FR et OWASP Top 10 pour les applications web.
