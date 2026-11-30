FROM node:22-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 util-linux ca-certificates \
 && rm -rf /var/lib/apt/lists/*
ENV PYTHONUNBUFFERED=1 \
    NINTENDO_STATE=/data/config \
    NINTENDO_RUNTIME=/run/nintendo-album \
    NINTENDO_NODE=node \
    NINTENDO_NXAPI_JS=/app/node_modules/nxapi/bin/nxapi.js \
    MEDIA_DIR=/data/media \
    PORT=80
WORKDIR /app
COPY package.json ./
RUN npm install --omit=dev --ignore-scripts --no-audit --no-fund
COPY nintendo-admin.py nintendo-core.py set-web-password.py entrypoint.sh ./
RUN useradd --system --uid 1001 --home-dir /var/lib/nintendo-album --no-create-home \
        --shell /usr/sbin/nologin nintendo-album \
 && mkdir -p /data/media /data/config /run/nintendo-album \
 && chown -R nintendo-album:nintendo-album /data /run/nintendo-album \
 && chmod 0755 entrypoint.sh
VOLUME ["/data/media"]
EXPOSE 80
ENTRYPOINT ["./entrypoint.sh"]
