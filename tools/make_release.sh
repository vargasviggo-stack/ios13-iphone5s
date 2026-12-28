#!/usr/bin/env bash
# Build the open-and-run n53kit release bundle (a zip with the scripts, the
# overlay and the docs; no Apple firmware, no refract clone — those are fetched
# at run time). Output: dist/n53kit-<version>.zip
set -euo pipefail
VERSION="${1:-v0.1-test1}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STG="$(mktemp -d)"; trap 'rm -rf "$STG"' EXIT
OUT="${ROOT}/dist"; mkdir -p "$OUT"

mkdir -p "$STG/n53kit"
cp "$ROOT"/n53kit.command "$ROOT"/n53kit.sh "$ROOT"/QUICKSTART.txt \
   "$ROOT"/README.md "$ROOT"/KERNEL-PORT.md "$ROOT"/SERIAL-BOOT.md \
   "$ROOT"/RELEASE_NOTES.md "$ROOT"/LOG.md "$STG/n53kit/"
cp -r "$ROOT"/tools "$ROOT"/refract-overlay "$STG/n53kit/"
find "$STG" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
chmod +x "$STG/n53kit/n53kit.command" "$STG/n53kit/n53kit.sh" "$STG/n53kit/tools/extract_firmware.py"

( cd "$STG" && zip -rqX "${OUT}/n53kit-${VERSION}.zip" n53kit )
echo "built ${OUT}/n53kit-${VERSION}.zip"
echo
echo "To publish the GitHub release (run where your gh is authenticated):"
echo "  gh release create ${VERSION} ${OUT}/n53kit-${VERSION}.zip \\"
echo "    --repo vargasviggo-stack/ios13-iphone5s --prerelease \\"
echo "    --title 'n53kit ${VERSION} — test build (open-and-run)' \\"
echo "    --notes-file RELEASE_NOTES.md"
