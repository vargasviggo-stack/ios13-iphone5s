#!/usr/bin/env bash
# Double-click launcher for macOS: opens in Terminal and runs n53kit.sh from
# this folder. (Finder runs .command files in Terminal on double-click.)
cd "$(dirname "$0")" || exit 1
exec bash ./n53kit.sh "$@"
