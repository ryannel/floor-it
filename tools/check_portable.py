"""Independent GLB replay in the shipping Blender app. No asset authoring imports."""

import bpy
import json
import csv
from mathutils import Vector, Quaternion
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import sys

sys.path.insert(0, str(ROOT / "tools"))
from import_checks import cycle_glb

guests = "--guests" in sys.argv
folder = ROOT / "art/rigged"
if guests:
    folder /= "rivals"
toys = json.loads(
    (
        ROOT / ("evidence/guest-rigs.json" if guests else "evidence/portable.json")
    ).read_text()
)
families = (
    ["skipper","scoops","orbit","chomp","cabbie","whistle","alarm","static","matchstick","kickflip","dodgem","sunset","soapbox","rally"]
    if guests
    else ["button", "parcel", "comet", "grape", "tango", "frank"]
)
proof = []
corners = ["FL", "FR", "RL", "RR"]


def v(x, y, z):
    return Vector((x, y, z))


for path in sorted(folder.glob("*.glb")):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 24
    bpy.ops.import_scene.gltf(filepath=str(path), import_pack_images=True)
    obs = bpy.data.objects
    assert len(bpy.data.actions) > 0
    wheels = [obs[c + " tyre"] for c in corners]
    assert len({id(w.data) for w in wheels}) == 1
    assert all(o.parent is not None for o in wheels)
    tandem=path.stem=="alarm"
    if tandem:
        assert all(obs[c+" tandem tyre"].data==wheels[0].data for c in corners[2:])
    enclosed=path.stem not in ("frank","kickflip","dodgem","soapbox")
    if path.stem=="static":
        assert "Lexan canopy glass" in obs
    elif path.stem == "orbit":
        assert "Bubble canopy glass" in obs
    elif enclosed:
        win = obs["Windows"]
        bs = win.data.materials[0].node_tree.nodes.get("Principled BSDF")
        assert 0.1 < bs.inputs["Alpha"].default_value < 0.5

    def pose(n):
        s.frame_set(n)
        bpy.context.view_layer.update()

    pose(0)
    body = obs["Sprung chassis"]

    def B():
        return body.matrix_world

    def M(corner, name):
        return obs[corner + " " + name].matrix_world

    pivots = []
    for c, w in zip(corners, wheels):
        pivots.append(
            (
                M(c,'hub').translation.copy(),
                w.matrix_local.to_quaternion(),
                B().inverted() @ (M(c, "coilover") @ v(0, 0, 1)),
                B().inverted() @ M(c, "lower link").translation,
                M(c, "coilover").translation - M(c,'hub').translation,
                M(c, "lower link") @ v(1, 0, 0) - M(c,'hub').translation,
            )
        )
    rest = obs["FL coilover"].scale.z
    steering_errors = []
    peak_lock = []
    travels = []
    car = families.index(path.stem)
    with (ROOT / f"target/bench/roll-{path.stem if guests else car}.csv").open() as src:
        samples = list(csv.DictReader(src))
    assert len(samples) == 97
    errors = []
    glow_errors = []
    spin_errors = []
    for n, r in enumerate(samples):
        pose(n)
        row = {key: float(x) for key, x in r.items()}
        running = 0.26 * row["lamps"]
        assert abs(row["tail"] - (running + (1 - running) * row["brake"])) < 1e-5
        travels.append(obs["FL coilover"].scale.z)
        for c, w, (origin, q, top, inner, bottom, outer) in zip(
            corners, wheels, pivots
        ):
            now = M(c,'hub').translation
            expected = origin + v(
                0,
                0,
                row["ride"]
                + row["roll"] * origin.x
                + row["pitch"] * origin.y
                + row["travel_" + c],
            )
            lean = Quaternion((0, 1, 0), -row["tilt_" + c[0]])
            expected_wheel=now
            if tandem and c.startswith("R"):
                swing=Quaternion((1,0,0),row["beam_"+c[1]])
                trailing=now + lean @ (swing @ v(0,-.319,0))
                expected_wheel=now*2-trailing
                twin=obs[c+" tandem tyre"]
                errors.append((twin.matrix_world.translation-trailing).length)
                errors.append((M(c,"walking beam").translation-now).length)
                fore=Quaternion(twin.matrix_local.to_quaternion())
                for axis in (v(0,0,1),v(0,1,0)):
                    spin_errors.append(((fore @ axis)-(w.matrix_local.to_quaternion() @ axis)).length)
            errors.append((w.matrix_world.translation-expected_wheel).length)
            if path.stem=="static":
                # These are independent local pin centres from the compiled Rust solver.
                # All glTF paths are imported first and measured through Blender's world matrices.
                def local(key):
                    p=[row[c+"_"+key+"_"+axis] for axis in ("x","y","z")]
                    return v(p[0],-p[2],p[1])
                desired=B()@local("hub")
                foot=B()@local("eye")
                tower=B()@local("tower")
                shock=M(c,"coilover")
                rod=M(c,"piston")
                sleeve=M(c,"barrel")
                errors.extend(((now-desired).length,abs(now.z-expected.z),
                    (foot-shock.translation).length,(tower-shock@v(0,0,1)).length,
                    (rod.translation-foot).length,(sleeve.translation-tower).length))
                for member in ("lower","upper"):
                    link=M(c,member+" link")
                    angle=Quaternion((0,1,0),-row[c+"_arc"])
                    right=v(1. if c.endswith("R") else -1.,0.,0.)
                    errors.extend(((link.translation-B()@local(member)).length,
                        ((link@v(1.,0.,0.)-link.translation)-B().to_quaternion()@(angle@right)).length))
                for tube in (sleeve,rod):
                    axis=(tube@v(0,0,1))-tube.translation
                    errors.append((axis-(tower-foot).normalized()*row[c+"_sleeve"]).length)
                assert (tower-foot).length<row[c+"_sleeve"]*2
            else:
                errors.extend(
                    (
                        (now - expected).length,
                        ((B() @ top) - (M(c, "coilover") @ v(0, 0, 1))).length,
                        (M(c, "coilover").translation - now - (lean @ bottom)).length,
                        (M(c, "lower link").translation - B() @ inner).length,
                        ((M(c, "lower link") @ v(1, 0, 0)) - now - (lean @ outer)).length,
                    )
                )
            # Compare at every instant. A centred steering wheel on the
            # last sample is legal even if the car has steered a long way.
            knuckle = obs[c + " knuckle"].matrix_local.to_quaternion()
            actual_angle = knuckle @ v(1, 0, 0)
            if path.stem == "kickflip" and c.startswith("R"):
                # The two trucks must turn by equal and opposite angles
                # throughout a lean. Check the actual pair as well as the CSV.
                front = obs["F" + c[1] + " knuckle"].matrix_local.to_quaternion()
                errors.append((actual_angle - (front.inverted() @ v(1, 0, 0))).length)
            angle = row["steer_" + c]
            peak_lock.append(abs(angle))
            expected_axis = Quaternion((0, 0, 1), angle) @ v(1, 0, 0)
            steering_errors.append((actual_angle - expected_axis).length)
            rotation = Quaternion((1, 0, 0), -row["spin_" + c]) @ q
            for axis in (v(0, 0, 1), v(0, 1, 0)):
                spin_errors.append(
                    ((w.matrix_local.to_quaternion() @ axis) - (rotation @ axis)).length
                )
        for side in ["Left", "Right"]:
            for name, key, peak, kind in [
                ("headlight", "lamps", 1530.0, "SPOT"),
                ("brake", "tail", 12.2, "POINT"),
            ]:
                if path.stem == "whistle" and side == "Right" and name == "headlight":
                    assert "Right headlight" not in obs
                    continue
                lamp = obs[side + " " + name].data
                assert lamp.type == kind
                glow_errors.append(
                    abs(lamp.energy * 683.0 / peak - min(1.0, row[key]) ** 2)
                )
        for name, key in [("Headlamps", "lamps"), ("Brake lenses", "tail")] + (
            [("Raised headlamps", "lamps")] if path.stem == "tango" else []
        ):
            bs = obs[name].data.materials[0].node_tree.nodes.get("Principled BSDF")
            actual = bs.inputs["Emission Color"].default_value[0]
            glow_errors.append(abs(actual - (0.031 + 0.969 * min(1.0, row[key]))))
    assert max(travels) > rest > min(travels)
    assert max(errors) < 0.0001, (path.name, max(errors))
    assert max(spin_errors) < 0.0001, (path.name, max(spin_errors))
    assert max(glow_errors) < 0.0001, (path.name, max(glow_errors))
    assert max(peak_lock) > 0.08, path.name
    assert max(steering_errors) < 0.0001, (path.name, max(steering_errors))
    if path.stem == "tango":
        assert obs["Hinged buckets"].rotation_quaternion.angle > 0.71
        assert obs["Raised headlamps"].parent == obs["Hinged buckets"]
    proof.append(
        dict(
            model=path.stem,
            frames=len(samples),
            hinges=cycle_glb(body, toys[car]),
            maximum_travel_error=max(errors),
            maximum_light_error=max(glow_errors),
            maximum_spin_error=max(spin_errors),
            peak_steering_angle=max(peak_lock),
            maximum_steering_error=max(steering_errors),
            instances=6 if tandem else 4,
            window=enclosed,
            steering=True,
            maximum_coil_length=max(travels),
            minimum_coil_length=min(travels),
        )
    )
    print("Validated", path.name, flush=True)
assert len(proof) == len(families)
(
    ROOT / ("evidence/guest-import.json" if guests else "evidence/reimport.json")
).write_text(json.dumps(proof, indent=2) + "\n")
