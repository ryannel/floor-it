# Rolling the collection through a corner

The little red truck should fit its tyres as closely with the rear axle twisted as it does on the shelf. Button should steer all the way into a slide without the front tyre cutting into the floor of its cabin. These are the checks behind the twenty cars.

## What moved

The race has a minimum steering lock of 0.397 radians. Some of the authoring tools still used a smaller value from the first measurements. The inner and outer wheels also turn through different angles. A rack position by itself is insufficient to replay a turn.

We kept the race dimensions and steering response. The wheels have their full movement. The clearances come from shaping the hidden returns around the wheel openings, recessing the bearings and adjusting the fittings. Five Alarm's rear wings have a rolled edge so the arch still looks snug over the axle at rest. The updated [fit check](pumper-fit.json) measures that gap and checks the joint below the bonnet and the space behind the cab. The wider workshop sweep also revealed a pinch in Skipper's luggage well.

## Same poses before and after

The separate asset review archived 27,303 poses from `746e609`. Replaying its wheel matrices against the exported chassis and uprights gives 111,870 wheel positions. The truck has six wheels. The table counts a contact once per wheel, pose and part, independent of how many triangles meet.

| Toy | Contact | Original | Revised |
| --- | --- | ---: | ---: |
| Button | Body | 10 | 0 |
| Scoops | Body | 10 | 0 |
| Orbit | Body | 35 | 0 |
| Five Alarm | Body | 57 | 0 |
| Sunset | Body | 2 | 0 |
| Chomp | Hub | 18 | 0 |
| Static | Hub | 78 | 0 |
| Kickflip | Hub | 468 | 0 |

All twelve other toys stayed clear in that replay. These are deliberately stressful samples. The counts give no estimate of contact frequency during a race. The archived matrices belong to the separate inspection. The tests below run from the checked-in recipes and the actual solver and generate fresh poses on the current road.

## Repeat the checks

Use the [authoring setup](../docs/BUILD.md) and provision the local SDK first. Run `python3 tools/rebuild.py models` to check the assembled castings and create both sets of rigs. Run `python3 tools/rebuild.py playtest` for current [starter](motion.json) and [visitor](guest-motion.json) motion sweeps. The road can change the number of poses in those reports.

The portable animation uses all four knuckle angles from the race solver. Blender re-imports the GLBs and evaluates each local steering axis, tyre spin, suspension and lights at 97 samples per toy. Kickflip has an extra check that the front and rear trucks oppose one another. The [six starter](reimport.json) and [fourteen visitor](guest-import.json) results retain the greatest error found anywhere in each clip. During a motion test it is quite normal to finish with the wheels pointing straight ahead.
