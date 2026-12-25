#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test "$(uname -sm)" = "Linux x86_64"
test "$(id -u)" -ne 0
umask 077
ctx=$(mktemp -d)
trap 'rm -rf -- "$ctx"' EXIT
for f in infrastructure/engine/Dockerfile apps/server/runtime/*.mjs agents/developer/AGENTS.md browser-kit/*.mjs browser-kit/package.json browser-kit/package-lock.json browser-kit/AGENTS.md; do
  test -f "$f" && test ! -L "$f" || exit 1
  mkdir -p "$ctx/$(dirname "$f")"
  cp "$f" "$ctx/$f"
done
tag=lcd-mvp2:2.6.6
docker build -f "$ctx/infrastructure/engine/Dockerfile" -t "$tag" "$ctx"
docker run --rm --pull=never --network none --read-only --tmpfs /tmp:rw,size=256m --cap-drop ALL --security-opt no-new-privileges "$tag" sh -ec '
test "$(id -u)" != 0
node --version
git --version
python3 --version
opencode --version
node /opt/kit/node_modules/playwright/cli.js --version
for f in /opt/runtime/*.mjs; do node --check "$f"; done'
