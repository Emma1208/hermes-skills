#!/bin/bash
# Configure .emk local : dnsmasq + /etc/hosts du PRoot (CLI uniquement).
set -e
CONF=/etc/dnsmasq.d/emk.conf
mkdir -p /etc/dnsmasq.d
printf 'address=/.emk/127.0.0.1\nlisten-address=127.0.0.1\nport=5353\n' > "$CONF"

# /etc/hosts PRoot (pour curl/wget dans le conteneur — PAS Chrome Android)
for h in gestion.emk compta.emk cv.emk; do
  grep -q " $h\$" /etc/hosts || echo "127.0.0.1 $h" >> /etc/hosts
done

# arreter une instance precedente
pkill -f 'dnsmasq.*emk.conf' 2>/dev/null || true
sleep 1
dnsmasq --conf-file="$CONF" --no-daemon > /tmp/emk-dnsmasq.log 2>&1 &
echo "dnsmasq demarre ($!)"
echo "test: dig @127.0.0.1 gestion.emk"
