# Frame rate

The target for play is 60 frames a second at the game's opening size of 1600 × 900 physical pixels. That gives the CPU and GPU 16.67 ms each when they overlap. Check the actual window as well as the separate timings.

## What ships

Both players see the full field, the moving lights and their own view of the polished floor. The cameras use the bedroom's baked light and reflection grid, trace close reflections on screen and spend one shadow map per view on the road ahead. The car simulation still runs at 120 Hz.

For a still, run the signed executable from the game folder with the higher-cost settings. This uses four samples per pixel, a second camera under the boards for each player, two sun cascades in the bedroom and a wider shadow range. It can take considerably longer per frame.

```sh
FLOOR_QUALITY=photo "./Floor It.app/Contents/MacOS/floor-it"
```

The game owns its road surfaces, contacts and obstacles. `assets/colliders.ron` tells the cook to skip automatic hulls on unmarked artwork. Keep explicit collision shapes for models that need them.

## Check a change

Run these commands from Thrum Studio with the exported game installed in `projects/floor-it`.

```sh
./thrum budget --project floor-it "Floor It.app" --check --paced
./thrum budget --project floor-it "Floor It.app" --route tests/frame-budget-solo.json --check --paced
FLOOR_AUTODRIVE=1 ./thrum budget --project floor-it "Floor It.app" --frames 3900 --check --paced
```

The [short route](../tests/frame-budget.json) exercises two controllers, eight cars and both cameras from 4.5 to 8.5 seconds. The recording ends steering shortly afterwards. For the long route, `FLOOR_AUTODRIVE=1` lets the game's computer drivers supply the two sets of controls after green. They steer and accelerate through the ordinary physics and collisions. This works even if a frame arrives late. Leave that variable unset for human play.

Each check takes three visits. It requires both cameras on every measured frame. The 95th percentile and the slowest rolling second of the median CPU/GPU costs must meet budget. Read the raw misses as well. Timed GPU passes can overlap. Adding their durations can greatly overstate the cost. The check runs offscreen with sound output disabled.

With `--paced`, an additional visit runs in real time without per-pass GPU timestamps. The check requires every refresh to submit and the GPU queue to finish inside the allotted time. This measures offscreen throughput. The window check also covers display scheduling.

For the AppKit checks, run the following from the game folder with Studio's engine scripts and Craft environment installed.

```sh
THRUM_OFFLINE=1 python3 tools/window_check.py --pace --points 800x450
THRUM_OFFLINE=1 python3 tools/window_check.py --full --profile --points 800x450
```

Add `--solo` to check the single-player HUD and driving feedback. The first check measures the uninterrupted stretch between the grid and 70 seconds on a temporary Retina display. The second saves pictures around the course and captures CPU, GPU and presentation timings. By default both checks verify two racing HUDs, driving feedback and distance covered on lap two. The printed folder holds the report, input trace and pictures. Run `python3 tools/frame_cost.py FOLDER` on a profiled drive. Inspect the pictures and the gaps between presentations as well as the average submission rate.
