#!/bin/bash
# Render the runtime-sampled rigs, one Cycles process at a time.
set -euo pipefail
cd "$(dirname "$0")/.."
export THRUM_OFFLINE=1
tools/roll.command
mkdir -p captures/bench art/blender/rolling target/film
names=(button parcel comet grape tango frank)
for i in 3 4 0 2 1 5; do
    name=${names[$i]}
    file="captures/bench/$name.mp4"
    key=$(cat tools/film.command tools/{render_toybox,shop,foundry,motion,cabin,castings,mechanical,atelier,linkage,coachwork,chassis,stepside,roadsters,wedge}.py "target/bench/roll-$i.csv" art/surfaces/*.png | shasum -a 256 | cut -d " " -f1)
    if test -f "$file" && test -f "art/blender/rolling/$name.blend" && test -f "target/film/$name.sha" && test "$(cat "target/film/$name.sha")" = "$key" && [ "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$file")" = 97 ];then continue;fi
    base="target/film/$name"
    echo "Rendering $name"
    tools/blender.command --width 1536 --samples 18 --output "$base" --only "$i" --film --save "art/blender/rolling/$name.blend" >"$base.log" 2>&1 || { tail -12 "$base.log";exit 1; }
    if grep -Ei " ERROR |couldn.t get mapping|failed to load" "$base.log"; then exit 1; fi
    ffmpeg -y -loglevel error -nostdin -framerate 24 -start_number 1 -i "$base-%04d.png" -frames:v 97 -vf 'pad=ceil(iw/2)*2:ceil(ih/2)*2,format=yuv420p' -threads 4 -c:v libx264 -preset slow -crf 15 -movflags +faststart "$base.mp4"
    mv "$base.mp4" "$file"
    test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$file")" = 97
    echo "$key" >"target/film/$name.sha"
    echo "$name ok"
done
printf "file '%s.mp4'\n" button grape parcel comet frank tango >captures/bench/films.txt
ffmpeg -v error -nostdin -y -f concat -safe 0 -i captures/bench/films.txt -c copy -movflags +faststart "target/film/all.mp4"
mv "target/film/all.mp4" "captures/Floor It - rolling road.mp4"
ffprobe -v error -show_entries stream=width,height,duration,nb_frames -of compact "captures/Floor It - rolling road.mp4"
