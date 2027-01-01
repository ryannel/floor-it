"""A rolling road driven by the same four corner solver as the racing game."""

import bpy
import csv
from mathutils import Vector
from foundry import *


def shot(st, sc, cam, camera, root, k, frame=None, *, model=None):
    rc=model is not None and model.parallel
    driver=DESIGNS[k] if model is None else model.d
    rows = list(csv.DictReader((HOME / "target/bench" / f"roll-{model.key if model else k}.csv").open()))
    rows = [{key: float(v) for key, v in line.items()} for line in rows]
    if rc:
        import rc_motion
        rows=rc_motion.pose(rows,driver)
    scale = root.scale[0]
    root.rotation_euler[2] = 0.0
    st.collection("12   /   Rolling road")
    table = Assembly("Workbench on rollers")
    for j in range(-9, 10):
        table.box(walnut, (j * 2.75, -0.088, -4.0), (2.743, 0.176, 53.0), scale=6.9)
    import house

    rng = Random(431)
    for i in range(22):
        n = (i % 3) + 1
        size = 1.374 + 0.269 * rng.random()
        for h in range(n):
            pos = [
                4.59 + (i % 2) * 2.113 + rng.uniform(-0.22, 0.19),
                size * (0.5 + h),
                13.1 - i * 1.72,
            ]
            house.block(
                table,
                np.array(pos),
                size,
                rng.uniform(-0.8, 0.8),
                (i + h) % 7,
                "RACE!"[(i + h) % 5],
            )
    for i in range(6):
        house.block(
            table,
            np.array([i * 1.97 - 1.0, 1.0, 10.6]),
            1.979,
            0.12 + i * 0.07,
            i,
            "WHEELS"[i],
        )
    # A softer silhouette beyond the tabletop.
    table.box(sw("Blue wall", 0x375C83, 0.79), (22.0, 6.0, -0.5), (0.174, 12.0, 58.0))
    for i in [-1, 1]:
        table.box(indigo, (i * 2.33, 0.005, -3.3), (0.371, 0.007, 27.0), scale=0.791)
        for z in np.arange(-16.0, 9.0, 0.216):
            w = 0.216 if int(round(z / 0.216)) % 5 == 0 else 0.109
            table.box(chalk, (i * (2.18 + w * 0.5), 0.01, z), (w, 0.004, 0.018))
    front = rows[0]["origin"]
    peak = rows[0]["thickness"]
    for i, portion in [(-1.0, 1.0), (1.0, 0.15)]:
        dx = np.linspace(-0.53, 0.53, 33)
        y = peak * portion * (1 - (dx / 0.53) ** 2) ** 2 + 0.001
        left, right = sorted([0.04 * i, 1.683 * i])

        def strip(lo, hi, mat, extra):
            x, z = np.meshgrid(np.array([lo, hi]), dx[::-1] - front)
            height = np.broadcast_to(y[::-1, None] + extra, z.shape)
            table.grid(mat, np.stack([x, height, z], axis=-1))

        strip(left, right, indigo, 0.0)
        for t in (left + 0.069, right - 0.107):
            strip(t, t + 0.033, chalk, 0.006)
        for t in [left, right]:
            edge = np.c_[y * 0 + t, y, dx - front]
            table.grid(indigo, [edge, edge - y[:, None] * Y], flip=t == left)
    road = st.place(table, "Roller gauge", size=scale)
    bpy.data.objects["Sweep"].hide_render = True
    sc.render.fps = 24
    sc.frame_start = 1
    sc.frame_end = len(rows)
    sc.render.use_persistent_data = True
    world = sc.world
    world.node_tree.nodes.get("Background").inputs[1].default_value = 0.21
    for name in ["Window", "Reflection across the room", "Book pages"]:
        bpy.data.lights[name].energy *= 0.609
    bpy.data.lights["Warm sun through the window"].energy = 4.017 if k == 3 else 2.891
    bpy.data.lights["Warm sun through the window"].angle = 0.112
    # A strip of white skirting board returns window light under the wheel arches.
    tile = bpy.data.lights.new("Skirting bounce", "AREA")
    tile.shape = "RECTANGLE"
    tile.size = 4.41
    tile.size_y = 0.69
    tile.energy = 121.0 if k == 3 else 41.0
    tile.color = (1.0, 0.876, 0.69)
    bounce = bpy.data.objects.new("Skirting bounce", tile)
    st.active.objects.link(bounce)
    bounce.location = (-4.978, 1.249, 0.724)
    bounce.rotation_euler = (
        (Vector((0.0, 0.0, 0.897)) - bounce.location)
        .to_track_quat("-Z", "Y")
        .to_euler()
    )
    angle0, angle1 = [
        (0.93, 2.77),
        (0.53, 2.67),
        (0.48, 2.58),
        (0.41, 2.26),
        (0.17, 1.725),
        (0.6, 2.35),
    ][k]
    camera.dof.aperture_fstop = 0.71
    camera.lens = 64.0
    target = np.array([0.0, [0.796, 0.954, 0.631, 1.053, 0.487, 0.779][k], 0.0]) * scale
    for row in rows:
        number = int(row["frame"])
        t = (number - 1) / (len(rows) - 1)
        for key in [
            "distance",
            "ride",
            "pitch",
            "roll",
            "rack",
            "lamps",
            "brake",
            "travel_FL",
            "travel_FR",
            "travel_RL",
            "travel_RR",
        ]:
            root[key] = row[key]
            root.keyframe_insert(
                data_path='["' + key + '"]', frame=number, group="Rolling road"
            )
        # Bake the extra angle from steering and differential travel on
        # the knuckle. Distance remains an editable master control.
        for j, suffix in enumerate(("FL", "FR", "RL", "RR")):
            shaft = bpy.data.objects[root.name + " / " + suffix + " • Knuckle"]
            residual = row["spin_" + suffix] - row["distance"] / driver.radius(j)
            shaft.rotation_euler.x = (-1 if j % 2 else 1) * residual
            shaft.keyframe_insert(
                data_path="rotation_euler", index=0, frame=number, group="Rolling road"
            )
        road.location[1] = -row["distance"] * scale
        road.keyframe_insert(data_path="location", index=1, frame=number)
        angle = angle0 + (angle1 - angle0) * (0.5 - 0.5 * cos(t * pi))
        height = (0.247 if k == 3 else 0.369) + 0.121 * cos(t * 5.31 + 0.539)
        radius = scale * (
            (9.972 if k == 3 else 8.846 if k == 1 else 7.961)
            + 0.426 * cos(0.61 + 5.4 * t)
        )
        if rc:
            angle,height,radius,point=rc_motion.camera_at(number)
            radius*=scale
            target=np.asarray(point)*scale
            camera.dof.aperture_fstop=1.137
        eye = target + radius * np.array(
            [-sin(angle) * cos(height), sin(height), -cos(angle) * cos(height)]
        )
        cam.location = z_up(eye)
        cam.rotation_euler = (
            (Vector(z_up(target)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        )
        camera.dof.focus_distance = radius - 0.34
        cam.keyframe_insert(data_path="location", frame=number)
        cam.keyframe_insert(data_path="rotation_euler", frame=number)
        camera.dof.keyframe_insert(data_path="focus_distance", frame=number)
    # Short shutter preserves the knuckles and tread during the fast pan.
    if rc:
        # Do not let a camera cut interpolate across the whole room.
        for block in (cam,camera):
            for layer in block.animation_data.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for fcurve in bag.fcurves:
                            for key in fcurve.keyframe_points:
                                if key.co.x in (60.,120.):key.interpolation='CONSTANT'
        rc_motion.validate(sc,root,rows,driver)
    sc.render.use_motion_blur = not rc
    sc.render.motion_blur_shutter = 0.172
    sc.frame_set(frame or 1)
    bpy.context.view_layer.update()
    return root


def gap(root):
    errors = []
    for corner in ["FL", "FR", "RL", "RR"]:

        def at(key):
            return bpy.data.objects[
                root.name + " / " + corner + " • " + key
            ].matrix_world

        for mesh, point, start, end in [
            ("Coilover", (0.0, 0.0, 1.0), "Spring seat", "Turret"),
            ("Lower link", (1.0, 0.0, 0.0), "Inboard pivot", "Ball joint"),
        ]:
            errors.append((at(mesh).translation - at(start).translation).length)
            errors.append(((at(mesh) @ Vector(point)) - at(end).translation).length)
    return max(errors)


def validate(sc):
    import json

    roots = [obj for obj in sc.objects if obj.type == "EMPTY" and "rack" in obj]
    assert roots
    receipt = []
    for obj in roots:
        k = TITLES.index(obj.name)
        d = DESIGNS[k]
        data = {
            key: obj[key]
            for key in obj.keys()
            if key
            in [
                "rack",
                "distance",
                "brake",
                "lamps",
                "travel_FL",
                "travel_FR",
                "travel_RR",
                "roll",
                "pitch",
                "ride",
            ]
        }
        obj["rack"] = 0.8
        obj["distance"] = 1.663
        obj["brake"] = 0.96
        obj["lamps"] = 1.0
        obj["travel_FL"] = d.up
        obj["travel_FR"] = -d.drop
        obj.update_tag()
        bpy.context.view_layer.update()

        def part(x):
            return bpy.data.objects[obj.name + " / " + x]

        left = part("FL • Knuckle").rotation_euler.z
        right = part("FR • Knuckle").rotation_euler.z
        assert left > right > 0.0, (obj.name, left, right)
        assert abs(part("FL • Tyre").rotation_euler.x - 1.663 / d.r) < 0.0002, (
            part("FL • Tyre").rotation_euler.x,
            1.663 / d.r,
        )
        assert abs(part("RL • Knuckle").rotation_euler.z) < 0.0001
        # The lower spring eye moves on a tilted spindle. Recover its
        # exact two-dimensional separation from the upper eye.
        lean = d.camber * np.arctan((-d.drop - d.up) / (2 * d.x))
        for side, corner, height in ((-1, "FL", d.up), (1, "FR", -d.drop)):
            target = np.hypot(
                d.pin * (1 - np.cos(lean)),
                d.top - d.r - height + side * d.pin * np.sin(lean),
            )
            measured = part(corner + " • Coilover").scale.z
            assert abs(measured - target) < 0.0002, (obj.name, corner, target, measured)
        obj["roll"] = 0.132
        obj["pitch"] = -0.119
        obj["ride"] = 0.104
        obj.update_tag()
        bpy.context.view_layer.update()
        max_gap = gap(obj)
        assert max_gap < 0.00005, (obj.name, max_gap)
        assert bpy.data.lights[obj.name + " • lamps"].energy > 40.0
        assert bpy.data.lights[obj.name + " • brake"].energy > 5.0
        if k == 4:
            assert (
                abs(
                    bpy.data.objects[obj.name + " • Headlamp lift"].rotation_euler.x
                    - 0.735
                )
                < 0.0001
            )
        q = obj.name + " • Clear glazing"
        if k != 5:
            assert q in bpy.data.objects
        receipt.append(
            dict(
                car=obj.name,
                front_angles=[left, right],
                compression=float(d.up),
                droop=float(d.drop),
                link_error=max_gap,
                lights=True,
                tyres=True,
            )
        )
        for key, value in data.items():
            obj[key] = value
        obj.update_tag()
    bpy.context.view_layer.update()
    for block in [
        *bpy.data.objects,
        *bpy.data.lights,
        *(mat.node_tree for mat in bpy.data.materials if mat.node_tree),
    ]:
        if block.animation_data:
            for driver in block.animation_data.drivers:
                assert driver.is_valid and driver.driver.is_valid, (
                    block.name,
                    driver.data_path,
                )
    if len(receipt) == 6:
        (HOME / "evidence/blender-rig-check.json").write_text(
            json.dumps(receipt, indent=2) + "\n"
        )
    print("Validated drivers for", len(receipt), "cars", flush=True)
