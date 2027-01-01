# Rebuild Floor It!

## Play from a new checkout

Use a fresh folder on an Apple silicon Mac. Install the Xcode command line tools, Python 3, Git LFS and rustup. The game pins its Rust toolchain. The build downloads that toolchain and dependencies on first use.

```sh
mkdir -p FloorItWorkspace/thrum-projects
cd FloorItWorkspace/thrum-projects
git clone https://github.com/ryannel/floor-it.git
cd floor-it
git lfs pull
python3 tools/setup.py --mac
open "Floor It.app"
```

The game and engine are siblings under `FloorItWorkspace/thrum-projects/floor-it` and `FloorItWorkspace/thrum-studio/engine`. The setup script fetches the exact public engine commit in [engine-base.txt](../evidence/engine-base.txt), checks and applies the [engine patch](../evidence/thrum-engine.patch), builds the CLI and cooks the game. It will leave a different existing engine checkout alone. Use a new workspace if you already have another version of Thrum.

With the matching SDK installed, use `../../thrum-studio/engine/target/debug/thrum run` from the game folder for development. The game assets are in Git LFS. Playing requires no Blender install, Studio account or provider keys. Open the articulated GLBs under `art/rigged` or the packed scenes under `art/blender` to inspect the models.

## Regenerate art, audio and review material

