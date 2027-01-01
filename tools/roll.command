#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export THRUM_OFFLINE=1
mkdir -p target/bench target/film
rustup run 1.100.1 rustc --edition 2024 -O --crate-name thrum --crate-type=rlib tools/rig_sdk.rs -o target/bench/libthrum.rlib
flags=()
names=(0 1 2 3 4 5)
if [[ "${1:-}" = --guests ]]; then
    flags=(--cfg guests)
    names=(skipper scoops orbit chomp cabbie whistle alarm static matchstick kickflip dodgem sunset soapbox rally)
fi
rustup run 1.100.1 rustc --edition 2024 ${flags[@]+"${flags[@]}"} tools/roll.rs -O --extern thrum=target/bench/libthrum.rlib -o target/bench/rollers
for car in "${!names[@]}"; do
    target/bench/rollers "$car" >"target/bench/roll-${names[car]}.csv"
done
