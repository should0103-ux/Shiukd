#!/usr/bin/env bash
# Download and extract the official full Blender 5.2.0 Linux x64 build.
# CPU-only; no GPU is required to install or launch Blender.
set -euo pipefail
VERSION="${1:-5.2.0}"
MAJOR_MINOR="${VERSION%.*}"
ARCHIVE="blender-${VERSION}-linux-x64.tar.xz"
URL="https://download.blender.org/release/Blender${MAJOR_MINOR}/${ARCHIVE}"
DEST="${2:-$PWD/blender-${VERSION}}"
mkdir -p "$DEST"
curl --fail --location --retry 3 "$URL" --output "$DEST/$ARCHIVE"
tar -xJf "$DEST/$ARCHIVE" -C "$DEST"
BLENDER_BIN="$(find "$DEST" -type f -path '*/blender' -perm -u+x | head -n 1)"
if [[ -z "$BLENDER_BIN" ]]; then
  echo "Could not locate the Blender executable after extraction." >&2
  exit 1
fi
"$BLENDER_BIN" --background --factory-startup --python-expr "import bpy; print('Blender', bpy.app.version_string)"
echo "Full Blender extracted at: $BLENDER_BIN"
