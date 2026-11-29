# Shared Wayland desktop (Intel VA-API)

The default `shared-wayland` Dockerfile target has one persistent Sway
desktop for Selkies HTTPS and Microsoft Windows App RDP. It requires an Intel
`/dev/dri/renderD128` H.264 encode device and one RDP client at a time. The
RDP listener requires PAM credentials over TLS; use the existing read-only
`rdp-secret/{password.sha512,cert.pem,key.pem}` mount. No credentials belong
in this repository, its build args, or the image. Use a strong password.

- The shared desktop has a bottom panel. Click **应用** (or press Super+D)
  to open the app menu and click a task button to switch to that window.
- Web CSS cursor rendering defaults to off. Viewers can still change the
  cursor mode in Screen Settings. Set `SELKIES_USE_BROWSER_CURSORS=true`
  to override the image default.
- With no RDP session, the browser drives the real desktop size.
- Once the authenticated RDP session opens, its requested size controls the
  desktop. Browser resizes cannot override it.
- During RDP resize the web streamer briefly restarts at the new dimensions;
  reload the page if it does not reconnect. Open apps and the RDP session
  stay in the same desktop. On RDP disconnect the browser can resize again.
- RDP requires AVC H.264 with the Intel VA-API backend. It does not send a
  software stream if hardware or a compatible client is unavailable. The web
  stream also selects H.264 with GPU available; clients choose their decoder.
- Build and deploy the one image from a fork commit. There are no separate
  runtime scripts to copy to the host. The previous `legacy-vnc` target is
  available only as a rollback option and does **not** meet these requirements.

```sh
rev=$(git rev-parse HEAD)
git archive "${rev}:addons/baidu-netdisk" |
  docker build --platform linux/amd64 --build-arg SOURCE_REVISION="$rev" \
    -t "local/wechat-selkies-desktop:$rev" -
```

Set the existing deployment's image to this tag, keep its persistent mounts,
port binding and credentials, and include the render device above. The
`org.opencontainers.image.revision` label records the source commit; pin the
result by image digest where your deployment accepts one. This image is built
for personal single-server use; Lamco's upstream BSL and its limitations are
retained. Do not publish the modified image to third parties without reviewing
permission. The separate `legacy-vnc` target follows the historical notes below.

# 百度网盘桌面扩展（AMD64）

在上游 WeChat Selkies 镜像上安装百度网盘、Chrome、迅雷（默认启用）和同屏 RDP，扩展独立维护，不改上游的 Dockerfile 或 CI。所需安装包在构建时从厂商下载并校验 SHA-256，不随仓库分发。本目录不保存账号、部署地址或用户数据。

## 新部署或冒烟测试

迅雷 `1.0.0.1` 从银河麒麟官方仓库下载并校验 SHA-256。已在 Ubuntu 26.04/amd64 验证安装、启动和普通 HTTP 文件下载；不支持浏览器唤起，未验证账号或会员功能。不需要迅雷时，可在 `.env` 设 `INSTALL_XUNLEI=false` 后重建。Firefox、GNOME Web 和 PikPak 不随这个镜像安装。

