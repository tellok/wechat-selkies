# 百度网盘桌面扩展（AMD64）

在上游 WeChat Selkies 镜像上安装百度网盘和浏览器，不改上游的 Dockerfile、CI 或默认分支。所需安装包在构建时从厂商下载并校验 SHA-256，不随仓库分发。本目录不保存账号、部署地址或用户数据。

## 新部署或冒烟测试

在本目录运行 `sh fetch-seccomp.sh`，下载并校验 [Playwright 的 Docker seccomp 配置](https://playwright.dev/docs/docker)，让 Chrome 可以启用自身沙箱。不要换成 `seccomp=unconfined` 或给 Chrome 加 `--no-sandbox`。

在本目录创建仅自己可读的 `.env` 设置 `PASSWORD`，按需设置 `PUID`、`PGID`、`CONFIG_DIR`、`INBOX_DIR` 和 `BACKUP_DIR`。确保三个宿主目录存在并可由所选 UID/GID 使用。运行 `docker compose up -d --build`，访问 `https://localhost:3301`。示例默认只监听本机；内网部署请显式设置 `SELKIES_BIND_IP`，保留桌面认证。首次访问可能需要信任部署自己的 HTTPS 证书。

打开桌面里的 Chrome，访问分享页，点下载并确认打开百度网盘。可在应用内选 `/mnt/inbox` 或 `/mnt/backup` 保存。若桌面尚未关联下载协议，用桌面用户执行：

```sh
xdg-mime default baidunetdisk.desktop x-scheme-handler/baiduyunguanjia
```

现有部署请保留原 Compose 和数据卷；不需要在容器内运行 SSH。不要让两个容器同时使用同一个 `/config`。

## 合并上游与升级

fork 的 `master` 保持跟随上游；扩展放在 `addons/baidu-netdisk` 分支下的独立目录。把上游更新合入该分支后，若要升级运行镜像，还要更新扩展 Dockerfile 的 `WECHAT_BASE` 到对应上游发布镜像的 digest。更新百度或 Chrome 时同步修改 URL 与 SHA-256。先用独立临时卷测试微信容器健康、浏览器启动、`baiduyunguanjia://` 唤起及下载目录写入，再替换现有实例。
