"""Independent pose oracle for appended assets and glTF round trips in Blender."""

import math
import bpy
from mathutils import Matrix, Vector, Quaternion


def up(v):
    x, y, z = v
    return Vector((x, -z, y))


def error(obj, body, part, amount, spin):
    # Reconstruct the transformation in Blender coordinates from the manifest.
    target = Matrix.Translation(up(part["pivot"]))
    for step in part["turns"]:
        u = min(1.0, max(0.0, (amount - step["start"]) / (step["end"] - step["start"])))
        if len(part["turns"]) > 1:
            u *= u * (3.0 - 2.0 * u)
        angle = spin * part["ratio"] if part["ratio"] else u * step["radians"]
        target @= Quaternion(up(step["axis"]), angle).to_matrix().to_4x4()
    diff = body.matrix_world.inverted() @ obj.matrix_world - target
    e = max(abs(x) for row in diff for x in row)
    assert e < 0.00002, (obj.name, amount, spin, e, diff)
    return e


def cycle_garage(root, toy, radius):
    errors = []
    prefix = root.name + " • "
    body = bpy.data.objects[prefix + "Sprung chassis"]
    original = dict(root.items())
    root["roll"] = -0.053
    root["pitch"] = 0.084
    for i in range(13):
        root["distance"] = (i - 5) * 0.416
        for j, part in enumerate(toy["joints"]):
            if not part["ratio"]:
                root["open_" + part["key"]] = ((i + 3 * j) % 13) / 12
        root.update_tag()
        bpy.context.view_layer.update()
        for part in toy["joints"]:
            base = prefix + part["name"]
            panel = bpy.data.objects[base]
            for obj in [panel] + (
                [bpy.data.objects[base + " • glass"]] if part["glass"] else []
            ):
                assert obj.parent == panel.parent
                errors.append(
                    error(
                        obj,
                        body,
                        part,
                        root.get("open_" + part["key"], 0),
                        root["distance"] / radius,
                    )
                )
    for k, v in original.items():
        root[k] = v
    root.update_tag()
    bpy.context.view_layer.update()
    return dict(checks=len(errors), worst=max(errors))


def cycle_glb(body, toy):
    scene = bpy.context.scene
    members = []
    for part in toy["joints"]:
        panel = bpy.data.objects[part["name"]]
        assert panel.parent == body
        action = panel.animation_data
        strip = action.nla_tracks["Open panels"].strips[0]
        action.action = strip.action
        action.action_slot = strip.action_slot
        members.append((panel, part))
        if part["glass"]:
            glass = bpy.data.objects[part["name"] + " glass"]
            assert glass.parent == panel
            mat = glass.data.materials[0].node_tree.nodes["Principled BSDF"]
            assert 0.1 < mat.inputs["Alpha"].default_value < 0.5
            members.append((glass, part))
    errors = []
    for n in range(97):
        scene.frame_set(n)
        bpy.context.view_layer.update()
        t = n / 24.0
        u = max(0.0, min(1.0, (min(t, 4.0 - t) - 0.24) / 1.16))
        swing = u * u * (3.0 - 2.0 * u)
        spin = 2.7 * (1.0 - math.cos(t * math.pi * 0.5))
        for obj, part in members:
            errors.append(error(obj, body, part, swing, spin))
    return dict(checks=len(errors), worst=max(errors))
