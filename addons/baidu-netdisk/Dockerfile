# syntax=docker/dockerfile:1
ARG WECHAT_BASE=ghcr.io/nickrunning/wechat-selkies@sha256:073d9cb47641b6b45b1729f5b6524cf3d821ffadeac816df35c52e02d6e6ebdc
FROM ${WECHAT_BASE}
USER 0
ARG TARGETARCH
ARG BAIDU_URL=https://pkg-ant.baidu.com/issue/netdisk/LinuxGuanjia/8.9.7/baidunetdisk_8.9.7_amd64.deb
ARG BAIDU_SHA256=6c0a5df4fe90f7f1aa5e07e9a7044e3e4d1b6ccaa7beabdc1f7f9cc25fa3b31c
ARG CHROME_URL=https://dl.google.com/linux/chrome/deb/pool/main/g/google-chrome-stable/google-chrome-stable_158.0.8127.88-1_amd64.deb
ARG CHROME_SHA256=a656b2db00a8cb7f13a1d754f6aad91f84014906452c6dfb7f3ead93035da03b
RUN set -eu; \
    test "$TARGETARCH" = amd64 || { echo 'This extension requires linux/amd64.' >&2; exit 1; }; \
    d=$(mktemp -d); \
    curl -fsSL --retry 3 --connect-timeout 20 --max-time 600 "$BAIDU_URL" -o "$d/baidu.deb"; \
    curl -fsSL --retry 3 --connect-timeout 20 --max-time 600 "$CHROME_URL" -o "$d/chrome.deb"; \
    printf '%s  %s\n' "$BAIDU_SHA256" "$d/baidu.deb" "$CHROME_SHA256" "$d/chrome.deb" | sha256sum -c -; \
    apt-get update; \
    DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "$d/baidu.deb" "$d/chrome.deb" desktop-file-utils; \
    sed -i 's|^Exec=.*|Exec=/opt/baidunetdisk/baidunetdisk %U|' /usr/share/applications/baidunetdisk.desktop; \
    update-desktop-database /usr/share/applications; \
    rm -rf "$d" /var/lib/apt/lists/*
LABEL org.opencontainers.image.source="https://github.com/tellok/wechat-selkies"
