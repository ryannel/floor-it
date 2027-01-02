# Floor It! • Toy workshop

Open [Floor It Workshop.html](Floor%20It%20Workshop.html) locally. Keep the adjacent folders together. The workshop loads the car geometry, pictures and clips from disk. It makes no network requests.

![The six castings](captures/toybox.png)

## Start with a car

Pick a toy and open **Portrait** to see it in the tray. **Details** takes you closer to features like [Button’s steering wheel](captures/details/button.png), [Grape Stomper’s axle](captures/details/grape.png) and [Tangerine’s pop-up lamps](captures/details/tango.png). Use **Compare** to switch between matching views of the Tripo casting and the rebuilt car. In **3D test** drag to orbit and zoom to check the interior. Scrub or play the bench cycle. Choose **Pose by hand** to steer, roll or compress the four springs separately. Choose **Cutaway** to look through one side while the mechanism moves. Drag **Cut depth** or press **Flip** for the other side. On Grape Stomper, try 29% depth at frame 33 for a good look at the coils. **Suspension only** removes the whole shell. Try **Dusk** with the lights on. **Back to clip** restores the frame you left. Switch on wireframe to see where the triangles went. If the browser cannot create a WebGL context, the captured views and rolling-road clips still work.

The **Blender rigs** link opens the [six-car garage](art/blender/Floor%20It%20-%20Garage.blend). **Animated scene** gives you the selected car on its rolling road. Open [the assembled tray](art/blender/Floor%20It.blend) in Blender for the editable cars. The six movies are joined in the [rolling-road film](captures/Floor%20It%20-%20rolling%20road.mp4).

| Car | Blender | GLB | Reference | Race | Articulated | Side overlap |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Button | [Open](art/blender/rolling/button.blend) | [button](art/rigged/button.glb) | 239,886 | 19,057 | 23,719 | 95.6% |
| Special Delivery | [Open](art/blender/rolling/parcel.blend) | [parcel](art/rigged/parcel.glb) | 230,306 | 18,589 | 23,362 | 93.8% |
| Red Racer | [Open](art/blender/rolling/comet.blend) | [comet](art/rigged/comet.glb) | 230,666 | 11,880 | 14,759 | 91.2% |
| Grape Stomper | [Open](art/blender/rolling/grape.blend) | [grape](art/rigged/grape.glb) | 444,692 | 19,662 | 23,053 | 94.3% |
| Tangerine | [Open](art/blender/rolling/tango.blend) | [tango](art/rigged/tango.glb) | 229,042 | 15,110 | 18,601 | 92.6% |
| Top Dog | [Open](art/blender/rolling/frank.blend) | [frank](art/rigged/frank.glb) | 335,666 | 15,492 | 20,527 | 91.6% |
| **Six cars** | | | **1,710,258** | **99,790** | **124,021** | |

The race uses a latched shell and omits the small parts behind closed panels. The GLB, Blender and test bench carry the complete mechanisms. These totals count every visible instance of a mesh, including all four corners, the interior and the glass. Overlap is intersection divided by union of the filled side silhouettes. It measures the outline, so it cannot tell you whether the paint, wheels or cockpit look right. Check those by eye in Compare.

## Open a panel

In **3D test** choose **Open all**. With one panel the button reads **Open panel**. Drag any slider to move just that part. **Reset pose** latches everything. The control names below are the Blender properties. Set any of them from 0 to 1 on the car root.

| Toy | Controls | Try it |
| --- | --- | --- |
| Button | `open_bonnet`, `open_left`, `open_right`, `open_boot` | Open the front door and look through the sill. The boot drops down at the back. [Closed](captures/open/button-shut.png) · [Open](captures/open/button-open.png) · [Detail](captures/open/button-detail.png) |
| Special Delivery | `open_bonnet`, `open_left`, `open_right`, `open_rear_left`, `open_rear_right` | Look under the van to follow both elastic bands around the baseplate. Open the cab and cargo doors to see how they clear the bands. [Closed](captures/open/parcel-shut.png) · [Open](captures/open/parcel-open.png) · [Detail](captures/open/parcel-detail.png) |
| Red Racer | `open_bonnet` | Raise the curved cowling above the six polished intake trumpets. [Closed](captures/open/comet-shut.png) · [Open](captures/open/comet-open.png) · [Detail](captures/open/comet-detail.png) |
| Grape Stomper | `open_tailgate`, `open_bonnet`, `open_left`, `open_right` | Lower the tailgate while the rear suspension is compressed. [Closed](captures/open/grape-shut.png) · [Open](captures/open/grape-open.png) · [Detail](captures/open/grape-detail.png) |
| Tangerine | `open_bonnet`, `open_left`, `open_right`, `open_engine` | Follow the doors as they swing out and then lift. The front compartment holds a spare. The engine is behind the seats. [Closed](captures/open/tango-shut.png) · [Open](captures/open/tango-open.png) · [Detail](captures/open/tango-detail.png) |
| Top Dog | `open_bonnet` | Lift the mustard lid, then drag Roll to mesh the three gears. [Closed](captures/open/frank-shut.png) · [Open](captures/open/frank-open.png) · [Detail](captures/open/frank-detail.png) |

