#!/bin/bash
set -eu
if [ "${SELKIES_ENABLE_RDP:-false}" != true ]; then
    exec /wechat-container-start "$@"
fi
secrets=/run/selkies-rdp-secret
authdir=/run/selkies-rdp
require_auth=${SELKIES_RDP_REQUIRE_AUTH:-true}
case "$require_auth" in
    true|false) ;;
    *) echo 'SELKIES_RDP_REQUIRE_AUTH must be true or false' >&2; exit 1 ;;
esac
if [ "$require_auth" = true ]; then
    user=selkies-rdp
    hash=$(<"$secrets/password.sha512")
    case "$hash" in
        '$6$'*) ;;
        *) echo 'RDP requires a SHA-512 crypt password hash' >&2; exit 1 ;;
    esac
    if ! id "$user" >/dev/null 2>&1; then
        useradd -M -s /usr/sbin/nologin "$user"
    fi
    printf '%s:%s\n' "$user" "$hash" | chpasswd -e
    unset hash
    if ! grep -Fq 'pam_succeed_if.so user = selkies-rdp' /etc/pam.d/xrdp-sesman; then
        sed -i '2i auth requisite pam_succeed_if.so user = selkies-rdp\naccount requisite pam_succeed_if.so user = selkies-rdp' /etc/pam.d/xrdp-sesman
    fi
fi
install -d -m 0755 "$authdir" /run/xrdp /run/xrdp/sockdir
install -m 0640 -o root -g xrdp "$secrets/key.pem" "$authdir/key.pem"
install -m 0644 "$secrets/cert.pem" "$authdir/cert.pem"
sed '/^\[Xorg\]/,$d' /etc/xrdp/xrdp.ini | sed \
    -e 's/^security_layer=.*/security_layer=tls/' \
    -e 's/^certificate=.*/certificate=\/run\/selkies-rdp\/cert.pem/' \
    -e 's/^key_file=.*/key_file=\/run\/selkies-rdp\/key.pem/' \
    -e 's/^autorun=.*/autorun=Selkies/' \
    -e 's/^rdpdr=.*/rdpdr=false/' >"$authdir/xrdp.ini"
cat >>"$authdir/xrdp.ini" <<'CFG'
[Selkies]
name=Selkies
lib=libvnc.so
ip=127.0.0.1
port=5900
CFG
if [ "$require_auth" = true ]; then
    cat >>"$authdir/xrdp.ini" <<'CFG'
username=ask
password=ask
pamusername=same
pampassword=same
CFG
fi
supervise() {
    while :; do
        "$@" || true
        sleep 2
    done
}
# RDP shares the session already managed by Selkies; it does not launch Xorg.
(
    display=${SELKIES_RDP_DISPLAY:-:20}
    until runuser -u ubuntu -- xwininfo -display "$display" -root >/dev/null 2>&1; do sleep 1; done
    supervise runuser -u ubuntu -- x11vnc -display "$display" -localhost -rfbport 5900 -nopw -forever -shared -noxdamage -quiet
) &
if [ "$require_auth" = true ]; then
    supervise /usr/sbin/xrdp-sesman --nodaemon &
fi
supervise /usr/sbin/xrdp --nodaemon --config "$authdir/xrdp.ini" &
exec /wechat-container-start "$@"
