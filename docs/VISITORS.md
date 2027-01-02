# Floor It! • The visitors

The fourteen visitors each have an animated GLB and a portrait. The player tray has six other toys. Here the visitors have the same suspension, brakes, light channels and steering mounts. Each one can already take its inputs from a player or from the racing driver in the game.

Open **Floor It - Visitors.blend** in Blender 5.2 or import a GLB at the top level of the package. The packed Blender scene contains the first six castings in the table. Select a car's root empty to find its controls in Custom Properties. Set an `open_` control between 0 and 1, or change the distance, rack, body and corner controls. The GLBs contain **Rolling road** and **Open panels** animation clips. Play them separately. Software support for animated light intensity and material emission varies.

| ID | Toy | Moving details | Listen for |
|---|---|---|---|
| 0 | Skipper | Wide buggy with a lifting bonnet and spare wheel on the back | A raspy little engine |
| 1 | Scoops | Ice cream van with two front doors, split back doors and a bell | The bell as it passes |
| 2 | Orbit | Space racer with a padded cockpit and lifting bubble canopy | A miniature fly-by |
| 3 | Chomp | Two cab doors with steps to a central seat, a roof hatch and a snapping jaw | A toy dinosaur roar |
| 4 | Cabbie | Saloon with two doors, bonnet and boot | Two short horn beeps |
| 5 | Whistle | Wind-up locomotive with a firebox and turning key | A winding rattle with a puff of steam |

| ID | Toy | Moving details |
|---|---|---|
| 6 | Five Alarm | Cab doors, bonnet, ladder and rear walking beams |
| 7 | Static | RC canopy and aerial |
| 8 | Matchstick | Cab doors and decklid. The exposed V8 has a belt-driven blower, three throttle plates and a four-into-one exhaust on each bank. |
| 9 | Kickflip | Steering trucks and tongue |
| 10 | Dodgem | Sprung pennant |
| 11 | Sunset | Four doors, bonnet and liftgate. Two belts hold the suitcase to the roof rails and two secure the bedroll to the crossbars. |
| 12 | Splinter | Bonnet and pennant |
| 13 | Blue Streak | Four doors, bonnet and boot. The wing rises with the boot lid while the tail lights stay in the rear quarters. |

**mechanics.json** supplies the wheel, shock and hinge locations in metres. Forward is −Z, up is +Y and right is +X. Front left, front right, rear left and rear right are abbreviated FL, FR, RL and RR. See **audio** for the mono pass sounds and **portraits** for the workshop views. The visual references and provider jobs stay outside this pack.

## Replay the test stand

The `lamps` sample powers the front lights and `tail` controls the red rear lenses. With the headlights on, `tail` is 0.26 at rest. Full braking raises it to 1 whether the headlights are on or off. The exported rigs use the square of this value for the light cast behind the car.

From the extracted folder, use Rust 1.100.1 or later with the included Thrum suspension module. The first command builds the small subset used by this test.

```sh
rustc --edition 2024 -O --crate-name thrum --crate-type=rlib tools/rig_sdk.rs -o libthrum.rlib
rustc --edition 2024 -O --cfg guests tools/roll.rs --extern thrum=libthrum.rlib -o rollers
./rollers 3
```

Use the toy’s ID as the last argument to `rollers`. The output covers 97 samples at 24 frames per second, with five physics steps between samples. **checks** contains the Blender import results, mechanical clearance sweeps and the moving-wheel checks from race telemetry. **SHA256SUMS.txt** lists the contents of the pack.
