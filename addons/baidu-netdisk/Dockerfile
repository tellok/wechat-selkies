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
ARG INSTALL_XUNLEI=true
ARG XUNLEI_URL=https://archive.kylinos.cn/kylin/partner/pool/com.xunlei.download_1.0.0.1_amd64.deb
ARG XUNLEI_SHA256=61044a87dbe14efcd3138c6b19fe29cd5b143838f60eeb6bc9aea2e939604726
RUN set -eu; \
    case "$INSTALL_XUNLEI" in \
      true) \
        d=$(mktemp -d); \
        curl -fsSL --retry 3 --connect-timeout 20 --max-time 600 "$XUNLEI_URL" -o "$d/xunlei.deb"; \
        printf '%s  %s\n' "$XUNLEI_SHA256" "$d/xunlei.deb" | sha256sum -c -; \
        install -d "$d/home/.config" "$d/home/Desktop"; \
        printf 'XDG_DESKTOP_DIR="%s"\n' "$d/home/Desktop" > "$d/home/.config/user-dirs.dirs"; \
        HOME="$d/home" DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "$d/xunlei.deb"; \
        test -x /opt/apps/com.xunlei.download/files/start.sh; \
        test ! -e /com.xunlei.download.desktop; \
        rm -rf "$d" ;; \
      false) ;; \
      *) echo 'INSTALL_XUNLEI must be true or false' >&2; exit 1 ;; \
    esac
# Baidu's native GTK chooser aborts when Resolute Pixbuf's Glycin can’t
# mount its nested sandbox with the unmodified container security profile.
# Extract a supported Noble package into an app-private directory; nothing
# replaces the system library and neither Chrome's nor Docker's sandbox changes.
ARG BAIDU_PIXBUF_URL=https://security.ubuntu.com/ubuntu/pool/main/g/gdk-pixbuf/libgdk-pixbuf-2.0-0_2.42.10+dfsg-3ubuntu3.3_amd64.deb
ARG BAIDU_PIXBUF_SHA256=de84e0d777d9c9e39148d8491338e6b8c62bc2d066867266b1643a7a725a86ba
COPY compat/baidunetdisk /usr/local/bin/baidunetdisk
COPY compat/install-pixbuf.sh /usr/local/libexec/install-baidu-pixbuf
RUN set -eu; \
    d=$(mktemp -d); \
    curl -fsSL --retry 3 --connect-timeout 20 --max-time 120 "$BAIDU_PIXBUF_URL" -o "$d/pixbuf.deb"; \
    printf '%s  %s\n' "$BAIDU_PIXBUF_SHA256" "$d/pixbuf.deb" | sha256sum -c -; \
    dpkg-deb -x "$d/pixbuf.deb" "$d/pkg"; \
    /usr/local/libexec/install-baidu-pixbuf "$d/pkg"; \
    sed -i 's|^Exec=.*|Exec=/usr/local/bin/baidunetdisk %U|' /usr/share/applications/baidunetdisk.desktop; \
    update-desktop-database /usr/share/applications; \
    rm -rf "$d" /usr/local/libexec/install-baidu-pixbuf

LABEL org.opencontainers.image.source="https://github.com/tellok/wechat-selkies"

RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends xrdp x11vnc && \
    rm -f /etc/ssl/certs/ssl-cert-snakeoil.pem /etc/ssl/private/ssl-cert-snakeoil.key && \
    rm -rf /var/lib/apt/lists/*
COPY container/set-web-auth.py /tmp/set-web-auth.py
RUN python3 /tmp/set-web-auth.py && rm /tmp/set-web-auth.py && bash -n /wechat-container-start
COPY rdp/entrypoint.sh /usr/local/sbin/selkies-rdp-entrypoint
RUN chmod 0755 /usr/local/sbin/selkies-rdp-entrypoint
EXPOSE 3389
ENTRYPOINT ["/usr/local/sbin/selkies-rdp-entrypoint"]
