#!/bin/zsh
set -eu
cd "$(dirname "$0")/.."
export THRUM_OFFLINE=1
export PYTHONDONTWRITEBYTECODE=1
exec /opt/homebrew/bin/blender --background --factory-startup --python-exit-code 1 --python tools/render_toybox.py -- "$@"