在本目录运行 `sh fetch-seccomp.sh`，下载并校验 [Playwright 的 Docker seccomp 配置](https://playwright.dev/docs/docker)，让 Chrome 可以启用自身沙箱。不要换成 `seccomp=unconfined` 或给 Chrome 加 `--no-sandbox`。

在本目录创建仅自己可读的 `.env` 设置 `PASSWORD`，按需设置 `PUID`、`PGID`、`CONFIG_DIR`、`INBOX_DIR` 和 `BACKUP_DIR`。确保三个宿主目录存在并可由所选 UID/GID 使用。运行 `docker compose up -d --build`，访问 `https://localhost:3301`。示例默认只监听本机；内网部署请显式设置 `SELKIES_BIND_IP`，保留桌面认证。首次访问可能需要信任部署自己的 HTTPS 证书。

打开桌面里的 Chrome，访问分享页，点下载并确认打开百度网盘。可在应用内选 `/mnt/inbox` 或 `/mnt/backup` 保存。若桌面尚未关联下载协议，用桌面用户执行：

```sh
xdg-mime default baidunetdisk.desktop x-scheme-handler/baiduyunguanjia
```

现有部署请保留原 Compose 和数据卷；不需要在容器内运行 SSH。不要让两个容器同时使用同一个 `/config`。

## 合并上游与升级

本 fork 在默认分支 `master` 维护扩展。可用 `git fetch upstream` 后运行 `git merge upstream/master`，把上游历史合入并在本地处理冲突；不要重置或强推本分支。合并后，若要升级运行镜像，还要更新扩展 Dockerfile 的 `WECHAT_BASE` 到对应上游发布镜像的 digest。更新百度、Chrome 或迅雷时同步修改 URL 与 SHA-256。先用独立临时卷测试微信容器健康、浏览器启动、`baiduyunguanjia://` 唤起及下载目录写入，再替换现有实例。

## 用微软 Windows App 接入同一个桌面

RDP 通过 xrdp 转发到只监听容器回环地址的 x11vnc。它复用 Selkies 的 X11 会话，不会另开一个 Linux 桌面。网页版仍可连接。RDP 默认只绑定宿主机回环地址；需要手机直连时，仅设置为受信内网或 VPN 的地址，不对公网转发。VNC 端口不要发布。

RDP 软件和同屏配置已内置，不用第二个镜像或覆盖配置。创建仅管理员可读的 `rdp-secret/`（权限 0700），准备：

- `password.sha512`：用 `openssl passwd -6` 交互式生成独立密码的 SHA-512 crypt 哈希；只保存哈希，不要把明文放入 Compose。
- `cert.pem` 和 `key.pem`：RDP 的 TLS 证书和私钥，证书 SAN 应当与连接地址匹配。可用受设备信任的 CA；自签名证书应先核对其 SHA-256 指纹。

同一条 `docker compose up -d --build` 就能启动网页和 RDP。默认 `ENABLE_RDP=auto`，三个文件齐全才启动 RDP；没挂这些文件时仍可用网页版。设 `ENABLE_RDP=false` 可明确关闭，设为 `true` 则要求启动时提供这些文件。Windows App 添加远程电脑后，使用独立用户 `selkies-rdp` 登录，可用 `RDP_USERNAME` 自定义。账号名不能与镜像已有账号重名。RDP 账户不提供 shell，且不共用网页密码。更换密码哈希或证书后重启此服务。此方案共享窗口和键鼠，不承诺音频、磁盘重定向或剪贴板与网页版相同。

### Baidu download-directory picker

The pinned Ubuntu 26.04 base uses sandboxed Glycin for GTK icons. Nested
Bubblewrap mounts fail with this image's container profile, making Baidu's
Electron 22 GTK directory chooser abort while loading icons. The Baidu
desktop and protocol launcher use an app-private, checksum-pinned Ubuntu
24.04 Pixbuf and SVG loader instead. The image does not downgrade the system
GTK libraries, change Docker seccomp, or change Chrome's sandbox.

Use the Baidu menu entry or run /usr/local/bin/baidunetdisk (launching the
binary directly from /opt/baidunetdisk bypasses the compatibility wrapper).
When updating the Noble security build, update the package URL and SHA256
together from the official Ubuntu package index. Keep the private workaround
only while the affected Baidu/base combination still needs it.

Baidu's desktop and protocol launcher uses the `UMASK` container
environment option (three octal digits with optional leading zero, default `0007`; invalid values
fall back to `0007`). In Compose set `UMASK` in `.env` before recreating
the container. This mask applies to Baidu only.
When requested with mode `0777` for directories or `0666` for files,
Baidu downloads get permissions `0770` or `0660` with the default mask,
using the existing `PUID`/`PGID`. A file Baidu explicitly creates as
`0600` stays `0600`: umask can remove permission bits, not add them. Executable
bits requested by the app are retained for the owner and group. Filesystem
default ACLs and any explicit modes set by Baidu still apply; this does not
chmod existing files or affect other desktop apps.
