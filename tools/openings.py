"""Photograph real moving parts from the same asset-browser collections as the game."""

import argparse
from math import cos, sin, pi
from pathlib import Path
import sys
import bpy
from mathutils import Vector

home = Path(__file__).resolve().parents[1]
assert Path(bpy.data.filepath).name == "Floor It - Garage.blend"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--out", type=Path)
parser.add_argument("--width", type=int)
parser.add_argument("--samples", type=int)
parser.add_argument("--toys", type=int, nargs="+", default=range(6))
parser.add_argument("--frames", type=int, nargs="+")
parser.add_argument("--film", action="store_true")
opt = parser.parse_args(
    sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
)
addon = bpy.context.preferences.addons["cycles"].preferences
if "METAL" in {x[0] for x in addon.get_device_types(bpy.context)}:
    addon.compute_device_type = "METAL"
    addon.refresh_devices()
    for device in addon.devices:
        device.use = device.type == "METAL"
metal = any(d.use and d.type == "METAL" for d in addon.devices)
frames = [0, 51, 110] if not opt.film else range(120)
dest = opt.out or home / ("target/lids" if opt.film else "captures/open")
dest.mkdir(exist_ok=True, parents=True)
# Position, look-at, horizontal field, arc about the focus, then the detail shot.
plans = [
    (
        "button",
        ((-5.1, 1.98, 1.82), (-0.081, 0.781, -0.012), 3.913, -0.546),
        ((-1.446, 3.54, -3.24), (0, 0.891, -0.864), 2.245, 0.469),
    ),
    (
        "parcel",
        ((-0.946, 1.907, 5.761), (0, 1.05, 0.787), 4.384, 0.465),
        ((0.162, 1.365, 4.441), (0, 0.874, 1.03), 2.211, -0.214),
    ),
    (
        "comet",
        ((-3.83, 2.569, -3.61), (-0.035, 0.845, -0.141), 4.387, -0.47),
        ((1.821, 3.93, -2.337), (0, 0.848, -0.793), 2.247, 0.545),
    ),
    (
        "grape",
        ((2.231, 3.751, 5.841), (0, 1.134, 0.318), 5.583, -0.561),
        ((-1.31, 5.24, -3.01), (0, 1.482, -0.94), 2.658, -0.539),
    ),
    (
        "tango",
        ((-4.918, 2.314, -2.81), (0, 0.826, -0.061), 4.256, 0.528),
        ((-1.766, 5.631, 2.911), (0, 0.86, 0.873), 2.159, -0.499),
    ),
    (
        "frank",
        ((-4.341, 3.194, -1.97), (0, 1.15, -0.012), 5.838, -0.628),
        ((1.463, 4.118, 0.785), (0, 1.073, -0.492), 2.393, 0.492),
    ),
]


def up(v):
    x, y, z = v
    return Vector((x, -z, y))


def smooth(t):
    x = min(1.0, max(0.0, t))
    return x * x * (3 - 2 * x)


def position(k, key, n):
    if (k, key) in {(0, "bonnet"), (3, "bonnet"), (4, "engine")}:
        return smooth((n - 65.0) / 33)
    delay = {
        "rear_right": 12,
        "rear_left": 22,
        "left": 10,
        "right": 17,
        "tailgate": 14,
        "bonnet": 14,
        "boot": 27,
    }
    if k == 1 and not key.startswith("rear"):
        return 0.0
    if k == 3 and key in ("left", "right"):
        return 0.0
    if k == 4 and key == "bonnet":
        return 0.0
    return smooth((n - delay[key]) / (36 if k == 4 else 29))


