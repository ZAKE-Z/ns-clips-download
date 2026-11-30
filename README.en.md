# Nintendo Switch 2 Album NAS

English · [简体中文](README.md)

Browse and back up your **Nintendo Switch 2 cloud album** (videos and screenshots) on a headless Debian host. The dashboard supports previews, status filters, batch downloads with restart recovery, per-file failure retries, automatic syncing, and SHA-256-verified WebDAV or local-folder backups. The original Switch has no cloud album and is not supported.

Nintendo's API does not expose the console's original filenames: files are named after the game, a short hash of the capture ID, and the UTC capture time, filed by game folder.

## Quick start

1. Requires Debian 13, Python 3, systemd, Node.js 22+, and npm. Run `sudo sh install.sh`. If a proxy is needed, set `NINTENDO_PROXY` in `/etc/nintendo-album.env` and restart the service.
2. The service uses host networking by default and opens no extra ports. Reach it through a trusted SSH account's tunnel: `ssh -N -L 127.0.0.1:18766:/run/nintendo-album/admin.sock YOUR_ADMIN@YOUR_SERVER`, then open `http://127.0.0.1:18766/`. If that user is not root, an administrator must explicitly grant socket access; never make the socket world-writable.
3. Open **System Settings → Nintendo sign-in**, read and accept the authentication note, then open Nintendo's official sign-in page. After signing in, on the "Linking an External Account" page **right-click the "Select this person" button and copy the link address**, paste it into the dashboard, and submit. The link is valid for 10 minutes and carries only this authorization; never post it in chats or logs. The third-party authentication service used by [nxapi](https://github.com/samuelthomas2774/nxapi#coral-client-authentication) receives Nintendo-issued identity tokens containing account identifiers; renewals may also rely on it.
4. In **Storage**, pick the backup destination: the local folder (`/data/media`) by default, or WebDAV with your own credentials (HTTPS recommended). Videos and screenshots sync automatically every 5 minutes once storage is configured. Nintendo keeps only the latest 100 album items for up to 30 days.

## Docker deployment

Image: `ghcr.io/zake-z/ns2-clip-download` (built by GitHub Actions, amd64). The bundled `compose.yaml` presets `PORT=8092` (host networking listens directly on host port 8092). For bridge port mapping, comment out `network_mode`, enable `ports: ["8092:80"]`, and set `TRUSTED_SUBNETS` (for example `172.16.0.0/12`; with bridge, all forwarded clients share the docker gateway IP, so subnet gating applies to the docker network rather than individual clients). `/data/media` is a required mapping. Deployment parameters (port, proxy, trusted subnets) are pre-declared in `.env.example`; copy it to `.env` and edit values only.  `/data/config` keeps the database, nxapi session, and credentials.

```sh
mkdir -p switch2-media switch2-config
cp .env.example .env      # every deployment knob is pre-declared here
# edit .env: PORT is the only value you normally change
docker compose up -d
# open http://<host-ip>:8092/
```

## Daily use

- Click a thumbnail to preview (images and playable videos); filter by type or backup status, then select and download. Normal downloads skip previously backed-up items; **Force redownload** restores missing backups without overwriting a conflicting file of the same name.
- **Task history** shows per-file failure reasons with retry controls; tasks resume after a restart, and complete staged files go straight to upload. Clearing failure history keeps retryable entries and never deletes media.
- **Clean staging** deletes staged videos only after verifying the backup copy against the original SHA-256. Screenshots, cloud files, backup files, and history are never deleted.
- Captures marked by Nintendo as upload failures cannot be downloaded; re-upload them from the console.

## Optional LAN HTTPS

Prepare your own certificate and key at `/var/lib/nintendo-album/lan-tls.crt` and `lan-tls.key` (private key readable only by the service user), run `sudo python3 /opt/nintendo-album/set-web-password.py`, and restart the service. LAN HTTPS accepts only private, directly connected IPv4 subnets (plus `TRUSTED_SUBNETS` if configured). Never port-forward to the public internet. `/var/lib/nintendo-album/` holds the nxapi private session, the archive database, and encrypted credentials; keep it private and never commit it.

## Code provenance

- The admin UI, gallery interaction, persistent task queue, WebDAV verification, and local cleanup in `nintendo-admin.py` are adapted from [ZAKE-Z/playstation-clip-viewer](https://github.com/ZAKE-Z/playstation-clip-viewer/tree/master/linux-headless) (the Linux edition of a fork of PlayStation Clip Viewer). Sign-in and media sources were replaced.
- `nintendo-core.py` shells out to a separately installed [nxapi](https://github.com/samuelthomas2774/nxapi) CLI (AGPL-3.0-or-later) for `nso auth` and `nso album`; this repository ships neither its implementation nor dependencies. Nintendo does not publish an album API for third-party tools; compatibility may change.
- This fork's upstream is [CallMeTak/playstation-clip-viewer](https://github.com/CallMeTak/playstation-clip-viewer). **This project does not execute or bundle the upstream Flutter code and does not call Sony login, the PSN gallery API, or any PS5 service.**
- Unofficial tool; not affiliated with Nintendo or Sony.
