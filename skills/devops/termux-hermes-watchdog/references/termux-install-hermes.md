# Installer Hermes Agent sur Termux (Android)

Pièges rencontrés en installant Hermes v0.15.2 sur Termux (Python 3.14.6, Android).
Le blocage principal : `psutil` ne supporte pas Android nativement et échoue à
compiler depuis les sources pip.

## Le problème

```
pip install hermes-agent
→ Collecting psutil==7.2.2
→ Installing build dependencies ... done
→ Getting requirements to build wheel ... error
→ platform android is not supported
```

Même avec `pkg install python-psutil` (qui installe psutil côté système), pip
réessaie de compiler depuis les sources et échoue à nouveau.

## La solution (3 étapes)

### 1. Installer psutil via le gestionnaire de paquets Termux

```bash
pkg install -y python-psutil
```

Cela installe psutil dans `/data/data/com.termux/files/usr/lib/python3.14/site-packages`.
Vérifier : `python3.14 -c "import psutil; print(psutil.__version__)"`.

### 2. Installer hermes-agent SANS résoudre les dépendances

```bash
pip install --no-deps hermes-agent
```

Le `--no-deps` empêche pip de re-compiler psutil depuis les sources. Les autres
dépendances (pydantic-core, pyyaml, jiter, cryptography, ruamel.yaml.clib) se
compilent en roues Android automatiquement (prend plusieurs minutes — laisser
tourner, ne pas kill).

### 3. Créer le binaire `hermes` manuellement

L'installation `--no-deps` ne crée pas le symlink `/usr/local/bin/hermes`. Le créer :

```bash
cat > /data/data/com.termux/files/usr/bin/hermes << 'EOF'
#!/usr/bin/env python3.14
import sys
sys.path.insert(0, '/data/data/com.termux/files/usr/lib/python3.14/site-packages')
from hermes_cli.main import main
if __name__ == '__main__':
    main()
EOF
chmod +x /data/data/com.termux/files/usr/bin/hermes
```

Vérifier : `hermes --version` → doit afficher la version.

## Configurer le gateway Telegram

`hermes config set gateway.platforms.telegram.bot_token TOKEN` échoue si le token
contient des caractères spégués (`:`, `/`) — pip lève `ValueError: Invalid
environment variable name: 'GATEWAY.PLATFORMS.TELEGRAM.BOT_TOKEN'`.

**Contourner en écrivant directement dans config.yaml :**

```python
python3.14 << 'PYEOF'
import yaml
with open('/data/data/com.termux/files/home/.hermes/config.yaml', 'r') as f:
    config = yaml.safe_load(f) or {}
config['gateway'] = {
    'platforms': {
        'telegram': {
            'bot_token': 'TON_TOKEN_ICI',
            'enabled': True
        }
    }
}
with open('/data/data/com.termux/files/home/.hermes/config.yaml', 'w') as f:
    yaml.dump(config, f, default_flow_style=False)
print('OK')
PYEOF
```

Vérifier : `cat ~/.hermes/config.yaml` → `gateway.platforms.telegram.bot_token`
doit apparaître en clair.

**Modèle par défaut :**
```bash
hermes config set model.default meituan/longcat-2.0:free
```

**Démarrer le gateway en arrière-plan :**
```bash
nohup hermes gateway run > /data/data/com.termux/files/home/.hermes/logs/gateway.log 2>&1 &
```

## Notes

- La compilation des roues (pydantic-core, jiter, cryptography) est TRÈS lente
  sur Android (plusieurs minutes chacun). Ne pas interrompre — laisser pip finir.
- Si la connexion SSH coupe pendant la compilation, relancer
  `pip install --no-deps hermes-agent` — pip reprend depuis le cache des roues déjà
  compilées.
- `python` n'existe pas sur Termux récent → utiliser `python3.14`.
- Le chemin site-packages Termux :
  `/data/data/com.termux/files/usr/lib/python3.14/site-packages`