def playroom():
    craft = home.parents[1] / "thrum-studio/world-builder/craft"
    sys.path[:0] = [str(home / "tools"), str(craft)]
    sys.path.append(str(craft / ".venv/lib/python3.13/site-packages"))
    import cardstock as stock

    table = bpy.data.collections["Photo table"]
    table.objects["Matte paper"].hide_render = True
    stage = stock.Stage(home / "target/bake", finish=stock.shader)
    stage.active = table
    a = stock.Assembly("On the floor")
    stock.dressing(a, props=False)
    for x, z, r, col in (
        (-1.153, -2.61, 0.422, 0xF5AB15),
        (1.463, 2.873, 0.59, 0x2F6591),
        (0.874, 2.41, 0.349, 0xFFBD2C),
    ):
        stock.star(a, (x, -0.109, z), r, 0.77, stock.cream)
        stock.star(a, (x, -0.102, z), r * 0.74, 0.77, stock.sw("Star", col, 0.724))
    stock.part(a, stock.crayon, (2.75, 0.063, -1.87), stock.rot_y(0.61))
    stage.place(a, at=(0.0, 0.135, 0.0))
    from dyno import playroom as surround

    room = stock.Assembly("Window and books")
    surround(room)
    props = stage.place(room, at=(0.0, 0.953, 0.0))
    props.visible_shadow = False
    sun = bpy.data.lights.new("Morning", "SUN")
    sun.energy = 5.1
    sun.angle = 0.101
    sun.color = (1.0, 0.693, 0.405)
    o = bpy.data.objects.new(sun.name, sun)
    table.objects.link(o)
    o.rotation_euler = Vector((-1.0, -0.66, -0.881)).to_track_quat("-Z", "Y").to_euler()
    for name, power in (
        ("Skylight", 332),
        ("Bounce", 189),
        ("Edge", 141),
        ("Strip", 261),
    ):
        bpy.data.lights[name].energy = power


playroom()

for k in opt.toys:
    name, wide, macro = plans[k]
    sc = sorted(bpy.data.scenes, key=lambda x: x.name)[k]
    bpy.context.window.scene = sc
    car = bpy.data.objects[sc.name[5:]]
    sc.render.resolution_x = opt.width or (1344 if opt.film else 1740)
    sc.render.resolution_y = round(
        sc.render.resolution_x * (9.0 / 16.0 if opt.film else 2.0 / 3.0)
    )
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False
    sc.render.use_persistent_data = True
    sc.cycles.samples = opt.samples or (13 if opt.film else 48)
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.device = "GPU" if metal else "CPU"
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 4
    sc.cycles.sample_clamp_indirect = 7
    sc.cycles.seed = 628
    cam = sc.camera
    if k == 1:
        # The van's small service lamp catches the paper bands in the load bay.
        bulb = bpy.data.lights.new("Rear courtesy light", "POINT")
        bulb.color = (1.0, 0.693, 0.414)
        bulb.energy = 1.537
        bulb.shadow_soft_size = 0.142
        o = bpy.data.objects.new(bulb.name, bulb)
        sc.collection.objects.link(o)
        o.location = up((-0.11, 1.035, 0.662))
    for n in opt.frames or frames:
        second = n >= 64
        pos, centre, span, arc = macro if second else wide
        v = (n - 64) / 55 if second else n / 63.0
        t = v - 0.5
        a = arc * t if opt.film or second else (arc * (0.357 if n else -0.398))
        x, h, z = Vector(pos) - Vector(centre)
        cam.location = up(centre) + up(
            (
                x * cos(a) - z * sin(a),
                h + 0.15 * t if opt.film else h,
                x * sin(a) + z * cos(a),
            )
        )
        eye = up(centre) - cam.location
        cam.rotation_euler = eye.to_track_quat("-Z", "Y").to_euler()
        lens = cam.data
        lens.lens = (
            lens.sensor_width
            * eye.length
            / (span * ((1.07 if second else 1.114) - 0.108 * t if opt.film else 1))
        )
        lens.dof.use_dof = True
        lens.dof.aperture_blades = 9
        lens.dof.focus_distance = eye.length - (
            0.077 if second else (0.515 if k == 1 else 0.451)
        )
        lens.dof.aperture_fstop = 1.121 if second else 0.334
        sc.view_settings.look = "AgX - High Contrast"
        sc.view_settings.exposure = 0.211 if not second else 0.128
        car["rack"] = (0.302, -0.239, -0.268, 0.407, 0.222, -0.225)[k]
        car["distance"] = (
            0.17
            if k != 5
            else 0.17 + (0.721 * (1.0 - cos(pi * (n - 64.0) / 55.0)) if second else 0.0)
        )
        for field in car.keys():
            if field.startswith("open_"):
                car[field] = position(k, field[5:], n)
        car.update_tag()
        bpy.context.view_layer.update()
        mark = "detail" if second else ("open" if n > 0 else "shut")
        file = f"{k * 120 + n:04d}" if opt.film else name + "-" + mark
        print("PANEL", file, sc.cycles.device, flush=True)
        sc.render.filepath = str((dest / (file + ".png")).resolve())
        bpy.ops.render.render(write_still=True, scene=sc.name)
    sc.render.use_persistent_data = False
