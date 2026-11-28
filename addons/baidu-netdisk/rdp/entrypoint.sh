#!/bin/bash
set -eu
secrets=/run/selkies-rdp-secret
case "${SELKIES_ENABLE_RDP:-auto}" in
    false) exec /wechat-container-start "$@" ;;
    auto)
        if [ ! -r "$secrets/password.sha512" ] || [ ! -r "$secrets/cert.pem" ] || [ ! -r "$secrets/key.pem" ]; then
            exec /wechat-container-start "$@"
        fi
        ;;
    true) ;;
    *) echo 'SELKIES_ENABLE_RDP must be auto, true, or false' >&2; exit 1 ;;
esac
authdir=/run/selkies-rdp
user=${SELKIES_RDP_USERNAME:-selkies-rdp}
if ! [[ $user =~ ^[a-z_][a-z0-9_-]{0,30}$ ]]; then
    echo 'Invalid RDP account name' >&2; exit 1
fi
hash=$(<"$secrets/password.sha512")
case "$hash" in
    '$6$'*) ;;
    *) echo 'RDP requires a SHA-512 crypt password hash' >&2; exit 1 ;;
esac
install -d -m 0755 "$authdir" /run/xrdp /run/xrdp/sockdir
if id "$user" >/dev/null 2>&1; then
    if [ "$(cat "$authdir/created-user" 2>/dev/null || true)" != "$user" ]; then
        echo 'RDP account conflicts with an existing system account' >&2; exit 1
    fi
else
    useradd -M -s /usr/sbin/nologin "$user"
    printf '%s\n' "$user" >"$authdir/created-user"
fi
printf '%s:%s\n' "$user" "$hash" | chpasswd -e
unset hash
install -m 0640 -o root -g xrdp "$secrets/key.pem" "$authdir/key.pem"
install -m 0644 "$secrets/cert.pem" "$authdir/cert.pem"
pam=/etc/pam.d/xrdp-sesman
if ! grep -Fxq "auth requisite pam_succeed_if.so user = $user" "$pam"; then
    sed -i -e '/^auth requisite pam_succeed_if.so user = /d' \
        -e '/^account requisite pam_succeed_if.so user = /d' "$pam"
    sed -i "2i auth requisite pam_succeed_if.so user = $user\naccount requisite pam_succeed_if.so user = $user" "$pam"
fi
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
username=ask
password=ask
pamusername=same
pampassword=same
CFG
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
supervise /usr/sbin/xrdp-sesman --nodaemon &
supervise /usr/sbin/xrdp --nodaemon --config "$authdir/xrdp.ini" &
exec /wechat-container-start "$@"
