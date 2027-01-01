"""Photograph each actual Blender rig in its own compartment of the toy box."""

import argparse
import sys
from math import cos, sin
from pathlib import Path

import bpy
from mathutils import Vector

# File, empty, side sweep from the nose, elevation, wheel, lamps, f-plane bias, exposure
stills = [
    ("button", "Button", 0.912, 0.581, -0.48, 0.0, 0.43, -0.143),
    ("parcel", "Special Delivery", 0.909, 0.569, 0.56, 0.0, 0.358, -0.23),
    ("comet", "Red Racer", 0.739, 0.521, -0.681, 0.0, 0.352, -0.047),
    ("grape", "Grape Stomper", 0.907, 0.420, -0.674, 0.0, 0.418, 0.031),
    ("tango", "Tangerine", 0.927, 0.575, 0.617, 1.0, 0.438, -0.332),
    ("frank", "Top Dog", 0.867, 0.589, -0.528, 0.0, 0.329, -0.174),
]
base = Path(__file__).resolve().parents[1]
craft = base.parents[1] / "thrum-studio/world-builder/craft"
sys.path.insert(0, str(craft))
sys.path.append(str(craft / ".venv/lib/python3.13/site-packages"))
from thrum_pipeline.asset.fabrication.blender import evaluated_points, frame_subject

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", type=Path, default=base / "captures/portraits")
parser.add_argument("--width", type=int, default=1920)
parser.add_argument("--samples", type=int, default=64)
parser.add_argument("--toys", type=int, nargs="+", default=range(6))
parser.add_argument("--metal", action="store_true")
args = parser.parse_args(
    sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
)
args.out.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
scene.render.resolution_x = args.width
scene.render.resolution_y = round(args.width * 2 / 3)
scene.render.resolution_percentage = 100
scene.render.use_persistent_data = True
scene.cycles.samples = args.samples
scene.cycles.adaptive_threshold = 0.011
scene.cycles.device = "CPU"
if args.metal:
    addon = bpy.context.preferences.addons["cycles"].preferences
    addon.compute_device_type = "METAL"
    addon.refresh_devices()
    for device in addon.devices:
        device.use = device.type == "METAL"
    if any(d.use for d in addon.devices):
        scene.cycles.device = "GPU"
camera = scene.camera
lens = camera.data
lens.type = "PERSP"
lens.dof.use_dof = True
lens.dof.aperture_blades = 9
scene.view_settings.look = "AgX - Medium High Contrast"
rigs = [bpy.data.objects[n] for _, n, *_ in stills]
for root in rigs:
    assert "rack" in root and "lamps" in root


def pose(root, rack, lamps):
    root["rack"] = rack
    root["lamps"] = lamps
    root["distance"] = abs(rack) * 0.777
    root.update_tag()
    bpy.context.view_layer.update()


# A narrow reflector low on the near side brings out hubs and dampers.
# Move the white sources off the broad face of the windscreens.
card = bpy.data.lights.new("Silver card", "AREA")
card.shape = "RECTANGLE"
card.color = (1.0, 0.87, 0.721)
card.size = 5.1
card.size_y = 0.87
fill = bpy.data.objects.new("Silver card", card)
scene.collection.objects.link(fill)
sources = [
    "Long white curtain",
    "Sash",
    "Window",
    "Book pages",
    "Reflection across the room",
]
standard = {name: bpy.data.lights[name].energy for name in sources}


def photograph(k):
    key, label, turn, elevation, rack, lamps, bias, ev = stills[k]
    root = rigs[k]
    pose(root, rack, lamps)
    points = evaluated_points(
        root.children_recursive, bpy.context.evaluated_depsgraph_get()
    )
    target = Vector((points.min(axis=0) + points.max(axis=0)) * 0.5)
    scale = root.scale.x
    offset = root.matrix_world.to_quaternion() @ Vector(
        (-sin(turn) * cos(elevation), cos(turn) * cos(elevation), sin(elevation))
    )
    eye = target + offset * scale * (6.6 if k == 0 else 8.46)
    for name in sources:
        adjust = k in (0, 1, 3, 4)
        strip = name in ("Long white curtain", "Sash")
        bpy.data.objects[name].visible_glossy = not adjust or strip
        bpy.data.lights[name].energy = standard[name] * (
            0.059 if adjust and strip else 1.0
        )
    bpy.data.lights["Sliver of sunlight"].energy = (
        525.0 if k in (0, 1, 3, 4) else 1413.0
    )
    bpy.data.objects["Sliver of sunlight"].visible_glossy = k not in (0, 1, 3, 4)
    card.energy = [151, 169, 63, 276, 147, 67][k]
    fill.location = target + Vector((-1.7, -5.7, 1.31))
    fill.rotation_euler = (target - fill.location).to_track_quat("-Z", "Y").to_euler()
    camera.location = eye
    camera.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    frame_subject(scene, camera, points, fill=(0.887, 0.81))
    lens.dof.focus_distance = (target - eye).length - bias * scale
    lens.dof.aperture_fstop = lens.lens / (91 * scale)
    scene.view_settings.exposure = ev
    scene.render.filepath = str(args.out.resolve() / (key + ".png"))
    print(
        "PHOTO",
        label,
        len(points),
        scene.cycles.device,
        round(lens.lens, 1),
        flush=True,
    )
    bpy.ops.render.render(write_still=True)
    pose(root, 0.0, 0.0)


for index in args.toys:
    photograph(index)
