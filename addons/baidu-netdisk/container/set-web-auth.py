from pathlib import Path

p = Path("/wechat-container-start")
s = p.read_text()
first = "# Let Selkies resolve its own password settings."
last = "export SELKIES_ENABLE_BASIC_AUTH=true\n"
if s.count(first) != 1 or s.count(last) != 1:
    raise SystemExit("upstream web-auth entrypoint layout changed")
before, rest = s.split(first, 1)
auth, after = (first + rest).split(last, 1)
auth = auth.split("# The old image authenticated", 1)[0]
# Preserve the validated explicit production setting without a host entrypoint
# override. Browser authentication remains on unless explicitly disabled.
p.write_text(
    before
    + 'export SELKIES_ENABLE_BASIC_AUTH="$' + '{SELKIES_ENABLE_BASIC_AUTH:-true}"\n'
    + 'if [[ "$SELKIES_ENABLE_BASIC_AUTH" != false ]]; then\n'
    + ''.join('    ' + line for line in auth.splitlines(keepends=True))
    + 'fi\n'
    + after
)
