"""Run from Blender. See tools/blender.command. Rebuild the tray, save, then render with Cycles."""

import sys
import os
from pathlib import Path
import argparse
import time
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT.parents[1] / "thrum-studio"
sys.path.insert(0, str(ROOT / "tools"))
sys.path.append(str(STUDIO / "world-builder/craft/.venv/lib/python3.13/site-packages"))
from atelier import *

parser = argparse.ArgumentParser()
parser.add_argument("--width", type=int, default=1280)
parser.add_argument("--samples", type=int, default=8)
parser.add_argument("--output", default="target/proofs/cast")
parser.add_argument("--save", default=None)
parser.add_argument("--film", action="store_true")
parser.add_argument("--frames", default=None)
parser.add_argument("--angle", type=float, default=0.627,
                    help="Camera elevation in radians. A negative angle lifts a single toy off the paper.")
parser.add_argument("--yaw", type=float, default=-0.122)
parser.add_argument("--distance", type=float, default=39.7)
parser.add_argument("--frame", type=float, default=15.16)
parser.add_argument("--centre", type=float, default=-0.134)
parser.add_argument("--aperture", type=float, default=0.17)
parser.add_argument("--ev", type=float, default=0.12)
parser.add_argument("--quick", action="store_true")
parser.add_argument("--cpu", action="store_true")
parser.add_argument("--only", type=int, default=-1)
parser.add_argument("--reference", action="store_true")
parser.add_argument(
    "--rivals",
    action="store_true",
    help="Use the visitor tray or a visitor ID with --only",
)
parser.add_argument("--classmates",action="store_true",help="Render the third tray")
parser.add_argument('--collection',action='store_true',help='Twenty mechanical toys in the bedroom')
parser.add_argument("--detail",type=float,nargs=3,metavar=("X","Y","Z"),help="Inspect a single point in the toy frame, Y up, nose along -Z")
parser.add_argument("--span",type=float,help="Single-toy horizontal field width in model units")
parser.add_argument("--open-panels",type=float,help="Pose the hinged panels on the single-toy bench")
parser.add_argument("--suspension",type=float,help="Exercise the suspension against a flat road, -1 extended to +1 compressed")
parser.add_argument("--views", action="store_true")
parser.add_argument("--side", action="store_true")
parser.add_argument("--check", action="store_true")
parser.add_argument("--lit", action="store_true")
parser.add_argument("--no-render", action="store_true")
args = parser.parse_args(
    sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
st = Stage(ROOT / "target/bake", finish=shader)
bpy.context.preferences.filepaths.save_version = 0
sc.render.engine = "CYCLES"
sc.cycles.samples = args.samples
sc.cycles.max_bounces = 10
sc.cycles.glossy_bounces = 5
sc.cycles.diffuse_bounces = 4
sc.cycles.transmission_bounces = 7
sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.0085
sc.cycles.sample_clamp_indirect = 7.8
sc.cycles.blur_glossy = 0.59
sc.cycles.seed = 146
sc.render.resolution_percentage = 100
sc.render.resolution_x = args.width
sc.render.resolution_y = round(args.width * (.658 if args.collection else 941/1672))
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.color_depth = "8"
sc.render.filepath = str(ROOT / (args.output + ".png"))
sc.render.film_transparent = False
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = (
    "AgX - High Contrast" if args.only < 0 else "AgX - Medium High Contrast"
)
sc.view_settings.exposure = args.ev
if not args.cpu:
    addon = bpy.context.preferences.addons["cycles"].preferences
    try:
        addon.compute_device_type = "METAL"
        addon.refresh_devices()
        for d in addon.devices:
            d.use = d.type == "METAL"
        if any(d.use for d in addon.devices):
            sc.cycles.device = "GPU"
    except Exception as e:
        print("No Metal on host", e)


def aim(obj, p):
    obj.rotation_euler = (
        (Vector(z_up(p)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    )


def lamp(name, kind, p, c, e, size, target=(0, 0, 0), h=None):
    data = bpy.data.lights.new(name, kind)
    data.energy = e
    data.color = c
    if kind == "AREA":
        data.shape = "RECTANGLE"
        data.size = size
        data.size_y = h or size
    if kind == "SUN":
        data.angle = size
    obj = bpy.data.objects.new(name, data)
    st.active.objects.link(obj)
    obj.location = z_up(p)
    aim(obj, target)
    return obj


st.collection("01   /   Afternoon")
world = bpy.data.worlds.new("Shade from the blue bedroom")
sc.world = world
world.use_nodes = True
world.node_tree.nodes.get("Background").inputs[0].default_value = (
    0.675,
    0.757,
    0.975,
    1.0,
)
world.node_tree.nodes.get("Background").inputs[1].default_value = 0.164
lamp(
    "Warm sun through the window",
    "SUN",
    (-6.0, 7.747, -4.88),
    (1.0, 0.693, 0.421),
    8.14,
    0.045,
)
lamp("Window", "AREA", (-9.0, 9.2, -4.97), (1.0, 0.882, 0.722), 639.0, 4.7, h=10.0)
lamp(
    "Reflection across the room",
    "AREA",
    (7.44, 5.61, 4.2),
    (1.0, 0.838, 0.713),
    682.0,
    7.14,
    h=1.97,
)
lamp("Book pages", "AREA", (-2.0, 4.21, 6.65), (1.0, 0.801, 0.604), 208.0, 7.53, h=3.0)
if args.only < 0 and (not args.reference or args.collection):
    sun = bpy.data.lights["Warm sun through the window"]
    # The low sun rakes the corrugation. A cool return from the far wall
    # outlines the front bumpers and keeps detail on the shadowed doors.
    sun.energy = 10.56
    sun.angle = 0.041
    sun.color = (1.0, 0.693, 0.393)
    key = bpy.data.objects["Warm sun through the window"]
    key.location = z_up((-9.16, 9.26, -9.873))
    aim(key, (0, 0, 0))
    bpy.data.lights["Book pages"].energy = 163.0
    bpy.data.lights["Window"].energy = 245.0
    bpy.data.lights["Reflection across the room"].energy = 229.0
    lamp(
        "Long white curtain",
        "AREA",
        (-10.21, 4.62, -1.62),
        (1.0, 0.933, 0.826),
        67.0,
        1.16,
        h=5.77,
    )
    lamp("Sash", "AREA", (-10.21, 4.62, 1.04), (1.0, 0.926, 0.865), 57.0, 1.31, h=5.77)
    lamp(
        "Sliver of sunlight",
        "AREA",
        (-3.0, 4.0, -10.12),
        (1.0, 0.661, 0.282),
        761.0,
        8.86,
        h=0.303,
    )
    lamp(
        "Rug and loose threads",
        "AREA",
        (-7.3, 1.88, -8.34),
        (1.0, 0.747, 0.392),
        122.0,
        0.713,
        target=(-6.179, 0.07, -6.32),
        h=1.677,
    )
    lamp(
        "White skirting",
        "AREA",
        (7.3, 1.74, 7.23),
        (0.877, 0.934, 1.0),
        236.0,
        5.77,
        h=0.549,
    )
    lamp(
        "Ceiling bounce",
        "AREA",
        (2.83, 10.36, -1.23),
        (0.872, 0.908, 1.0),
        149.0,
        7.14,
        h=1.53,
    )
    lamp(
        "Slant on the floor",
        "AREA",
        (4.83, 7.96, -8.13),
        (1.0, 0.689, 0.294),
        949.0,
        4.57,
        h=0.473,
    )

    lamp(
        "Low reflector",
        "AREA",
        (-2.39, 1.3, 9.72),
        (1.0, 0.839, 0.645),
        144.0,
        7.14,
        h=1.263,
    )

if args.collection:
    # Even reflections across a wider tray. Keep individual chrome highlights
    # without letting a large reflection burn away the printed graphics.
    for light in bpy.data.lights:
        ob=bpy.data.objects[light.name]
        if light.type == "AREA":
            ob.location*=1.665
            light.energy*=2.15
            light.size*=1.582
            light.size_y*=1.582
        else:
            light.energy*=.905
    bpy.data.lights["White skirting"].energy=126.
    bpy.data.lights["Slant on the floor"].energy=1190.
    bpy.data.lights["Reflection across the room"].energy=353.
    bpy.data.lights["Ceiling bounce"].energy=456.

camera = bpy.data.cameras.new("Toy box lens")
cam = bpy.data.objects.new("Toy box", camera)
st.active.objects.link(cam)
sc.camera = cam
ang, yaw, s = args.angle, args.yaw, args.distance
if args.only >= 0:
    s = 11.0
if args.side:
    ang = 0.081
    yaw = -pi * 0.5
target = np.array([0.0, args.centre if args.only < 0 else ([.973,1.185,.754,1.036,.716,1.05,.935,1.04,.89,.862,.80,.936,.88,.667][args.only] if args.rivals else .868), 0.0])
cam.location = z_up(
    target + np.array([sin(yaw) * cos(ang), sin(ang), cos(yaw) * cos(ang)]) * s
)
aim(cam, target)
camera.sensor_width = 36.0
camera.lens = 36.0 * s / (args.frame if args.only < 0 else (args.span or (6.43 if args.rivals else 5.79)))
camera.dof.use_dof = True
camera.dof.focus_distance = s - 0.64
camera.dof.aperture_fstop = camera.lens / (args.aperture * 1000.0)
camera.dof.aperture_blades = 8
camera.clip_start = 0.1
camera.clip_end = 254.0


def guest_pose(k):
    x, z, yaw, size = __import__("foundry").tray_pose(k%6)
    return (
        x,
        z,
        [2.17, 2.13, 2.21, 2.19, 2.155, 2.17,2.13,2.15,2.18,2.14,2.135,2.121,2.117,2.139][k],
        [1.113, 1.173, 1.201, 1.099, 1.194, 1.127,1.122,1.151,1.158,1.213,1.184,1.099,1.155,1.151][k],
    )


def make():
    import castings as m
    from mechanical import rig
    import cardstock as tray

    st.collection("02   /   The toy box")
    if args.only < 0:
        stage = tray.tray(not args.quick)
        st.place(stage)
    elif args.angle < 0:
        # A low ramp camera must see the chassis. Remove the sweep and
        # bounce light up onto the fasteners and ribbing under the floor.
        lamp("Bounce under body", "AREA", (-4, -5.5, 4.8), (1., .91, .86), 394., 6.5)
        lamp("Edge", "AREA", (3., -4., -4.8), (.74, .85, 1.), 284., 6., h=.86)
        bg = world.node_tree.nodes.get("Background")
        bg.inputs[0].default_value = (.85, .827, .791, 1.)
        bg.inputs[1].default_value = .93
    else:
        plain = Assembly("Sweep")
        plain.box(
            sw("Photo paper", 0xECE7E1, 0.86),
            (0, -0.045, 0),
            (70.0, 0.09, 70.0),
            scale=3.0,
        )
        st.place(plain)
    labels = [
        "Button",
        "Special Delivery",
        "Red Racer",
        "Grape Stomper",
        "Tangerine",
        "Top Dog",
    ]
    cars = ["button", "parcel", "comet", "grape", "tango", "frank"]
    from bench import LENGTH

    if args.rivals:
        from bench import GUESTS

        labels = [n.title() for n in GUESTS]
        cars = GUESTS
    for k, fn in enumerate(cars):
        if args.only >= 0 and k != args.only:
            continue
        if args.rivals and args.only<0 and (k>=12 or (k>=6)!=args.classmates):
            continue
        print("Making", labels[k], flush=True)
        st.collection(f"{k + 3:02d}   /   {labels[k]}")
        x, z, yaw, size = m.tray_pose(k%6)
        if args.rivals:
            x, z, yaw, size = guest_pose(k)
        centre = [x, 0.0, z]
        root = st.empty(
            labels[k],
            centre if args.only < 0 else [0] * 3,
            yaw if args.only < 0 else (0.0 if args.side else 2.26),
            size,
        )
        if args.detail is not None and args.only>=0:
            bpy.context.view_layer.update()
            focus=root.matrix_world @ Vector(z_up(args.detail))
            cam.location += focus-Vector(z_up(target))
            camera.dof.focus_distance=(cam.location-focus).length
        if args.reference:
            src = ROOT / "target" / "bench" / fn / "expanded.glb"
            bpy.ops.import_scene.gltf(filepath=str(src))
            for o in bpy.context.selected_objects:
                if o.type == "MESH":
                    o.parent = root
                    o.rotation_mode = "XYZ"
                    o.rotation_euler[2] += pi * 0.5
                    o.scale *= LENGTH[k + 6 if args.rivals else k]
            continue
        if args.rivals:
            from rival_garage import mount

            mount(st, k, root)
            if args.film:
                from rival_garage import MODELS
                from motion import shot
                if k!=7 or args.only<0: raise ValueError("use --rivals --only 7 for the RC rig")
                shot(st,sc,cam,camera,root,0,model=MODELS[k])
            continue
        rig(st, k, root, getattr(m, fn)())
        if args.film:
            assert args.only >= 0
            from motion import shot

            shot(st, sc, cam, camera, root, k)
        if args.lit:
            root["lamps"] = 1.0
            root["brake"] = 1.0
            root["rack"] = 0.73
            root["distance"] = 0.625
            root["ride"] = -m.DESIGNS[k].up * 0.64
            for key in ["FL", "FR", "RL", "RR"]:
                root["travel_" + key] = m.DESIGNS[k].up * 0.64
            root.update_tag()
    if args.lit:
        bpy.data.lights["Warm sun through the window"].energy = 0.721
        for key in ["Window", "Reflection across the room", "Book pages"]:
            bpy.data.lights[key].energy *= 0.252


if args.collection:
    from class_photo import gather
    gather(st,args.quick,args.reference)
else:
    make()
if args.suspension is not None:
    if args.only < 0 or args.reference or not -1.<=args.suspension<=1.:
        raise ValueError("use a single vehicle and suspension between -1 and 1")
    from foundry import DESIGNS
    from rival_garage import MODELS
    spec=MODELS[args.only].d if args.rivals else DESIGNS[args.only]
    amount=args.suspension*(spec.drop if args.suspension<0. else spec.up)
    for obj in sc.objects:
        if "travel_FL" in obj:
            obj["ride"]=-amount
            for key in ["FL","FR","RL","RR"]:
                obj["travel_"+key]=amount
            obj.update_tag()
if args.open_panels is not None:
    if args.only < 0 or args.reference or not 0 <= args.open_panels <= 1:
        raise ValueError("use --only and a hinge value between zero and one")
    for obj in sc.objects:
        for name in obj.keys():
            if name.startswith("open_") and name!="open_wind":
                obj[name]=args.open_panels
                obj.update_tag()
bpy.context.view_layer.update()
if args.check:
    from motion import validate

    validate(sc)
if args.save:
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = "TEXTURE"
            area.spaces.active.shading.show_cavity = True
    if not args.reference:
        doc = bpy.data.texts.new("START HERE   •   Floor It!")
        if args.rivals or args.collection:
            from rival_garage import NOTES

            doc.write(NOTES)
        else:
            doc.write("""FLOOR IT!    /    The six castings

In the Outliner, expand a car's collection and select the empty bearing
its name. Under Object Properties → Custom Properties the controls are

open_*        Unlatch an individual panel. Use a single-car collection
              in the Garage file to open fully, away from the dividers.
              Turn Top Dog's wheels with distance to see the gears move.
rack          Front steering and the driver's wheel. Positive turns left.
distance      Roll forward in play metres. Each tyre uses its own radius.
lamps         Raise and light the headlamps. Try this on Tangerine.
brake         Brake lights.
travel_*      Move one hub. FL / FR / RL / RR are the four corners.
ride          Heave of the body. For a level road offset all four travels
              by the opposite amount to keep the wheels on the floor.
pitch, roll   Nose lift and lean in radians.

Use the camera view (Num 0) and F12 for the afternoon lighting.
Solid view uses the base paint. Rendered view shows the glass and lights.
The textures are packed. The drivers use built-in expressions.
Each animated road test has 97 frames at 24 fps. Press Space to play.
""")
        roots = [o for o in sc.objects if "rack" in o]
        if roots:
            bpy.ops.object.select_all(action="DESELECT")
            roots[0].select_set(True)
            bpy.context.view_layer.objects.active = roots[0]
            for a in bpy.context.screen.areas:
                if a.type == "PROPERTIES":
                    a.spaces.active.context = "OBJECT"
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / args.save), compress=True)
print(
    "Scene ready",
    len(sc.objects),
    "objects",
    len(bpy.data.materials),
    "materials",
    sc.cycles.device,
    flush=True,
)
if args.views:
    assert args.only >= 0
    camera.type = "ORTHO"
    camera.dof.use_dof = False
    world.node_tree.nodes.get("Background").inputs[0].default_value = (
        0.94,
        0.855,
        0.823,
        1.0,
    )
    world.node_tree.nodes.get("Background").inputs[1].default_value = 0.588
    bpy.data.lights["Warm sun through the window"].energy = 1.62
    bpy.data.lights["Warm sun through the window"].angle = 0.427
    lamp("Softbox", "AREA", (2.0, 4.0, -4.0), (1.0, 0.959, 0.887), 196.0, 4.7, h=2.3)
    plane = bpy.data.objects["Sweep"]
    plane.scale = (12.0, 12.0, 1.0)
    lens = [
        (3.152, 0.975),
        (3.349, 1.155),
        (3.062, 0.791),
        (3.464, 1.139),
        (3.156, 0.635),
        (3.214, 0.917),
    ]
    if args.rivals:
        lens = [
            (3.47, 1.036),
            (3.96, 1.374),
            (3.8, .819),
            (3.92, 1.096),
            (3.96, .726),
            (3.62, 1.102),
            (3.94,.923),(3.862,1.009),(3.934,.881),(3.77,.951),(3.768,.934),(3.9,.867),(3.796,.817),(3.96,.79),
        ]
    length, half = lens[args.only]
    root = next(o for o in sc.objects if o.type == "EMPTY")
    root.rotation_euler[2] = 0.0
    sc.render.resolution_y = round(args.width * 2 / 3)
    for name, p, scale in [
        ("left", (-1.0, 0.059, -0.039), 1.314),
        ("top", (0.0, 1.0, -0.0001), 1.31),
        ("front", (0.0, 0.052, -1.0), 1.132),
        ("back", (0.0, 0.057, 1.0), 1.132),
    ]:
        camera.ortho_scale = length * scale
        q = np.array([0.0, half, 0.0])
        cam.location = z_up(q + np.array(p) * 11)
        aim(cam, q)
        if name == "top":
            cam.rotation_euler = (0.0, 0.0, -pi * 0.5)
        sc.render.filepath = str(ROOT / (args.output + "-" + name + ".png"))
        bpy.ops.render.render(write_still=True)
elif args.film and not args.no_render:
    if args.frames:
        for index in map(int, args.frames.split(",")):
            sc.frame_set(index)
            sc.render.filepath = str(ROOT / (args.output + "-%04d.png" % index))
            bpy.ops.render.render(write_still=True)
    else:
        sc.render.filepath = str(ROOT / (args.output + "-"))
        bpy.ops.render.render(animation=True)
elif not args.no_render:
    bpy.ops.render.render(write_still=True)
