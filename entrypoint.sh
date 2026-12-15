#!/bin/sh
set -eu
mkdir -p /data/media /data/config
if [ "$(id -u)" = "0" ]; then
    chown -R nintendo-album:nintendo-album /data 2>/dev/null || true
    if command -v setpriv >/dev/null 2>&1 \
        && setpriv --reuid=nintendo-album --regid=nintendo-album --clear-groups test -w /data/media \
        && setpriv --reuid=nintendo-album --regid=nintendo-album --clear-groups test -w /data/config; then
        exec setpriv --reuid=nintendo-album --regid=nintendo-album --clear-groups \
            python3 /app/nintendo-admin.py
    fi
    echo "nintendo-album: /data is not writable by uid nintendo-album; running as root" >&2
fi
exec python3 /app/nintendo-admin.py