## Move a car in Blender

For one editable car, open [the garage](art/blender/Floor%20It%20-%20Garage.blend) and choose a car from Blender’s Scene menu. Its root is already selected. Press F12 to see it on a neutral photo table. Each toy is also a collection asset with a thumbnail. To bring one into another project, choose **File → Append**, open the garage, then **Collection** and the car’s name. Disable **Instance Collections** for direct access to the controls. This leaves the photo table and camera behind. The tyres sit at ground level. Move the car by its root and use uniform scale. Blender uses +Y forward and +Z up.

In the tray, select the empty bearing the car's name in the Outliner. Open Object Properties → Custom Properties. For a first test, set **lamps** on Tangerine, turn **rack** on Button, or compress **travel_FL** on Grape Stomper. The tray file has manual controls. The individual rolling-road files already have keys on these controls. Play those files at 24 fps.

| Property | Action |
| --- | --- |
| rack | Steer the inner and outer wheels through different angles. The little steering wheel turns too. |
| distance | Roll in play metres. Each tyre turns according to its own radius. |
| travel_FL, travel_FR, travel_RL, travel_RR | Move just that hub. The shock and lower link change their angle and length with it. Positive travel compresses the suspension. |
| ride | Raise the body. For level ground, offset all four travels by the opposite amount within their limits. |
| pitch, roll | Rotate the body around its sprung pivot, in radians. |
| lamps | Switch on the headlamps and steady red tail lights. Tangerine also raises its lamp buckets. |
| brake | Brighten the rear lenses and cast red light behind the car, even with the headlamps off. |

Use Rendered view or F12 to judge glass, enamel, reflections and light spill. All textures are packed. The open cars deliberately keep their cockpits exposed. Red Racer has a small windscreen and Top Dog has an open seat behind the mustard.

## What runs where

The game samples the road under each corner at 120 Hz. Spring compression, contact load, steering, roll, pitch, braking and landing feed both the vehicle pose and the handling. The controls in the editable Blender rig use constraints and drivers. The rolling-road files replay a recorded run of that solver, so they also work without installing a simulation plug-in.

The GLBs contain **Rolling road** and **Open panels**. Each takes four seconds with 97 samples including both endpoints. They carry the suspension parts as rigid nodes, the wheel turns and the body motion. Physics lives in the game. A GLB player replays the motion. Forward is −Z, up is +Y, and the ground is Y = 0. Keep the node hierarchy when importing.

The headlamps and brake lights use [KHR_lights_punctual](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_lights_punctual/README.md). [KHR_animation_pointer](https://github.com/KhronosGroup/glTF/blob/main/extensions/2.0/Khronos/KHR_animation_pointer/README.md) animates intensity and lens emission. Some viewers only play the transform channels. Use the workshop or Blender to check the full set.

The [lighting measurements](evidence/beam-test.json) cover all 24 lamps. With the glowing lenses held constant, Cycles measured the extra light from each individual bulb on the floor of the photo table.

## Up close

The game uses a [detailed steering wheel](assets/moving/handwheel.glb) when a player enters the cabin. It has a yellow alignment stripe, stitches and an enamel horn. The shared 1,646-triangle part replaces the smaller steering wheel for that car. The standard six GLBs and the Blender scenes use the lighter wheel counted above.

To use the close-up wheel in another scene, keep the existing steering node and animation. Replace just its mesh. The replacement is centred at the hub with the grip in the XY plane, the horn facing +Z and the rim centreline at unit radius. Scale its geometry uniformly by the value for your car.

| Button | Special Delivery | Red Racer | Grape Stomper | Tangerine | Top Dog |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.119 | 0.112 | 0.139 | 0.103 | 0.082 | 0.099 |

In the game, choose **RT** in the toy box to put the selected car on the rollers. Tap **LT** to sit inside. Hold **A** to drive the rollers. Click the right stick for dusk. Tap **Y** to turn on the headlamps and light the dials. Release **A** to see the brake lamps. Try **X** to lift each platform while you watch the horizon move through the glass.

## From reference to casting

Each toy started as a separate Tripo model made from the approved turnaround. I sampled its shape with orthographic rays. I then built new cross sections, openings, fenders, cockpit parts, mechanics, wheels, glass and lamps in Python. The generator uses the measurements and the drawings as guides. The game meshes contain new topology. The original scan can differ where the build needs room for wheel travel, a real cockpit or a hinge. For example, Top Dog’s exhausts turn toward the rear and the open wheels on Red Racer leave space for the suspension.

The race set uses 94.17% fewer triangles than the six reference meshes. The set with opening panels uses 92.75% fewer. The fit check tests the assembled models against the corrugated dividers in Blender and the game. It turns both front wheels through nine positions on each car, including the limits of the selection animation.

The workshop references, Tripo output and rendered comparisons belong with this private project. The bundled viewer includes the [Three.js licence](captures/compare/ui/THREE-LICENSE.txt).
