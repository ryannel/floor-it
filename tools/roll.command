#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export THRUM_OFFLINE=1
mkdir -p target/bench target/film
# Respect an isolated SDK just like the race, including its math dependencies.
flags=()
names=(0 1 2 3 4 5)
if [[ "${1:-}" = --guests ]]; then
    flags=(--cfg guests)
    names=(skipper scoops orbit chomp cabbie whistle alarm static matchstick kickflip dodgem sunset soapbox rally)
fi
PYTHONPATH="tools${PYTHONPATH:+:$PYTHONPATH}" python3 - "${flags[@]+"${flags[@]}"}" <<'PY'
import sys
from verify import compile_tool
compile_tool("rollers", "tools/roll.rs", *sys.argv[1:])
PY
for car in "${!names[@]}"; do
    target/checks/rollers "$car" >"target/bench/roll-${names[car]}.csv"
done
