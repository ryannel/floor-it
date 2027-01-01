# Floor It! • The visitors

These six little challengers live in the bedroom. The player tray has six other toys. Here the visitors have the same suspension, brakes, light channels and steering mounts. Each one can already take its inputs from a player or from the racing driver in the game.

Open **Floor It - Visitors.blend** in Blender 5.2 or import a GLB at the top level of the package. The packed Blender scene contains the six editable castings together. Select a car's root empty to find its controls in Custom Properties. Set an `open_` control between 0 and 1, or change the distance, rack, body and corner controls. The GLBs contain **Rolling road** and **Open panels** animation clips. Play them separately. Software support for animated light intensity and material emission varies.

| ID | Toy | Moving details | Listen for |
|---|---|---|---|
| 0 | Skipper | Wide buggy with a lifting bonnet and spare wheel on the back | A raspy little engine |
| 1 | Scoops | Ice cream van with two front doors, split back doors and a bell | The bell as it passes |
| 2 | Orbit | Space racer with a lifting bubble canopy | A miniature fly-by |
| 3 | Chomp | Monster truck with a snapping jaw and roof hatch | A toy dinosaur roar |
| 4 | Cabbie | Saloon with two doors, bonnet and boot | Two short horn beeps |
| 5 | Whistle | Wind-up locomotive with a firebox and turning key | A winding rattle with a puff of steam |

**mechanics.json** supplies the wheel, shock and hinge locations in metres. Forward is −Z, up is +Y and right is +X. Front left, front right, rear left and rear right are abbreviated FL, FR, RL and RR. See **audio** for the mono pass sounds and **portraits** for the workshop views. The visual references and provider jobs stay outside this pack.

## Replay the test stand

From the extracted folder, use Rust 1.100.1 or later with the included Thrum suspension module. The first command builds the small subset used by this test.

```sh
rustc --edition 2024 -O --crate-name thrum --crate-type=rlib tools/rig_sdk.rs -o libthrum.rlib
rustc --edition 2024 -O --cfg guests tools/roll.rs --extern thrum=libthrum.rlib -o rollers
./rollers 3
```

Choose the last number from the table. The output covers 97 samples at 24 frames per second, with five physics steps between samples. **checks** contains the Blender import results, mechanical clearance sweeps and the moving-wheel checks from race telemetry. **SHA256SUMS.txt** lists the contents of the pack.
