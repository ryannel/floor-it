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

The patch includes the seat and camera extensions and the vehicle module. `Pane3d::reflection_roughness` sets how much the floor scatters a reflected lamp in each split-screen view. Its default of zero keeps existing panes sharp. The bedroom uses 0.47. Run `./dev gpu-tests --case 'thrum-game game::play::hosted::drawn3d::tests::rough_floors_leave_the_lamp_itself_sharp'` from the patched engine to check a lamp and its reflection separately. It also brings the named audio layers, per-source cooldown and solo monitoring from [Thrum b0a46d53](https://github.com/thrum-engine/thrum/commit/b0a46d539912b74a5f0b52b5536810e6f9923bf2) to this renderer revision. The complete patch applies directly to the pinned base. No intermediate commits are needed.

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
python3 tools/rebuild.py inspector
python3 tools/rebuild.py mac cup demo film
```

| Stage | What to expect |
| --- | --- |
| references | Verify checksums against cached Studio receipts, expand the reference GLBs and remeasure all six toys. |
| models | Construct the six casts and their joints, tray and garage. Sweep wheel travel and lamp hinges. Bake the Rust solver, validate the animated GLBs, open them in Blender, then test the compact model ZIP. |
| bedroom | Rebuild Pillow Fort, its shortcuts and furniture, the animals, collision edges and all three light fields. Cook the result. |
| courses | Construct the five environments, extra vehicles, hazards, effects maps and stereo sound sources. Probe the course geometry. |
| validate | Run the Khronos validator and Thrum cook, then playtest. |
| playtest | Test driving, record response times, run 2,880 simulated races, and check suspension and steering clearance. A previous cook supplies the local SDK. |
| tray | Render the Cycles toy box and the app icon. Save and reopen the packed Blender tray. |
| portraits | Photograph each toy at 1920 × 1280 in its own compartment using the packed Blender tray. |
| garage | Build six Blender scenes with collection thumbnails. In a separate process, append the rigs into an empty file with automatic scripts disabled. Move and scale each, then test all control channels, lamp isolation and suspension endpoints. Use Cycles to isolate each of the 24 lights and measure its contribution on the ground. |
| details | Render six close views of the rigs at 1680 × 1120, including Button’s cockpit, the pickup’s front axle and Tangerine’s opening lamps. |
| movies | Render matching orthographic comparisons and six rolling-road clips. A changed input triggers a fresh clip. Check every packed animated scene. |
| workshop | Package the offline HTML viewer and verify it in Chrome at seven widths. Exercise manual controls and scrub the animation channels. Extract and repeat the checks. |
| inspector | Build the offline browser garage for all 20 cars. Reassemble the GLBs, compare every byte with the exported models and exercise the controls. At dusk, measure the pixels on both sides of each car with the lights off, the tail lights on and the brakes applied. |
| mac | Export with the local engine, install the icon, sign locally, check two seats and a pad replacement, compare the same start with different button holds, archive the application and play a frame from the extracted copy. |
| cup | Drive five consecutive rooms with two scripted controllers using the signed app. Save the input trace, ten review frames and a frame count. |
| demo | Record 32 seconds on the rolling road in the signed game. Check all 960 frames and the stereo track. |
| film | Record the two-player Pillow Fort race and a five-course tour with scripted controls, game audio and frame accounting. |

### Browser garage

The inspector uses the existing rig exports, the roller stand in `assets/moving` and the car horns. It requires the pinned Rust toolchain with the `wasm32-unknown-unknown` target, the Craft JavaScript dependencies and Chrome for the offline check. Open [Garage.html](../captures/fit/Garage.html) directly from disk. Keep its adjacent `garage` folder with it.

`tools/browser_garage/web.rs` runs the game’s `Bench` at 120 Hz in WebAssembly. It uses the stock suspension settings and adds the visitors’ articulated joints from the export reports. Three.js draws the original rigged models, lights, cradles and drums. The browser has its own lighting and camera controls, so use a native Thrum capture when judging the final exposure. The build stores identical texture bytes once and restores them on demand. No model geometry is simplified for the browser.

The six exterior cameras fit the projected vertices between the controls. The inspector checks each car with the panels shut and fully open. It hides the controls without changing the layout, then samples the isolated car against a plain background to catch any overlap. Copy the address to reproduce a preset, its lighting and the current panel stops. Manual orbit, zoom and pan stay local to the session.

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

### Check panels and roof loads

Keep the pin and sleeve inside the shut line. Fit each end of the joint to its own folded edge. The racing mesh can leave out the hidden parts of a latched panel. The detailed rig uses the same pivot as the opening controls. `tools/check_openings.py` sweeps each player panel past the shell, tyres and springs, then checks pairs of panels at independent angles. Both this test and `tools/rival_check.py` measure the gap at each pivot with the part shut, halfway open and fully open.

For Special Delivery, the two rubber bands run over the rocket, down the fixed sides behind the cab and under the baseplate. Sunset’s belts run under the rack rails and crossbars. `tie_down` in `tools/foundry.py` takes the envelope of the load and supports across the full width of the band. `tools/check_tiedowns.py` checks each loop for closure, contact and clearance. It also casts rays from the load and supports to verify that the loop surrounds both.

After exporting the animated GLBs, the models build runs `tools/bumpers.py`. It measures each closed car for `src/sizes.rs` and `evidence/footprints.json` so the racing driver uses the same dimensions as the new casting.

### Check the visible surfaces

Inspect both the racing shell and the detailed rig. Hide the wheels and glazing, light the model from below and use a contrasting background. Check the wells from both sides, the floor from underneath and the seats from above. Open the doors and lids one at a time. Follow each seal around the corner as the panel turns. Then check the latched car from both low ramp angles with its wheels fitted.

`tools/check_sightlines.py` repeats the obstruction checks on both sets of exported GLBs. It rejects back faces on single-sided parts. A well must block the view before the centreline. On Scoops, rays from inside the van also have to hit the tops of all four wheel housings. Look up from the road with the wheels hidden as well. The tool measures the depth of the liners below the seats and counter, and checks the joints in Sunset’s floor and Blue Streak’s front wings.

Orbit has probes inside the cockpit, Five Alarm has probes over the wings and around the headlamps, and Blue Streak has probes behind both tail lights. Cabbie needs floor pans between the sills and below both overhangs. Chomp needs a clear path from either step into the cab when that door opens. The [counts per casting](../evidence/sightlines.json) cover these specific regions. Review the edges by eye, particularly at oblique angles.

Run `tools/check_glazing.py` with the Craft interpreter. The models build does this automatically. It checks which way the centre of every triangle faces on the driving parts, including the lenses, running gear and toys with open cockpits. A face that shines from the inside usually needs a wider bend or a split along a fold.

The second check measures where the upholstery, pillars and latches meet each window, first assembled for the race and then through nine stages of opening the panels. The rubber lip may meet the edge of the glass. A seat poking through a window fails the build. The small metal frames with wider edges have individual limits in the recipe. See [the measurements](../evidence/glazing.json) and [the wheel clearance checks](../evidence/steering.md).

### Check texture detail in the racing view

With Studio's Craft Python active after a cook, run these from the game folder.

```sh
export THRUM_OFFLINE=1
python tools/art_check.py --check --out target/materials.json
python tools/track_detail.py
```

The first command opens every shipped GLB. It records source triangle counts,
map sizes and per-material UV density, including repeats. Its checks cover
the largest models, the road under the cameras and all six player paint jobs.
A small repeating texture can put more detail on screen than a large atlas.

The second replays the two drivers at 120 Hz, samples their views every half
second for 36 seconds and measures texels on the closest stationary triangle
in each 1920 × 2160 pane. It accounts for distance and the angle of the surface.
See `target/detail/materials.csv` for the median, 95th percentile and the most
stretched direction. The test allows up to 0.5% of mapped hits above four
pixels per texel by area-equivalent diameter. The rays include surfaces
behind the cars, in front of cutout windows and below the HUD. Check the
actual race for focus, motion, occlusion and readability from the sofa.

### Light the bedroom from its own geometry

The sky, clock and casement face the same way for both players. Sun shadows are
calculated for each camera. Indirect light and reflections come from the room
itself. The same field lights a moving car in both pictures, even when the window
is behind one camera. A thin layer of scuffed plastic sits on the transparent
panels. Its marks stay attached to the casting when the car turns.

The [daylight recipe](../tools/daylight.py) is part of `courses`. From the
Studio Craft Python environment, run `python tools/daylight.py --check` to
compare all three files to a fresh bake. Remove `--check` to regenerate them.
Set `FLOOR_IT_ENGINE` to the patched SDK checkout when using an isolated engine.
The sources and tests of the baker, renderer and split-screen API are included
in the [Thrum patch](../evidence/thrum-engine.patch).

| Output | What the game reads |
| --- | --- |
| `src/daylight.rgba` | Directional sky and reflected daylight in a 192 × 82 × 148 grid. Each cell traces 80 directions with up to three bounces. The open-sun mask also lights the air and covers the room beyond the last shadow cascade. |
| `src/ground.bin` | Short-range occlusion along the boards. The contact tint falls away above the floor. |
| `src/specular.bin` | A 19 × 3 × 15 grid of reflections around the course, each with four roughness levels. A clear ray still sees the live sky. |

Rebuild after moving furniture, changing the window or adjusting the sun.
`scene::bench_sky` and `tools/daylight.py` must agree on elevation and bearing.
The fixed scene excludes moving toys, loose strands and small fittings. During play each camera traces nearby
reflections in its own picture and samples the room's reflection grid for the missing light.
In [photo mode](PERFORMANCE.md) a second view below the boards supplies light from behind
the camera, including moving rivals and their shadows. Tile 17 of `src/surface.rgba` carries slopes,
roughness and coverage from the same oak scan as the boards. Rebuild that tile
with `uv run --offline --script tools/letters.py` when the oak changes. Motion cannot change the baked
indirect light. The box and the workbench use their own lighting.

Use `./dev cargo test --offline -p thrum-lightbake --lib --test it daylight`
from the engine checkout to check colour transfer, occlusion, packing and thread
independence. Run `./dev cargo test --offline -p thrum-game --lib --features play drawn3d::tests -- --test-threads 1`
on a Mac to check both cameras on Metal.

## Evidence and boundaries

### Two people at one Mac

Run `python3 tools/two_seats.py` with Pillow installed after exporting the app. It sends a matching drive to the keyboard, two simulated pads and both mixed layouts. The two camera regions should agree down to compositing noise. The sound must match exactly. It then pulls the only pad out of P2's hands while P1 uses WASD. A new pad ID must get that car back and produce the same drive as a regular pause. The input plans, images, traces and comparison stay in `target/checks/inputs`. This checks the device path under scripted input. Test keyboard rollover, controller pairing, audio on speakers and the feel of the rumble on the actual machines too.

For an isolated SDK comparison, point `FLOOR_IT_ENGINE` at the engine directory used in that build. The offline driving tools will compile that checkout's ride modules. The normal layout needs no variable.

### Pillow Fort on 0.18

The first ramp spans the grid. The launch test in [driving.rs](../tests/driving.rs) holds the stick centred until after landing for all six cars, both slots and both boost choices. All 24 starts clear the scenery. Turning remains up to the driver. The same file tests lifting off, braking, recovery and grip through a long slide.

The [two-lap replay](../evidence/pillow.json) contains the controller readings, recording hashes and chapter frames. Both drivers select cars, race six rivals and return to the grid. The van finishes 0.083 seconds ahead of Button. P2 keeps the trigger released after the rematch. The [camera check](../evidence/seat-check.json) records the change in each half of the screen.

| Bedroom check | What varied | Outcome |
| --- | --- | --- |
| [180 races](../evidence/couch.csv) | 12 grids, three rival speeds and five driving patterns | Both players finished every race. Median time was 89.80 s and median gap was 0.55 s. All eight finished before results in 177 runs. |
| [48 comparisons](../evidence/lines.csv) | Same car on both sides, swapping which driver aims left and which aims right | Each seat won 24. Without boost the driver aiming right won 22 of 24. With boost that fell to 16 of 24. |

The five patterns are easing off in turns, a single boost, repeated boosts, only P1 boosting, and choosing a line around hazards while boosting. In the first table sample, the players take different routes and start boosting at different times. Use the paired sample to compare seats. Even there the race includes traffic, collisions and split routes. These scripts supply coarse stick and pedal readings every 150 ms. They exercise race rules and cannot establish how the triggers feel in a person's hands.

After building the game, run the following from the project root. The comparison uses the same Rust physics and track files as the app. The controller scripts live outside the game.

```sh
PYTHONPATH=tools python3 -c 'from verify import compile_tool; compile_tool("couch", "tools/couch.rs")'
target/checks/couch 12 all > target/bedroom.csv
target/checks/couch 12 swap > target/paired.csv
cmp evidence/couch.csv target/bedroom.csv
cmp evidence/lines.csv target/paired.csv
```

![Button and Special Delivery at the line](finish.png)

### Earlier captures and workshop checks

The House Cup capture predates the 0.18 bedroom changes. The cup check now builds its controller tape from [cup.rs](../tools/cup.rs) because the earlier menu-only replay would leave the cars parked.

**evidence/rebuild.json** records a previous comparison between two builds. Some checks in this directory document earlier playtests. It excludes varying Blender save headers, render noise, video encoders and signatures. **toy-inspection.json**, **motion.json**, **clearance.txt**, **portable.json**, **reimport.json**, **garage.json**, **house-cup.json**, **scrub.json**, **workshop.json**, **six-cars.json** and **kit.json** record the geometry, motion, archive and UI checks. Counts use assembled triangles including shared instances. The validator reports informational limits on animation pointers, so both a real Blender re-import and browser seeks check them.

The old **mixed-pairs.txt** and **race-balance.txt** logs predate manual controls and the stock-car rules. Use the Pillow Fort comparisons above for the current model.

**evidence/camera-response.txt** compares the traffic-induced camera lift on five paired drives. It samples 100 ms changes in a model of the SDK spring at 20, 30, 60 and 120 Hz. Both endpoints must be on the ground. It excludes the first second, terrain height and the rest of the camera rig. This measures a response curve. The signed replays show how much of the route stays visible.

**evidence/driving.txt** compares A presses on a clear straight and through full races. **evidence/recovery.txt** covers 1,080 delayed starts including both seats and all 36 car assignments. Each run holds one driver on the brake for 1.75 seconds. The recovery measure counts a return within five track units before the rival finishes. In **tools/input_proof.py** two 60 Hz runs compare the original presses with a second script that removes in-race X and swaps the short and long presses of A between players. The script checks rendering and both feedback channels. **tools/cadence.py** alternates a one-frame press and a 14-second hold between the two seats. Check **evidence/cadence.json** for the activation and refill frames at four fixed rates. For the tape, findings and limits see [the review log](game-reviews/README.md).

For replay review, watch for the van passing the bedroom ramp, a clear view over the truck bonnet and the turn sign across the bath. The frame function derives one coverage per toy for each camera. Every part shares that camera's pattern. The associated glass follows the same fade. Temporary sparks and beams stay clear of a seated driver. **evidence/pane-coverage.txt** checks omission, stable half coverage and full depth in Metal. **evidence/pane-grade.txt** checks bright paint, dark trim, glass and independent grades.

**evidence/beam-test.json** records each lamp’s extra light on the photo table with the glowing lenses held constant. **evidence/garage-film.json** records the signed executable hash, input trace and photo frames for the [bench tour](../captures/Floor%20It%20-%20Test%20bench.mp4).

**evidence/seat-check.json** measures how much of each split view changes after switching a single camera. **tests/** contains raw controller scripts. To repeat an AppKit check on a temporary display, run `THRUM_OFFLINE=1 python3 tools/window_check.py --full --points 800x450`. It runs through the engine’s background launcher. The driving check looks for both rank stickers and both lap counters at each checkpoint. It also requires feedback from driving, because both controllers can vibrate at the route picker. `tests/window-taps.json` leaves more time between ready and start for real-time streaming. The shorter `tests/quick-taps.json` is still tested in a fixed-clock run. Use `--profile` as well to capture the display-link and frame samples. Run `python3 tools/frame_cost.py target/native-proof-SUFFIX --out evidence/cost.json` on the printed directory. **native.json** counts submissions from the grid to the last on-track checkpoint. **cost.json** reports window callbacks and frame timings from the central 34 seconds of the race. GPU counters can overlap. A virtual display and two scripted controllers cannot establish physical controller pairing, haptic feel or refresh on a real display.
