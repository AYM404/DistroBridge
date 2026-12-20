#!/bin/sh
# Only run this inside a disposable test container.
set -eu
test -f /.dockerenv && test "$(id -u)" = 0 || exit 2
. /etc/os-release
echo "$PRETTY_NAME"
export DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1
case "$ID" in
  debian) apt-get update; apt-get install -y --no-install-recommends python3 ;;
  fedora) dnf -y install python3 ;;
  arch) pacman -Syu --noconfirm python ;;
  opensuse-tumbleweed) zypper --non-interactive --gpg-auto-import-keys install python3 ;;
  alpine) apk add --no-cache python3 ;;
  *) exit 2 ;;
esac
python3 --version
# The CLI keeps the native confirmation even with --yes.
apply_plan() {
  echo "Starting $*"
  if [ "$ID" = opensuse-tumbleweed ]; then
    # Zypper reads from the controlling terminal. Only accept its transaction prompt.
    LC_ALL=C python3 - "$@" <<'PY'
import os, pty, re, sys, time
pending = b""
def confirm(fd):
    global pending
    chunk = os.read(fd, 4096)
    pending = (pending + chunk)[-512:]
    if re.search(rb"Continue\? \[y/n[^\r\n]*\] \([yn]\):", pending):
        # Let Zypper finish preparing its terminal before sending the reply.
        # An immediate reply can echo and then be discarded before the read.
        time.sleep(0.25)
        os.write(fd, b"y\n")
        pending = b""
    return chunk
status = pty.spawn([sys.executable, "-m", "distrobridge", *sys.argv[1:], "--yes"], confirm)
sys.exit(os.waitstatus_to_exitcode(status))
PY
  else
    printf 'y\ny\ny\ny\n' | python3 -m distrobridge "$@" --yes
  fi
}
apply_plan restore python
git --version
# Tumbleweed's python3 capability can resolve to 3.13 alongside the 3.14 preset.
python=python3
if [ "$ID" = opensuse-tumbleweed ]; then python=python3.14; fi
"$python" --version
"$python" -m pip --version
"$python" -m virtualenv --version
sqlite3 --version
# Alpine 3.23 ships a BusyBox tree applet. Record it before installing the standalone package.
fallback=
if [ "$ID" = alpine ] && command -v tree >/dev/null; then
  fallback=$(command -v tree)
  test "$(readlink "$fallback")" = /bin/busybox
  if apk info -e tree; then echo "tree package already installed"; exit 1; fi
fi
apply_plan install tree
tree --version
if [ "$ID" = alpine ]; then
  apk info -e tree
  apk info -W "$(command -v tree)" | grep 'owned by tree-'
fi
# Confirm a real transition and clear the shell's cached path from tree --version.
tree_path=$(command -v tree)
apply_plan remove tree
hash -r
if [ -n "$fallback" ]; then
  # apk recreates this symlink. Reject any other provider or leftover package.
  if apk info -e tree; then echo "tree package still installed"; exit 1; fi
  test "$(command -v tree)" = "$fallback"
  test "$(readlink "$fallback")" = /bin/busybox
  echo "Original BusyBox tree applet restored"
else
  test ! -x "$tree_path" || { echo "tree executable remains at $tree_path"; exit 1; }
  if command -v tree >/dev/null; then echo "tree still installed"; exit 1; fi
fi
echo "Removal verified"

# Skip only unmapped preset items. A missing executable after installation is a failure.
apply_plan restore terminal --skip-unresolved
checks=$(python3 - <<'PY'
import sys
from distrobridge.core import plan
from distrobridge.host import detect
from distrobridge.profiles import PRESETS

programs = {"neovim": ["nvim"], "ripgrep": ["rg"], "fd": ["fd", "fdfind"], "bat": ["bat", "batcat"]}
for item in plan(detect(), "install", PRESETS["terminal"]).entries:
    if not item.package:
        print("SKIP", item.requested, item.issue, file=sys.stderr)
        continue
    names = programs.get(item.requested, [item.requested])
    print(item.requested, *names)
PY
)
while read -r tool primary alternate; do
  if path=$(command -v "$primary"); then :
  elif [ -n "$alternate" ] && path=$(command -v "$alternate"); then :
  else echo "Missing terminal tool: $tool"; exit 1
  fi
  echo "Verified $tool $path"
done <<EOF
$checks
EOF
if [ "${SMOKE_UPDATE:-0}" = 1 ]; then
  apply_plan update
  hash -r
  git --version
  python3 --version
  echo "Update verified"
else
  echo "SKIP system update (set SMOKE_UPDATE=1 to include it)"
fi
