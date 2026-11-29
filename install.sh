#!/bin/sh
set -eu
cd "$(dirname "$0")"
[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }
for x in python3 node npm systemctl; do command -v "$x" >/dev/null; done
id nintendo-album >/dev/null 2>&1 || useradd --system --user-group --home-dir /var/lib/nintendo-album --no-create-home --shell /usr/sbin/nologin nintendo-album
install -d -m 0755 /opt/nintendo-album
install -d -m 0700 -o nintendo-album -g nintendo-album /var/lib/nintendo-album
install -m 0644 nintendo-admin.py nintendo-core.py set-web-password.py /opt/nintendo-album/
printf '%s\n' '{"private":true,"dependencies":{"nxapi":"1.6.1-next.257"}}' > /opt/nintendo-album/package.json
npm install --prefix /opt/nintendo-album --ignore-scripts --omit=dev --no-audit --no-fund
test -e /opt/nintendo-album/node || ln -s "$(command -v node)" /opt/nintendo-album/node
install -m 0644 nintendo-album.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable nintendo-album
systemctl restart nintendo-album
