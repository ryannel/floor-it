# Reviewing the toy workshop

Run `python3 tools/rebuild.py workshop` after the Blender outputs exist. It runs the plate from disk, uses the actual six GLBs and tests again from the extracted ZIP.

- **evidence/workshop.json** records each model, preview film and its manual pose checks. Widths range from 320 to 1,920 pixels. The run rejects a browser error or a network request. A missing model must leave the still comparisons available.
- **evidence/scrub.json** compares playback, reverse seeking and endpoints with the GLB keyframes. It checks transform and light channels independently.
- **evidence/reimport.json** records a second interpretation of the same files by Blender. The rigid travel, spin and lamps must agree with the 97 samples for each toy.
- **evidence/kit.json** records the final archive size, hash and extraction checks. This is a local review tool. No telemetry or online viewer is needed.

Each car has a movable cut plane. The browser test checks its position and direction, confirms every model surface follows it while the floor stays intact, and verifies that the original materials return. The plane stays at the same depth in manual mode.

For a quick visual pass, use Grape Stomper's exposed coils and Tangerine's hinges. Compress just FL on the truck, then try the opposite corner. Switch to the wedge, select dusk and turn on the headlamps. The bucket doors and beams should rise together. Leave manual pose, then scrub backwards to confirm that the original motion takes over.
