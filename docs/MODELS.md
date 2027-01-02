# Floor It! • Six cars

Import a GLB at the top level of the zip as one scene. Preserve the named nodes, instances and animation. Textures travel with each file. Play **Rolling road** or **Open panels** for four seconds. Use the neutral pose at time zero with your own controls.

| ID | Model | File | Triangles | Moving panels |
| ---: | --- | --- | ---: | --- |
| 0 | Button | button.glb | 23,719 | Bonnet, Left door, Right door, Drop boot |
| 1 | Special Delivery | parcel.glb | 23,362 | Bonnet, Left door, Right door, Left cargo door, Right cargo door |
| 2 | Red Racer | comet.glb | 14,759 | Engine cowling |
| 3 | Grape Stomper | grape.glb | 23,053 | Tailgate, Bonnet, Left door, Right door |
| 4 | Tangerine | tango.glb | 18,601 | Front boot, Left scissor door, Right scissor door, Engine cover |
| 5 | Top Dog | frank.glb | 20,527 | Mustard lid |

The Z axis points toward the rear, +Y points up and +X is the driver's right. The floor is at Y = 0. Keep one uniform scale on the root. These toys are authored in game units. At tabletop scale a useful starting point is 0.0254 metres per unit.

## Lights and glass

Choose a renderer that supports alpha blending on glass. Use a studio environment or a large side light to pick out scuffed enamel and chrome. The headlights and brake lights are real lights. Their channels use [punctual lights](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_lights_punctual/README.md) and [animation pointers](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_animation_pointer/README.md). A viewer without pointer playback may leave the lenses and lights dark. Blender can play the whole clip. Tangerine also has hinged buckets.

## Drive it yourself

**mechanics.json** gives neutral hub positions, tyre radii, steering limits, travel, mounts, exhaust outlets and the sprung pivot in local coordinates. The four corners always run FL, FR, RL, RR. A positive travel value compresses a spring. The clip is a recording. To use live inputs, stop the animation mixer and drive the nodes from a fixed step.

### Bodywork

Each entry in `joints` names a child of **Sprung chassis**. The mesh origin is the pivot. The pins sit inside the panel seams. Tangerine’s scissor doors turn on recessed ball joints. Leave its translation at `pivot` and rotate its local frame. Clear windows belong to the moving leaf. Keep all children attached.

Use a slider value u from 0 to 1. For each turn, clamp (u − start) / (end − start) to [0, 1]. For two-stage hinges, smooth that fraction with t²(3 − 2t). Multiply by `radians` and rotate about `axis`. Multiply the local quaternions in listed order. The first swing carries the second pivot with it. For Top Dog’s three shafts, use continuous rolling distance divided by the front tyre radius, times the signed `ratio` in radians. A wrapped wheel angle resets the teeth when the tyre completes a turn.

### Drive train

The included Rust files are the game's four-contact solver, the generated car dimensions and a rolling-road example. They only need the Rust standard library. Run these commands from the extracted directory with Rust 2024 edition support.

```sh
rustc --edition 2024 -O --crate-name thrum --crate-type=rlib tools/rig_sdk.rs -o libthrum.rlib
rustc --edition 2024 --test src/suspension.rs --extern thrum=libthrum.rlib -o corner-tests
./corner-tests
rustc --edition 2024 -O tools/roll.rs --extern thrum=libthrum.rlib -o rollers
./rollers 3 > grape.csv
```

Change the final number to the ID above. Each run produces 97 rows at 24 fps. Each row after the first advances five 120 Hz physics steps. Use the example's Road input to supply your four road heights measured relative to the local tyre plane, forward speed, turn rate, normalized rack, lateral acceleration, braking and lamp state. Set flying while clear of the ground, then pass the downward impact speed as touchdown for one tick. World motion and collision detection belong to the host game.

- Apply heave, pitch and roll to **Sprung chassis** around the pivot. Use the rotation product X(pitch) × Z(roll) and subtract the rotated pivot from its neutral position before adding heave.
- Move the four **hub** nodes vertically to the solver's wheel heights. Rotate **knuckle** around Y by steering_angle. Rotate **tyre** about X by the negative spin angle, retaining the initial left-side mirror and the original scale.
- Aim each **coilover** from its hub attachment to its moving top mount. Scale only its Y by the new span. Aim the **lower link** from its body mount to its outer joint, with the length along X. The rig's neutral left links face the opposite way to the right ones. All four links and coils use unit-length source meshes.
- The **Steering wheel** local rotation is X(−0.55) × Z(−1.83 × rack) in radians. To upgrade a close shot, swap only its mesh for **detail/handwheel.glb** and scale the new geometry by closeup_grip_radius. Keep the existing transform and animation. That optional 1,646-triangle part is separate from the table.
- Tangerine raises its buckets by rotating about local X through 0.735 radians. Use the solver’s lift fraction.
- The `lamps` sample powers the front lights. The `tail` sample combines the steady red running lights with the brake pedal. It rises from 0.26 to 1 under full braking with the lights on. The brake lights also work when the headlights are off. Use the sample for lens emission and its square for the light intensity.

The **SHA256SUMS.txt** file lists all supplied files except itself. The ZIP contains the rebuilt geometry. The separate reference meshes live under **art/tripo** and are used for measurement.
