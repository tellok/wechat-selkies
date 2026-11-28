from pathlib import Path
p = Path("/wechat-container-start")
old = 'exec "$' + '{session[@]}" /etc/container-entrypoint.sh "$@"'
new = '/usr/local/sbin/selkies-shared-prepare "$uid" "$gid"\n' + old.replace(
    '/etc/container-entrypoint.sh', '/usr/local/bin/selkies-shared-start'
)
s = p.read_text()
if s.count(old) != 1:
    raise SystemExit("unexpected upstream entrypoint")
p.write_text(s.replace(old, new))
