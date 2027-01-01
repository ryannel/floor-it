#!/bin/bash
# Paired Cycles renders at identical orthographic positions. No remote calls.
set -eo pipefail
cd "$(dirname "$0")/.."
export THRUM_OFFLINE=1
names=(button parcel comet grape tango frank)
for i in 0 1 2 3 4 5; do
    n=${names[$i]}
    mkdir -p captures/compare/"$n" target/bench
    for which in rebuilt tripo; do
        options=()
        if [[ "$which" == tripo ]]; then
            [[ -f target/bench/"$n"/expanded.glb ]] || { echo "Run tools/bench.py first"; exit 1; }
            options+=(--reference)
        fi
        base="captures/compare/$n/$which"
        log="target/bench/$n-$which.log"
        echo "$n / $which"
        tools/blender.command --width 1152 --samples 18 --output "$base" --only "$i" --views "${options[@]}" >"$log" 2>&1 || { tail -10 "$log"; exit 1; }
        for view in left top front back;do test -s "$base-$view.png";done
    done
done
