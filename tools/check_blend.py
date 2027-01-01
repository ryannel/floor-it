"""Run in a new factory Blender process with a saved Floor It .blend loaded."""

import sys
import json
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.append(
    str(
        ROOT.parents[1]
        / "thrum-studio/world-builder/craft/.venv/lib/python3.13/site-packages"
    )
)
from motion import validate, gap
from mathutils import Quaternion, Vector
from foundry import TITLES, DESIGNS
import csv
from math import atan2, tan, pi

scene = bpy.context.scene
is_main = "Floor It" in Path(bpy.data.filepath).stem
roots = [o for o in scene.objects if "rack" in o]
assert len(roots) == (6 if is_main else 1)
maps = [
    m
    for m in bpy.data.images
    if m.source == "FILE" and m.users > 0 and m.type == "IMAGE"
]
assert len(maps) > 5, len(maps)
for im in maps:
    assert im.packed_file and im.packed_file.size > 0, im.name
    assert min(im.size) > 0
assert not bpy.data.libraries
motion = {}
if is_main:
    assert any("START HERE" in m.name for m in bpy.data.texts)
    validate(scene)
else:
    root = roots[0]
    scene.frame_set(1)
    first = root["distance"]
    scene.frame_set(51)
    assert root["distance"] > first + 0.4
    assert root["lamps"] > 0.88
    assert scene.frame_end == 97
    assert bpy.data.lights[root.name + " • lamps"].energy > 10.0
    scene.frame_set(97)
    assert root["distance"] > first + 1.5
    k = TITLES.index(root.name)
    spec = DESIGNS[k]
    with (ROOT / f"target/bench/roll-{k}.csv").open() as f:
        samples = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]

    def pose(n):
        scene.frame_set(n)
        bpy.context.view_layer.update()

    errors = []
    axes = []
    light_error = []

    def world(obj):
        return (
            root.matrix_world.inverted()
            @ bpy.data.objects[root.name + obj].matrix_world
        )

    for n, r in enumerate(samples, 1):
        pose(n)
        errors.append(gap(root))
        for key, power in [("lamps", 51.0), ("brake", 7.2)]:
            lamp = bpy.data.lights[root.name + " • " + key]
            light_error.append(abs(lamp.energy / power - r[key] ** 2))
        pivot = Vector((0.0, 0.0, spec.r))
        q = Quaternion((1, 0, 0), r["pitch"]) @ Quaternion((0, 1, 0), -r["roll"])
        body = world(" • Sprung chassis")
        errors.append(
            (body.translation - (pivot - q @ pivot + Vector((0, 0, r["ride"])))).length
        )
        axes.append(
            (body.to_quaternion() @ Vector((0, 0, 1)) - q @ Vector((0, 0, 1))).length
        )
        for j, c in enumerate(["FL", "FR", "RL", "RR"]):
            wheel = world(" / " + c + " • Tyre")
            x, y, z = spec.hub(j)
            ack = tan(r["rack"] * spec.steer)
            angle = atan2(ack, 1 + x * ack / (spec.b - spec.f)) if j < 2 else 0.0
            expected = (
                Quaternion((0, 1, 0), -r["tilt_" + c[0]])
                @ Quaternion((0, 0, 1), angle)
                @ Quaternion((1, 0, 0), -r["spin_" + c])
                @ Quaternion((0, 0, 1), pi if j % 2 == 0 else 0.0)
            )
            for axis in (Vector((1, 0, 0)), Vector((0, 0, 1))):
                axes.append((wheel.to_quaternion() @ axis - expected @ axis).length)
            errors.append(
                (
                    wheel.translation
                    - Vector(
                        (
                            x,
                            -z,
                            y
                            + r["ride"]
                            + r["roll"] * x
                            - r["pitch"] * z
                            + r["travel_" + c],
                        )
                    )
                ).length
            )
    assert max(errors) < 0.0001, (root.name, "link", max(errors))
    assert max(axes) < 0.0001, (root.name, "steering", max(axes))
    assert max(light_error) < 0.0001, (root.name, "light", max(light_error))
    motion = dict(
        keys=len(samples),
        max_link_error=max(errors),
        max_spin_error=max(axes),
        max_light_error=max(light_error),
    )
dest = (
    ROOT
    / "evidence"
    / ("packed-" + ("box" if is_main else Path(bpy.data.filepath).stem) + ".json")
)
receipt = dict(
    file=Path(bpy.data.filepath).name,
    models=[o.name for o in roots],
    controllers={o.name: list(o.keys()) for o in roots},
    packed_images=len(maps),
    animated=not is_main,
    **motion,
)
dest.write_text(json.dumps(receipt, indent=2) + "\n")
print(len(maps), "embedded images", len(roots), "cars OK", flush=True)
