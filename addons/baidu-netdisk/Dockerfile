# syntax=docker/dockerfile:1
ARG LAMCO_BUILD_BASE=rust:1.94-trixie
ARG WECHAT_BASE=ghcr.io/nickrunning/wechat-selkies@sha256:073d9cb47641b6b45b1729f5b6524cf3d821ffadeac816df35c52e02d6e6ebdc
FROM ${WECHAT_BASE} AS apps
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

COPY container/set-web-auth.py /tmp/set-web-auth.py
RUN python3 /tmp/set-web-auth.py && rm /tmp/set-web-auth.py && bash -n /wechat-container-start

FROM apps AS legacy-vnc
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends xrdp x11vnc && \
    rm -f /etc/ssl/certs/ssl-cert-snakeoil.pem /etc/ssl/private/ssl-cert-snakeoil.key && \
    rm -rf /var/lib/apt/lists/*
COPY rdp/entrypoint.sh /usr/local/sbin/selkies-rdp-entrypoint
RUN chmod 0755 /usr/local/sbin/selkies-rdp-entrypoint
EXPOSE 3389
ENTRYPOINT ["/usr/local/sbin/selkies-rdp-entrypoint"]

FROM ${LAMCO_BUILD_BASE} AS lamco-build
ARG LAMCO_REV=2ca842213437b58af6202ed92bdc87526986d8a0
ARG BUILD_JOBS=3
RUN apt-get update && apt-get install -y --no-install-recommends clang libclang-dev cmake \
    libdbus-1-dev libfuse3-dev libpam0g-dev libpipewire-0.3-dev libspa-0.2-dev libssl-dev libva-dev \
    libwayland-dev libxkbcommon-dev libopus-dev libudev-dev libcrypt-dev nasm pkgconf python3 && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /source
RUN git init -q && git fetch --depth 1 https://github.com/lamco-admin/lamco-rdp-server.git "$LAMCO_REV" && \
    git checkout --detach FETCH_HEAD && test "$(git rev-parse HEAD)" = "$LAMCO_REV" && \
    mkdir -p licenses && \
    curl -fsSL https://www.openh264.org/BINARY_LICENSE.txt -o licenses/OpenH264-BINARY_LICENSE.txt && \
    echo 'bd9f363c5ea11ef723d0304cddacb5273c43c0e1194097c7a045d05273635418  licenses/OpenH264-BINARY_LICENSE.txt' | sha256sum -c -
COPY wayland/lamco.patch wayland/pam-verify.c wayland/make-config.py /build/
ENV CARGO_NET_GIT_FETCH_WITH_CLI=true CARGO_PROFILE_RELEASE_LTO=false CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16
RUN --mount=type=cache,id=selkies-lamco-cargo-registry,target=/usr/local/cargo/registry,sharing=locked \
    --mount=type=cache,id=selkies-lamco-cargo-git,target=/usr/local/cargo/git,sharing=locked \
    --mount=type=cache,id=selkies-lamco-target,target=/source/target,sharing=locked \
    git apply /build/lamco.patch && git diff --check && \
    cargo build --release --locked -j "$BUILD_JOBS" --no-default-features \
      --features pam-auth,h264,wayland,wl-clipboard,portal-generic,libei,opus-libopus,vaapi,vsock,websocket \
      --bin lamco-rdp-server && \
    cc -O2 -Wall -Wextra -Werror -fstack-protector-strong -D_FORTIFY_SOURCE=2 \
      -Wl,-z,relro,-z,now /build/pam-verify.c -lcrypt -o /build/selkies-shared-pam && \
    python3 /build/make-config.py example-config.toml /build/lamco.toml && \
    install -s -m 0755 target/release/lamco-rdp-server /build/lamco-rdp-server

FROM apps AS shared-wayland-deps
RUN apt-get update && apt-get install -y --no-install-recommends sway swaybg fuzzel foot xwayland \
    libfuse3-4 libpam0g libcrypt1 libva-drm2 libpipewire-0.3-0t64 libxkbcommon0 \
    intel-media-va-driver-non-free vainfo && rm -rf /var/lib/apt/lists/*
FROM shared-wayland-deps AS shared-wayland
RUN apt-get update && apt-get install -y --no-install-recommends waybar hicolor-icon-theme && \
    rm -rf /var/lib/apt/lists/*
ARG SOURCE_REVISION=unverified
LABEL org.opencontainers.image.revision="$SOURCE_REVISION"
COPY --from=lamco-build /build/lamco-rdp-server /usr/local/bin/
COPY --from=lamco-build /source/LICENSE /usr/share/doc/lamco-rdp-server/COPYRIGHT
COPY --from=lamco-build /build/selkies-shared-pam /usr/local/libexec/
COPY --from=lamco-build /build/lamco.toml /etc/selkies-shared/
COPY wayland/sway.conf wayland/waybar.json wayland/waybar.css /etc/selkies-shared/
COPY wayland/lamco.pam /etc/pam.d/lamco-rdp-server
COPY wayland/start /usr/local/bin/selkies-shared-start
COPY wayland/prepare /usr/local/sbin/selkies-shared-prepare
COPY wayland/session.py /usr/local/libexec/selkies-shared-session.py
COPY wayland/install-entry.py /tmp/install-entry.py
RUN python3 /tmp/install-entry.py && rm /tmp/install-entry.py && bash -n /wechat-container-start && \
    command -v pipewire && command -v pipewire-pulse && command -v wireplumber
EXPOSE 3389
ENTRYPOINT ["/wechat-container-start"]