This optional path uses the full [Thrum Studio](https://github.com/thrum-engine/thrum-studio) authoring environment. For a fresh install, check out the World Builder and Assets repositories in `thrum-studio/world-builder` and `thrum-studio/assets` at the revisions in `evidence/world-builder-base.txt` and `evidence/assets-base.txt`. Apply `evidence/thrum-world-builder.patch` to that clean World Builder checkout with `git apply`. Install the authoring dependencies listed below before using the offline steps.

### Run the build stages

Keep **thrum-projects/floor-it** and **thrum-studio** in sibling folders under Workspace. Studio's **projects/floor-it** points to this project. The scripts use the physical path to resolve the engine, Craft and asset catalogue. They use the project copy of the Thrum CLI, locally provisioned Studio dependencies and the cached original inputs. Use the existing Studio checkout on this Mac for an exact match.

From this directory, choose the work to run. The script runs selected stages in dependency order, preserving outputs from unselected stages. **all** also renders the six Blender films. The build replaces local generated models, movies, reports and app bundles.

```sh
python3 tools/rebuild.py --help
python3 tools/rebuild.py references models courses validate
python3 tools/rebuild.py tray portraits garage details movies workshop
python3 tools/rebuild.py mac cup demo film
```

| Stage | What to expect |
| --- | --- |
| references | Verify checksums against cached Studio receipts, expand the reference GLBs and remeasure all six toys. |
| models | Construct the six casts and their joints, tray and garage. Sweep wheel travel and lamp hinges. Bake the Rust solver, validate the animated GLBs, open them in Blender, then test the compact model ZIP. |
| courses | Construct the five environments, extra vehicles, hazards, effects maps and stereo sound sources. Probe the course geometry. |
| validate | Run the Khronos validator and Thrum cook, then playtest. |
| playtest | Test driving, record response times, run 2,880 simulated races, and check suspension and steering clearance. A previous cook supplies the local SDK. |
| tray | Render the Cycles toy box and the app icon. Save and reopen the packed Blender tray. |
| portraits | Photograph each toy at 1920 × 1280 in its own compartment using the packed Blender tray. |
| garage | Build six Blender scenes with collection thumbnails. In a separate process, append the rigs into an empty file with automatic scripts disabled. Move and scale each, then test all control channels, lamp isolation and suspension endpoints. Use Cycles to isolate each of the 24 lights and measure its contribution on the ground. |
| details | Render six close views of the rigs at 1680 × 1120, including Button’s cockpit, the pickup’s front axle and Tangerine’s opening lamps. |
| movies | Render matching orthographic comparisons and six rolling-road clips. A changed input triggers a fresh clip. Check every packed animated scene. |
| workshop | Package the offline HTML viewer and verify it in Chrome at seven widths. Exercise manual controls and scrub the animation channels. Extract and repeat the checks. |
| mac | Export with the local engine, install the icon, sign locally, check two seats and a pad replacement, compare the same start with different button holds, archive the application and play a frame from the extracted copy. |
| cup | Drive five consecutive rooms with two scripted controllers using the signed app. Save the input trace, ten review frames and a frame count. |
| demo | Record 32 seconds on the rolling road in the signed game. Check all 960 frames and the stereo track. |
| film | Record the two-player Pillow Fort race and a five-course tour with scripted controls, game audio and frame accounting. |

For a shorter edit cycle, change a recipe, run its stage and inspect the result in Thrum. To review a course or a vehicle without winning a race, select it in the toy box or enter the rolling road. The debug build also accepts FLOOR_PREVIEW for fixed visual comparisons. The game videos use ordinary input and the packaged executable. The visual preview selector is excluded from that build.

## Dependencies on this Mac

- Use the Rust toolchain from rust-toolchain.toml, the bundled CLI at **thrum-studio/engine/target/debug/thrum**, the Xcode command line tools, FFmpeg and macOS codesign and ditto. If the CLI is absent, run `./dev cargo build -p thrum-cli` in the engine checkout.
- The Craft Python 3.13 environment under **world-builder/craft/.venv** supplies bpy, NumPy, Pillow, SciPy, OpenCV, trimesh, Playwright and the local fabrication modules. The Blender commands use **/opt/homebrew/bin/blender** in background mode. The game runs without these.
- Node 24, the installed Craft dependencies including Three.js and gltf-validator, Chrome, uv's cached dependencies for tools/letters.py, the local Roboto test font, and the hydrated Thrum Assets catalogue are used by the generators and checks. The installer is separate from the offline build.
- The build sets THRUM_OFFLINE=1 and UV_OFFLINE=1, and uses the game's own .thrum directory. It only replays Tripo receipts. No provider credentials are needed. Each source.glb contains the original paid output and is used only for measurement or review. No Tripo mesh is in the game or either toy ZIP.

## How a car is made

1. **concepts/bedroom/tray-reference.png** sets the moulded proportions, chipped colours and scale. The six turnarounds in **concepts/turnarounds** and four generated surface sheets in **art/surfaces** are the visual inputs.
2. **tools/bench.py** expands, aligns and measures each Studio model. **tools/foundry.py** holds the measured axle fits and design clearances. **tools/castings.py**, **tools/cabin.py** and **tools/atelier.py** construct the replacement surfaces, window apertures, interiors, decals, wheels and paint.
3. **tools/deliver.py** publishes shared rigid parts and generates the Rust dimensions and mounts. The transparent panels use the engine's glass draw path. **tools/handwheel.py** supplies one close-up part. **src/car.rs**, **src/scene.rs** and **src/effects.rs** connect the parts, real lights, dashboard needles, occupant views, particle sources and glass.
4. **src/suspension.rs** is the fixed-step simulation. **tools/roll.rs** samples the same code for **tools/portable.py** and the Blender driver rigs in **tools/mechanical.py**. See [the portable rig guide](MODELS.md) and [the Blender controls](../WORKSHOP.md). The GLBs play a recording. The game responds to new input every tick.
5. The shared Craft primitives, camera and gamepad features, replay hooks and tests live in their upstream workspaces. The game owns its car designs, rules, balance, views and artwork.

## Evidence and boundaries

**evidence/rebuild.json** records a previous comparison between two builds. Some checks in this directory document earlier playtests. It excludes varying Blender save headers, render noise, video encoders and signatures. **toy-inspection.json**, **motion.json**, **clearance.txt**, **portable.json**, **reimport.json**, **garage.json**, **house-cup.json**, **scrub.json**, **workshop.json**, **six-cars.json** and **kit.json** record the geometry, motion, archive and UI checks. Counts use assembled triangles including shared instances. The validator reports informational limits on animation pointers, so both a real Blender re-import and browser seeks check them.

**evidence/mixed-pairs.txt** covers 1,200 two-player simulations. Each of four simple input styles races a driver that aims for star pads, works the forks, steers around hazards and uses tricks. Each of 30 assignments of different cars runs from both starting sides on all five tracks. This is a repeatable comparison of input scripts. It cannot measure the skill or enjoyment of a particular person. **evidence/race-balance.txt** separately reports races with computer guests.

**evidence/camera-response.txt** compares the traffic-induced camera lift on five paired drives. It samples 100 ms changes in a model of the SDK spring at 20, 30, 60 and 120 Hz. Both endpoints must be on the ground. It excludes the first second, terrain height and the rest of the camera rig. This measures a response curve. The signed replays show how much of the route stays visible.

**evidence/driving.txt** compares A presses on a clear straight and through full races. **evidence/recovery.txt** covers 1,080 delayed starts including both seats and all 36 car assignments. Each run holds one driver on the brake for 1.75 seconds. The recovery measure counts a return within five track units before the rival finishes. In **tools/input_proof.py** two 60 Hz runs compare the original presses with a second script that removes in-race X and swaps the short and long presses of A between players. The script checks rendering and both feedback channels. **tools/cadence.py** alternates a one-frame press and a 14-second hold between the two seats. Check **evidence/cadence.json** for the activation and refill frames at four fixed rates. For the tape, findings and limits see [the review log](game-reviews/README.md).

For replay review, watch for the van passing the bedroom ramp, a clear view over the truck bonnet and the turn sign across the bath. The frame function derives one coverage per toy for each camera. Every part shares that camera's pattern. The associated glass follows the same fade. Temporary sparks and beams stay clear of a seated driver. **evidence/pane-coverage.txt** checks omission, stable half coverage and full depth in Metal. **evidence/pane-grade.txt** checks bright paint, dark trim, glass and independent grades.

**evidence/beam-test.json** records each lamp’s extra light on the photo table with the glowing lenses held constant. **evidence/garage-film.json** records the signed executable hash, input trace and photo frames for the [bench tour](../captures/Floor%20It%20-%20Test%20bench.mp4).

**evidence/seat-check.json** measures how much of each split view changes after switching a single camera. **tests/** contains raw controller scripts. To repeat an AppKit check on a temporary display, run `THRUM_OFFLINE=1 python3 tools/window_check.py --full --points 800x450`. It runs through the engine’s background launcher. The driving check looks for both rank stickers and both lap counters at each checkpoint. It also requires feedback from driving, because both controllers can vibrate at the route picker. `tests/window-taps.json` leaves more time between ready and start for real-time streaming. The shorter `tests/quick-taps.json` is still tested in a fixed-clock run. Use `--profile` as well to capture the display-link and frame samples. Run `python3 tools/frame_cost.py target/native-proof-SUFFIX --out evidence/cost.json` on the printed directory. **native.json** counts submissions from the grid to the last on-track checkpoint. **cost.json** reports window callbacks and frame timings from the central 34 seconds of the race. GPU counters can overlap. A virtual display and two scripted controllers cannot establish physical controller pairing, haptic feel or refresh on a real display.
