#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

git -C "$REPO_ROOT" pull origin main
cd "$SCRIPT_DIR"
gradle assembleDebug --offline
adb install -r "$SCRIPT_DIR/app/build/outputs/apk/debug/app-debug.apk"
