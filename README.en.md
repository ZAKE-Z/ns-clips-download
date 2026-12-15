# Nintendo Switch 2 Album NAS

English · [简体中文](README.md)

Browse and back up your **Nintendo Switch 2 cloud album** (videos and screenshots) on a headless Linux host. The dashboard supports previews, status filters, batch downloads with restart recovery, per-file failure retries, automatic syncing, and SHA-256-verified WebDAV or local-folder backups. The original Switch has no cloud album and is not supported.

Nintendo's API does not expose the console's original filenames: files are named after the game, a short hash of the capture ID, and the UTC capture time, filed directly as `/data/media/<game>/<file>`. ASCII titles keep the readable name; non-ASCII filenames use `NS2_<hash>_<UTC>.<ext>` to avoid SMB/NAS 8.3 short-name mangling. Older `Nintendo Switch 2/<game>/` folders are migrated automatically. Identical files are skipped by SHA-256; same-name files with different content are saved with a `_2` suffix.

## Docker deployment

> fnOS users: when creating a container from the image in Docker → Images, fnOS pre-fills the container name from the image namespace (`zake-z`). Change it to `nsclip` in the container-name field, or deploy with `compose.yaml` (already sets `container_name: nsclip`).

Image: `ghcr.io/zake-z/ns-gallery-dl` (built by GitHub Actions, amd64). Default container name: `nsclip`. Default host port **8092** maps to container port **8092**.

The bundled `compose.yaml` and the image preset `PORT`, `PROXY`, and `TRUSTED_SUBNETS`; leave `PROXY` empty to disable the proxy. `/data/media` is a required mapping. `/data/config` is optional and keeps the database, nxapi session, and credentials; without it, data inside the container is lost when the container is removed. Private LAN and loopback clients are allowed by default, including bridge port mappings; set `TRUSTED_SUBNETS` only for additional source networks. Storage defaults to the local folder (`/data/media`) and can be switched to WebDAV.

```yaml
services:
  nsclip:
    image: ghcr.io/zake-z/ns-gallery-dl:latest
    container_name: nsclip
    ports:
      - "8092:8092"
    environment:
      PORT: "8092"          # container listen port (fixed at 8092)
      PROXY: ""             # optional HTTP proxy; leave empty for direct connection
      TRUSTED_SUBNETS: ""   # optional extra trusted subnets
    volumes:
      - ./ns-clips-media:/data/media     # required
      # - ./ns-clips-config:/data/config # optional
    restart: unless-stopped
```

```sh
mkdir -p ns-clips-media
cp .env.example .env
# edit .env: PORT is the host port (default 8092); PROXY blank = no proxy
docker compose up -d
# open http://<host-ip>:8092/
```

## Daily use

1. Open **System Settings → Nintendo sign-in**, read and accept the authentication note, then open Nintendo's official sign-in page. After signing in, on the "Linking an External Account" page **right-click the "Select this person" button and copy the link address**, paste it into the dashboard, and submit. The link is valid for 10 minutes and carries only this authorization; never post it in chats or logs. The third-party authentication service used by [nxapi](https://github.com/samuelthomas2774/nxapi#coral-client-authentication) receives Nintendo-issued identity tokens containing account identifiers; renewals may also rely on it.
2. In **Storage**, pick the backup destination: the local folder (`/data/media`) by default, or WebDAV with your own credentials (HTTPS recommended). Videos and screenshots sync automatically every 5 minutes once storage is configured. Nintendo keeps only the latest 100 album items for up to 30 days.
3. Click a thumbnail to preview; filter by type or backup status, then select and download. Normal downloads skip previously backed-up items; **Force redownload** restores missing backups without overwriting a conflicting file of the same name.
4. **Task history** shows per-file failure reasons with retry controls; tasks resume after a restart. **Clean staging** deletes staged videos only after verifying the backup copy against SHA-256. Screenshots, cloud files, backup files, and history are never deleted.

## Code provenance

- The management UI, gallery interactions, persistent task queue, WebDAV verification, and local cleanup logic in `nintendo-admin.py` are reused from the [ZAKE-Z/ps-clips-download Linux dashboard](https://github.com/ZAKE-Z/ps-clips-download); sign-in and media sources have been replaced.
- The PS5 fork originates from [CallMeTak/playstation-clip-viewer](https://github.com/CallMeTak/playstation-clip-viewer). This project does not execute or bundle upstream Flutter code and does not call Sony sign-in, the PSN gallery API, or PS5 services.
- `nintendo-core.py` invokes the separately installed [nxapi](https://github.com/samuelthomas2774/nxapi) (AGPL-3.0-or-later) CLI for `nso auth` and `nso album`; this repository does not bundle its implementation or dependencies. Nintendo does not publish an official album API for this tool; compatibility depends on the service.
- This is an unofficial tool and is not affiliated with Nintendo or Sony.
