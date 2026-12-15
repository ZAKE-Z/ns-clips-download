FROM node:22-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 util-linux ca-certificates \
 && rm -rf /var/lib/apt/lists/*
ENV PYTHONUNBUFFERED=1 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PYTHONUTF8=1 \
    CONFIG_DIR=/data/config \
    MEDIA_DIR=/data/media \
    PORT=8092 \
    PROXY= \
    TRUSTED_SUBNETS= \
    NINTENDO_NODE=/usr/local/bin/node \
    NINTENDO_NXAPI_JS=/app/node_modules/nxapi/bin/nxapi.js \
    NINTENDO_RUNTIME=/data/config/runtime
WORKDIR /app
COPY package.json ./
RUN npm install --omit=dev --ignore-scripts --no-audit --no-fund
COPY nintendo-admin.py nintendo-core.py entrypoint.sh ./
RUN useradd --system --uid 1001 --home-dir /var/lib/nintendo-album --no-create-home \
        --shell /usr/sbin/nologin nintendo-album \
 && mkdir -p /data/media /data/config \
 && chown -R nintendo-album:nintendo-album /data \
 && chmod 0755 entrypoint.sh
VOLUME ["/data/media"]
EXPOSE 8092
ENTRYPOINT ["./entrypoint.sh"]
