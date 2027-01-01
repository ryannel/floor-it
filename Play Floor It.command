#!/bin/zsh
set -e
cd -P -- "${0:A:h}"
if [[ -d "Floor It.app" ]]; then
    exec /usr/bin/open "Floor It.app"
fi
if [[ -x target/debug/floor-it ]]; then
    exec ./target/debug/floor-it "$@"
fi
export THRUM_OFFLINE=1 THRUM_HOME="$PWD/.thrum"
exec ../../thrum-studio/engine/target/debug/thrum run
