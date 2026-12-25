#!/bin/bash
# Publishes the static site to the gh-pages branch. Only that branch is replaced.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"; URL="$(git remote get-url origin)"
NEXT_PUBLIC_BASE_PATH="${BASE:-/chaosfactory}" NEXT_PUBLIC_SITE_URL="${SITE:-https://jigar48.github.io/chaosfactory}" NEXT_PUBLIC_API_URL= npm run -s build
D="$(mktemp -d)"; cp -r apps/web/out/. "$D"; touch "$D/.nojekyll"; cd "$D"
git init -q -b gh-pages; git add -A; git -c user.name="$(git -C "$ROOT" log -1 --format=%an)" -c user.email="$(git -C "$ROOT" log -1 --format=%ae)" commit -qm "Publish site"
du -sh . && git push -q --force "$URL" gh-pages; rm -rf "$D"; echo published
