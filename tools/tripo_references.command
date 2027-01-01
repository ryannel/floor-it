#!/bin/zsh
# Cut the supplied grids into single unedited views. Network is never required to rebuild a car.
set -eu
cd "$(dirname "$0")/.."
for job in parcel:472 comet:477 grape:493 tango:469 frank:472;do
 n=${job%:*}
 y=${job#*:}
 out="art/tripo/$n"
 mkdir -p "$out/reference"
 cp "concepts/turnarounds/$n.png" "$out/turnaround.png"
 for spec in "left_768:$y:0:0" "front_768:$((1024-y)):0:$y" "back_768:$((1024-y)):768:$y" "top_768:$y:768:0";do
  ffmpeg -y -v error -i "$out/turnaround.png" -vf "format=rgb24,crop=${spec#*_}:exact=1" -frames:v 1 "$out/reference/${spec%_*}.png"
 done
done
