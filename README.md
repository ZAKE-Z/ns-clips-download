# Nintendo Switch 2 Album NAS

简体中文 · [English](README.en.md)

在 Linux 上浏览和备份 **Switch 2 云相册**中的视频和截图。初代 Switch 没有此云相册，本项目不支持初代 Switch 导入。

功能包括相册预览、状态和筛选、批量下载与重试、视频和截图自动同步、WebDAV 上传及回读校验、校验副本后清理暂存。本地备份直接保存到 `/data/media/<游戏名>/<文件名>`；旧版 `Nintendo Switch 2/<游戏名>/` 会自动迁移。相同内容按 SHA-256 跳过，同名但内容不同时自动加 `_2` 后缀保存。Nintendo API 未提供主机上的原始文件名：文件以游戏名、素材 ID 短哈希和 UTC 截取时间命名，按游戏归档；英文游戏名保留原文件名，含非 ASCII 字符的文件名使用 `NS2_<短哈希>_<UTC时间>.<扩展名>`，避免 SMB/NAS 显示成 8.3 短文件名。

## Docker 部署

> 飞牛 fnOS 用户：在「Docker → 镜像」里用镜像创建容器时，fnOS 会拿镜像路径里的命名空间（`zake-z`）预填容器名称。请把容器名改为 `nsclip`，或直接用仓库里的 `compose.yaml` 部署（已写入 `container_name: nsclip`）。

镜像：`ghcr.io/zake-z/ns-gallery-dl`（由 GitHub Actions 自动构建，amd64）。默认容器名：`nsclip`。宿主机默认端口 **8092** 映射到容器 **8092**。

`compose.yaml` 与镜像预设了 `PORT`、`PROXY`、`TRUSTED_SUBNETS`（`PROXY` 留空即不使用代理）。`/data/media` 为必选映射；`/data/config` 为可选映射，保存数据库、nxapi 会话和凭据（不映射则删除容器后丢失）。默认允许局域网私有地址与本机回环访问（包括 bridge 端口映射），只有额外来源网段才需要填写 `TRUSTED_SUBNETS`。存储设置默认「复制到指定目录」(`/data/media`)；也可切换为 WebDAV。

```yaml
services:
  nsclip:
    image: ghcr.io/zake-z/ns-gallery-dl:latest
    container_name: nsclip
    ports:
      - "8092:8092"
    environment:
      PORT: "8092"          # 容器内监听端口（固定 8092）
      PROXY: ""             # 可选 HTTP 代理，留空为不使用代理
      TRUSTED_SUBNETS: ""   # 可选：额外信任网段
    volumes:
      - ./ns-clips-media:/data/media     # 必选
      # - ./ns-clips-config:/data/config # 可选
    restart: unless-stopped
```

```sh
mkdir -p ns-clips-media
cp .env.example .env
# 编辑 .env：PORT 为宿主机端口（默认 8092）；PROXY 留空即不使用代理
docker compose up -d
# 浏览器打开 http://<宿主机IP>:8092/
```

## 使用

1. 打开管理页，进入 **系统设置 → Nintendo 账号登录**，阅读认证说明并确认。打开任天堂官方登录页，登录后在「选择此人」按钮上复制链接地址，粘贴到管理页提交。链接 10 分钟内有效，仅包含本次授权凭据，不要发到聊天或日志。nxapi 第三方认证服务会接收任天堂签发的身份令牌；后续续期也可能依赖该服务。
2. 在 **存储** 选择备份目标：默认本地目录（`/data/media`），或填写自己的 WebDAV 地址和凭据（优先 HTTPS）。
3. 视频、截图默认开启自动同步，每 5 分钟检查一次。任天堂云相册只保留最近 100 项、最长 30 天。

## 代码来源 / Code provenance

- `nintendo-admin.py` 的管理 UI、图库交互、持久任务队列、WebDAV 校验和本地清理逻辑复用 [ZAKE-Z/ps-clips-download 的 Linux 管理端](https://github.com/ZAKE-Z/ps-clips-download)；已替换登录和素材来源。
- PS5 分叉的上游是 [CallMeTak/playstation-clip-viewer](https://github.com/CallMeTak/playstation-clip-viewer)。本项目不执行或打包上游 Flutter 代码，不调用 Sony 登录、PSN 图库 API 或 PS5 服务。
- `nintendo-core.py` 通过子进程调用独立安装的 [nxapi](https://github.com/samuelthomas2774/nxapi)（AGPL-3.0-or-later）的 `nso auth` 和 `nso album`，本仓库不打包其实现或依赖。Nintendo 未公开面向本工具的相册 API；兼容性随服务变化。
- This is an unofficial tool and is not affiliated with Nintendo or Sony.
