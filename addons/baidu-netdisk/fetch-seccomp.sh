#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp ./seccomp.XXXXXX)
trap 'rm -f -- "$tmp"' EXIT
curl -fsSL --retry 3 --connect-timeout 15 --max-time 60 \
  https://raw.githubusercontent.com/microsoft/playwright/v1.64.1/utils/docker/seccomp_profile.json -o "$tmp"
printf '%s  %s\n' cc3e61cabda6bbc1e53e54d27ba4d55a9d3be829b6dd1a596f4a7b31b1cc7849 "$tmp" | sha256sum -c -
chmod 644 "$tmp"
mv "$tmp" seccomp.json
