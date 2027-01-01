"""Component photographs from the six live rigs in the Blender asset library."""

import argparse
import bpy
import sys
from pathlib import Path
from mathutils import Vector

base = Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).name == "Floor It - Garage.blend"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", type=Path, default=base / "captures/details")
parser.add_argument("--width", type=int, default=1680)
parser.add_argument("--samples", type=int, default=72)
parser.add_argument("--toys", type=int, nargs="+", default=range(6))
parser.add_argument("--metal", action="store_true")
opt = parser.parse_args(
    sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
)
opt.out.mkdir(exist_ok=True, parents=True)
# Shooting point, framing centre, focus mark, field width, aperture and exposure.
# The shared garage has +Y toward the grille and +Z up.
shots = [
    (
        "button",
        (-3.419, -1.295, 2.013),
        (-0.361, 0.176, 1.076),
        (-0.337, 0.248, 1.031),
        1.74,
        0.176,
        0.128,
    ),
    (
        "parcel",
        (3.946, -5.24, 2.52),
        (0.18, -0.608, 1.034),
        (0.391, -1.34, 0.73),
        4.072,
        0.159,
        -0.183,
    ),
    (
        "comet",
        (-3.221, -2.889, 3.546),
        (0.0, -0.344, 0.776),
        (-0.08, -0.212, 0.814),
        1.827,
        0.158,
        0.061,
    ),
    (
        "grape",
        (-0.851, 4.47, 0.521),
        (-0.135, 0.807, 0.791),
        (-0.366, 0.78, 0.833),
        2.347,
        0.124,
        0.198,
    ),
    (
        "tango",
        (-2.373, 4.444, 1.299),
        (-0.111, 1.051, 0.398),
        (-0.38, 1.203, 0.538),
        2.181,
        0.143,
        -0.411,
    ),
    (
        "frank",
        (-4.168, 1.971, 2.486),
        (-0.611, 0.271, 0.793),
        (-0.819, 0.326, 0.574),
        3.572,
        0.144,
        0.062,
    ),
]

stage = bpy.data.collections["Photo table"]
paper = bpy.data.materials["Oatmeal paper"]
paper.diffuse_color = (0.042, 0.059, 0.084, 1.0)
paper.roughness = 0.413
mat = paper.node_tree.nodes["Principled BSDF"]
mat.inputs["Base Color"].default_value = paper.diffuse_color
mat.inputs["Roughness"].default_value = paper.roughness
power = {obj.name: obj.data.energy for obj in stage.objects if obj.type == "LIGHT"}


def strip(sc, pos, target, size, energy, tint, glossy=True):
    data = bpy.data.lights.new("Soft card", "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = size
    data.energy = energy
    data.color = tint
    o = bpy.data.objects.new(data.name, data)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()
    o.visible_glossy = glossy
    return o


device_type = "CPU"
if opt.metal:
    addon = bpy.context.preferences.addons["cycles"].preferences
    addon.compute_device_type = "METAL"
    addon.refresh_devices()
    for device in addon.devices:
        device.use = device.type == "METAL"
    if any(d.use for d in addon.devices):
        device_type = "GPU"

for i in opt.toys:
    key, pos, at, focus, span, aperture, ev = shots[i]
    sc = sorted(bpy.data.scenes, key=lambda x: x.name)[i]
    bpy.context.window.scene = sc
    car = bpy.data.objects[sc.name[5:]]
    print("PHOTO", sc.name, car.name, flush=True)
    car["rack"] = [-0.429, 0.43, 0.341, -0.727, 0.234, 0.74][i]
    car["distance"] = 0.431
    car["lamps"] = 1.0 if key == "tango" else 0.0
    car["brake"] = 1.0 if key == "parcel" else 0.0
    car.update_tag()
    bpy.context.view_layer.update()
    night = key in {"parcel", "tango"}
    sc.world.color = (0.043, 0.061, 0.126) if night else (0.183, 0.163, 0.149)
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (
        *sc.world.color,
        1.0,
    )
    for name, value in power.items():
        bpy.data.lights[name].energy = value * (0.235 if night else 0.822)
        bpy.data.objects[name].visible_glossy = not (
            key == "button" and name in {"Bounce", "Skylight"}
        )
    strip(
        sc,
        (0.77, 3.461, 2.933),
        at,
        (3.4, 0.474),
        122 if night else 211,
        (1.0, 0.693, 0.419),
    )
    strip(
        sc,
        (-1.55, -3.16, 2.76),
        at,
        (0.66, 3.67),
        127 if night else 165,
        (0.527, 0.737, 1.0),
    )
    if key == "button":
        strip(
            sc,
            (-0.143, 0.012, 1.258),
            (-0.231, 0.267, 0.941),
            (0.23, 0.18),
            7.9,
            (1.0, 0.841, 0.659),
            False,
        )
        strip(
            sc,
            (0.247, 0.077, 1.093),
            (-0.249, -0.156, 0.92),
            (0.387, 0.243),
            3.611,
            (0.65, 0.698, 1.0),
            False,
        )
        strip(
            sc,
            (-1.763, -0.412, 2.917),
            (-0.635, 0.135, 1.08),
            (0.289, 2.4),
            35,
            (0.56, 0.69, 1.0),
        )
    if key == "grape":
        strip(sc, (-0.11, 2.125, 0.241), at, (1.187, 0.351), 24, (1.0, 0.836, 0.626))
        strip(sc, (0.201, -2.46, 0.248), at, (1.166, 0.502), 61, (0.571, 0.812, 1.0))
    sc.render.resolution_x = opt.width
    sc.render.resolution_y = round(opt.width * 2 / 3)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False
    sc.view_settings.exposure = ev
    sc.cycles.samples = opt.samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.device = device_type
    camera = sc.camera
    lens = camera.data
    camera.location = pos
    axis = Vector(at) - camera.location
    camera.rotation_euler = axis.to_track_quat("-Z", "Y").to_euler()
    lens.lens = lens.sensor_width * axis.length / span
    lens.dof.use_dof = True
    lens.dof.focus_distance = (Vector(focus) - camera.location).dot(axis.normalized())
    lens.dof.aperture_blades = 9
    lens.dof.aperture_fstop = aperture * 7.5
    sc.render.filepath = str((opt.out / (key + ".png")).resolve())
    bpy.ops.render.render(write_still=True, scene=sc.name)
