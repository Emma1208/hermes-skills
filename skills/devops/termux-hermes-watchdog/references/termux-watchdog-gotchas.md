# Termux watchdog gotchas (Hermes-on-Termux)

Pieges verifies en deployant un watchdog pour le `hermes gateway` depuis le chat Hermes
(qui tourne DANS le gateway). Reutilisable pour tout process long-lived sur Termux.

## 1. Lancer un process long-lived depuis le chat Hermes
`terminal()` refuse `nohup ... & disown` / `setsid` inline ("uses shell-level background
wrappers"). Deux options:
- `terminal(background=true)` pour tracer le process via Hermes (recommande pour un daemon).
- En shell reel : `setsid nohup bash /root/hermes-guard/watchdog.sh >/dev/null 2>&1 &`
  (`setsid` cree un nouveau session/process group => survit au gateway et a sa mort).

## 2. pkill/pgrep -f s'auto-matche
`pkill -f "dummy_wd_test"` matche AUSSI la propre commande pkill => se tue (exit -15).
Toujours tuer par PID exact : `kill -9 "$(cat /tmp/wdtest.pid)"`.
Alternative : `pgrep -x <comm>` (nom exact, pas substring) + filtrer le script via `grep -v`.

## 3. BusyBox exec -a echoue
`exec -a NAME sleep infinity` => "applet not found" (BusyBox lit argv[0] pour choisir
l'applet). Pour un leurre de test, utiliser un vrai binaire :
`python3 -c "import time,sys; sys.argv[0]='MARK'; time.sleep(1000)"`.
Ne PAS utiliser d'applet BusyBox (sleep, true, ...) comme leurre de relance.

## 4. Statut du gateway SANS le tuer (depuis le chat)
`hermes gateway status` / `restart` refuses depuis le chat ("cannot restart or stop the
gateway from inside the gateway process" -> SIGTERM tuerait la commande elle-meme).
Verifier la vivacite :
  P=$(python3 -c "import json;print(json.load(open('/root/.hermes/gateway.pid'))['pid'])")
  kill -0 "$P" 2>/dev/null && echo VIT || echo MORT
Lire le PID depuis `gateway.pid` (JSON: {"pid":..., "kind":"hermes-gateway", ...}).

## 5. Injection de token secret sans l'afficher
Ne jamais afficher un token dans le chat (historique = fuite). Injecter via variable
d'env a la commande :
  GITHUB_TOKEN='ghp_xxx' python3 /root/.hermes/scripts/backup_skills_memory.py
Le script lit `os.environ.get("GITHUB_TOKEN")` ; rien n'est ecrit en clair dans un log.
Apres usage, recommander a l'user de regenerer/revoker le token sur GitHub.

## 6. Relance propre du gateway
`hermes gateway run --replace` nettoie toute instance fantome/residuelle et evite
l'erreur "second dispatcher escapes the service". A utiliser dans la boucle du watchdog.
