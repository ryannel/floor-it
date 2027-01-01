"""Use Blender Cycles to test whether all 24 lamps actually illuminate the ground."""

from pathlib import Path
import tempfile
import json
import bpy
import numpy as np

home = Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).name == "Floor It - Garage.blend"
# The material emitters stay on throughout. A dark measurement with only the
# analytic lamps masked separates their contribution from the glowing lenses.
for obj in bpy.data.collections["Photo table"].objects:
    if obj.type == "LIGHT":
        obj.hide_render = True
receipt = []
with tempfile.TemporaryDirectory(dir=home / "target", prefix="photometry-") as tmp:
    path = Path(tmp) / "floor.exr"
    width, height = 176, 336
    u = (np.arange(width) + 0.5 - 0.5 * width) * 8 / height
    v = (np.arange(height) + 0.5 - 0.5 * height) * 8 / height
    x, y = np.meshgrid(u, v)
    for i, sc in enumerate(bpy.data.scenes):
        bpy.context.window.scene = sc
        root = next(o for o in sc.objects if "rack" in o)
        lights = [p for p in root.children_recursive if p.type == "LIGHT"]
        assert len(lights) == 4
        root["brake"] = 1.0
        root["lamps"] = 1.0
        root.update_tag()
        sc.world.color = (0, 0, 0)
        sc.cycles.use_denoising = False
        sc.cycles.samples = 6
        sc.cycles.use_adaptive_sampling = False
        sc.cycles.max_bounces = 1
        sc.cycles.seed = 417
        sc.render.use_persistent_data = True
        sc.render.resolution_x = width
        sc.render.resolution_y = height
        sc.render.resolution_percentage = 100
        cam = sc.camera
        cam.location = (0, 0, 10)
        cam.rotation_euler = (0, 0, 0)
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 8.0
        cam.data.shift_x = cam.data.shift_y = 0
        sc.render.image_settings.file_format = "OPEN_EXR"
        sc.render.image_settings.color_depth = "32"
        sc.render.filepath = str(path)

        def sample(active):
            for light in lights:
                light.hide_render = active != light
            bpy.context.view_layer.update()
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(str(path), check_existing=False)
            try:
                pixels = np.empty(width * height * 4, dtype=np.float32)
                image.pixels.foreach_get(pixels)
                return pixels.reshape(height, width, 4)[:, :, :3]
            finally:
                bpy.data.images.remove(image)

        dark = sample(None)
        for light in lights:
            front = light.data.type == "SPOT"
            side = 1 if light.location.x > 0 else -1
            near = (side * x > 0) & (y * (1 if front else -1) > 1.71)
            residual = sample(light) - dark
            zone = residual[near]
            mean = zone.mean(axis=0)
            peak = np.percentile(zone[:, 0], 95)
            name = "headlight" if front else "brake"
            record = dict(
                car=root.name,
                type=name,
                side="right" if side == 1 else "left",
                mean_rgb=mean.tolist(),
                red_p95=float(peak),
                pixels=len(zone),
            )
            receipt.append(record)
            print("SPILL", root.name, name, side, mean, peak, flush=True)
        sc.render.use_persistent_data = False
assert len(receipt) == 24
for record in receipt:
    red, green, blue = record["mean_rgb"]
    assert record["red_p95"] > 0.0002 and red > 0.0001, record
    if record["type"] == "brake":
        assert red > 5 * green and red > 5 * blue, record
    else:
        assert green > 0.0001 and blue > 0.0001, record
(home / "evidence/beam-test.json").write_text(json.dumps(receipt, indent=2) + "\n")
print("Checked the independent pools from all 24 lamps in Cycles.", flush=True)
