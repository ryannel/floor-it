# Floor It! • Review log

All commands run from the game folder, with the local Thrum Studio checkout available as described in [the build guide](../BUILD.md). This standalone project has no Git revision. The build identifier is the first 12 hex digits of the executable's SHA-256. Run `shasum -a 256 "Floor It.app/Contents/MacOS/floor-it"` to identify a local copy.

## One more race

[Pillow Fort review](pillow-fort.md) follows the two people on the couch from first launch through the rematch and records the changes after each run.

## Reaching each part

- Open `Floor It.app` and use both controllers in the toy box. Use the on-screen prompts for the test bench, the return to the tray and ready. Ready both seats to reach **Pick a route**. Select a room or **House Cup**. Pause during a race and resume. Results appear when both players finish.
- With a built, signed game, `python3 tools/verify.py` exercises both inputs, the garage, camera changes, pause, recovery and simultaneous play. `python3 tools/rebuild.py cup` runs all five rounds. `python3 tools/rebuild.py demo film` records the test bench, the two-lap bedroom race and the tour of the other rooms from both seats. These commands refresh local evidence.
- The [review folder](2027-01-01-house/) stores the exact V8 inputs, a 60 Hz [capture plan](2027-01-01-house/plan.json), observations, [before clip](2027-01-01-house/before.mp4) and raw simulation summaries. To repeat the input test, create a fresh output directory and run the command below. Frame numbers are zero-based. The clip begins on frame 199.

```sh
export THRUM_OFFLINE=1
review=docs/game-reviews/2027-01-01-house
out="$(mktemp -d)"
"Floor It.app/Contents/MacOS/floor-it" --thrum-fixed "$out/frames" \
  --thrum-shot-size 960x564 --thrum-capture-plan "$review/plan.json" \
  --thrum-pad-script "$review/pads.json" --thrum-pad-trace "$out/readings.jsonl" \
  --thrum-listen "$out/mix.wav"
```

## Coverage

| Part | Files | Judged for | Build | Date | How it was seen | Report |
|---|---|---|---|---|---|---|
| Toy box | `src/display.rs`, `src/race.rs` | first choices, legibility, two seats | `fdebd270facf` | 2027-01-01 | opening, controller trace and changing kits | [House review](2027-01-01-house.md) |
| Test bench | `src/bench.rs`, `src/car.rs`, `src/suspension.rs` | mechanical detail and control discovery | `fdebd270facf` | 2027-01-01 | rolling road, day and dusk, six cockpit views | [House review](2027-01-01-house.md) |
| Pick a route | `src/display.rs`, `src/track.rs` | track previews, invitation to try each fork | `fdebd270facf` | 2027-01-01 | controller recording and map transitions | [House review](2027-01-01-house.md) |
| Pillow Fort | `src/race.rs`, `src/scene.rs`, `tools/paths.py` | first turn, launches, paw, ruler and passing | `fdebd270facf` | 2027-01-01 | full race, repeated inputs, mixed pairs | [House review](2027-01-01-house.md) |
| Breakfast Dash | `src/race.rs`, `tools/rooms.py` | risk under the furniture, use of speed | `fdebd270facf` | 2027-01-01 | two cameras, cup and pairs | [House review](2027-01-01-house.md) |
| Dandelion Downs | `src/race.rs`, `tools/rooms.py` | grip, room scale and fork | `fdebd270facf` | 2027-01-01 | two cameras, cup and pairs | [House review](2027-01-01-house.md) |
| Up & Away | `src/race.rs`, `src/effects.rs`, `tools/rooms.py` | vertical steering, gates and visibility | `fdebd270facf` | 2027-01-01 | flight, cockpit, cup and pairs | [House review](2027-01-01-house.md) |
| Bubble Rapids | `src/race.rs`, `src/effects.rs`, `tools/rooms.py` | water, ducks, cup finale | `fdebd270facf` | 2027-01-01 | two cameras, cup and pairs | [House review](2027-01-01-house.md) |
| House Cup | `src/race.rs`, `tools/house_cup.py` | room transitions, scoring, rematch | `fdebd270facf` | 2027-01-01 | five rounds and tied points tests | [House review](2027-01-01-house.md) |
| Pause and results | `src/display.rs`, `src/race.rs`, `src/lib.rs` | control reminders, rematch, judging a finish | `fdebd270facf` | 2027-01-01 | reconnection, race finish and cup standings | [House review](2027-01-01-house.md) |

No live two-person observation or physical rumble evaluation is claimed. The pad tests use complete input events, including disconnects. The signed executable renders and mixes its own sound. Videos replay at their requested frame rate and do not measure display performance.
