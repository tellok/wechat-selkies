#!/usr/bin/env python3
"""Use the pinned upstream configuration schema, changing only the chosen settings."""
from pathlib import Path
import sys
import tomllib

CHANGES = {
    "server": {"max_connections": "1", "use_portals": "false", "listen_addr": '"0.0.0.0:3389"'},
    "security": {"cert_path": '"/run/selkies-shared/cert.pem"', "key_path": '"/run/selkies-shared/key.pem"',
                 "auth_method": '"pam"', "enable_nla": "false"},
    "hardware_encoding": {"enabled": "true", "vaapi_device": '"/dev/dri/renderD128"',
                          "backend_priority": '["vaapi"]', "prefer_nvenc": "false",
                          "fallback_to_software": "false"},
    "capture": {"protocol": '"wlr"'},
    "multimon": {"enabled": "false", "max_monitors": "1"},
    "egfx": {"enabled": "true", "codec": '"avc420"'},
    "display": {"allow_resize": "true", "output_management": "true", "resize_drives_output_mode": "true"},
}

def transform(text):
    lines = []
    seen = set()
    section = ""
    for line in text.splitlines():
        if line.startswith("["):
            section = line.strip("[]")
        name = line.partition(" = ")[0]
        if name in CHANGES.get(section, {}):
            line = f"{name} = {CHANGES[section][name]}"
            seen.add((section, name))
        lines.append(line)
    expected = {(s, k) for s, keys in CHANGES.items() for k in keys}
    if seen != expected:
        raise ValueError(f"Lamco schema changed; missing: {sorted(expected - seen)}")
    result = "\n".join(lines) + "\n"
    if "security_mode" not in tomllib.loads(result)["security"]:
        result = result.replace("[security]\n", '[security]\nsecurity_mode = "tls"\n', 1)
    elif tomllib.loads(result)["security"]["security_mode"] != "tls":
        raise ValueError("upstream security_mode must be set explicitly to tls")
    tomllib.loads(result)
    return result

if __name__ == "__main__":
    Path(sys.argv[2]).write_text(transform(Path(sys.argv[1]).read_text()))
