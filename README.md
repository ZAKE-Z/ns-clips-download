# Nintendo Switch 2 Album NAS

简体中文 · [English](README.en.md)

在 Debian 上浏览和备份 **Switch 2 云相册**中的视频和截图。初代 Switch 没有此云相册，本项目不支持初代 Switch 导入。

功能包括相册预览、状态和筛选、批量下载与重试、视频和截图自动同步、WebDAV 上传及回读校验、校验副本后清理本地视频。Nintendo API 未提供主机上的原始文件名：文件以游戏名、素材 ID 短哈希和 UTC 截取时间命名，按游戏归档。

## Quick start / 使用

1. 需要 Debian 13、Python 3、systemd、Node.js 22+ 和 npm。执行 `sudo sh install.sh`。如果需要代理，在 `/etc/nintendo-album.env` 配置 `NINTENDO_PROXY=http://proxy.example:3128`，然后重启服务。
2. 默认不开放 LAN 端口。用能访问服务 Unix socket 的受信任 SSH 账号（例如服务器管理员）建立安全隧道：`ssh -N -L 127.0.0.1:18766:/run/nintendo-album/admin.sock YOUR_ADMIN@YOUR_SERVER`。浏览器打开 `http://127.0.0.1:18766/`。若 SSH 用户不是 root，请由管理员显式授予该用户套接字访问权限，不要把套接字设为全员可写。
3. 到 **系统设置 → Nintendo 账号登录**，阅读认证说明并确认。打开任天堂官方登录页，复制「选择此人」的授权回调链接到管理页。不要把链接贴到聊天或日志。nxapi 第三方认证服务会接收任天堂签发的身份令牌；后续续期也可能依赖该服务。
4. 在 **WebDAV 存储**填写自己的目标目录和凭据。视频、截图默认开启自动同步。任天堂云相册只保留最近 100 项、最长 30 天。

要启用 LAN HTTPS，请准备你自己的证书和私钥 `/var/lib/nintendo-album/lan-tls.crt`、`lan-tls.key`，仅允许运行用户读取私钥，再执行 `# (optional) dashboard password tool was removed with the script deployment` 和 `sudo systemctl restart nintendo-album`。LAN HTTPS 仅接受私有直连 IPv4 网段。不要对公网做端口映射。`/var/lib/nintendo-album/` 包含 nxapi 私有会话文件、归档数据库及加密 WebDAV 凭据，应限制访问，禁止提交到仓库。

## 代码来源 / Code provenance

- `nintendo-admin.py` 的管理 UI、图库交互、持久任务队列、WebDAV 校验和本地清理逻辑复用 [ZAKE-Z/ps5-clip-download 的 Linux 管理端](https://github.com/ZAKE-Z/ps5-clip-download/tree/master/linux-headless)；已替换登录和素材来源。
- PS5 分叉的上游是 [CallMeTak/playstation-clip-viewer](https://github.com/CallMeTak/playstation-clip-viewer)。**本项目不执行或打包上游 Flutter 代码，不调用 Sony 登录、PSN 图库 API 或 PS5 服务。** PS5 上游的 PSN 适配逻辑没有移植。
- `nintendo-core.py` 通过子进程调用独立安装的 [nxapi](https://github.com/samuelthomas2774/nxapi)（AGPL-3.0-or-later）的 `nso auth` 和 `nso album`，本仓库不打包其实现或依赖。Nintendo 未公开面向本工具的相册 API；兼容性随服务变化。
- This is an unofficial tool and is not affiliated with Nintendo or Sony.

## Docker 部署

镜像：`ghcr.io/zake-z/ns2-clip-download`（由 GitHub Actions 自动构建，amd64）。`compose.yaml` 已预设 `PORT=8092`（host 网络直接监听宿主机 8092 端口）。`/data/media` 为必选映射；`/data/config` 保存数据库、nxapi 会话和凭据。代理用 `NINTENDO_PROXY` 环境变量。部署参数（端口、代理、信任网段）已在 `.env.example` 预留；复制为 `.env` 后只改数值。存储设置默认「复制到指定目录」(`/data/media`)；也可切换为 WebDAV。

```sh
mkdir -p switch2-media switch2-config
cp .env.example .env      # 所有部署参数都预留在这里
# 编辑 .env：通常只需修改 PORT 的数字
docker compose up -d
# 浏览器打开 http://<宿主机IP>:8092/
```
