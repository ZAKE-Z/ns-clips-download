#!/bin/sh
set -eu
mkdir -p /data/media /data/config /run/nintendo-album
if [ "$(id -u)" = "0" ]; then
    chown -R nintendo-album:nintendo-album /data /run/nintendo-album 2>/dev/null || true
    if command -v setpriv >/dev/null 2>&1; then
        exec setpriv --reuid=nintendo-album --regid=nintendo-album --clear-groups \
            python3 /app/nintendo-admin.py
    fi
fi
exec python3 /app/nintendo-admin.py
