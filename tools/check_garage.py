"""Exercise collection-only imports, with no Floor It imports or enabled scripts."""

from hashlib import sha256
import json
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

home = Path(__file__).resolve().parents[1]
import sys

sys.path.insert(0, str(home / "tools"))
from import_checks import cycle_garage

src = home / "art/blender/Floor It - Garage.blend"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
toys = json.loads((home / "evidence/portable.json").read_text())
names = ["Floor It - " + t["name"] for t in toys]
report = {
    "sha256": sha256(src.read_bytes()).hexdigest(),
    "size": src.stat().st_size,
    "assets": [],
}
with bpy.data.libraries.load(str(src), assets_only=True, link=False) as (
    available,
    load,
):
    assert set(available.collections) == set(names), available.collections
    load.collections = names.copy()
roots = []
for i, coll in enumerate(load.collections):
    sc.collection.children.link(coll)
    label = toys[i]["name"]
    assert coll.name == names[i], (coll.name, names[i])
    root = coll.objects[label]
    assert set([root] + list(root.children_recursive)) == set(coll.all_objects)
    roots.append(root)
    assert root.matrix_world == Matrix.Identity(4)
    assert all(v == 0 for v in root.values())
    controls = {"open_" + j["key"] for j in toys[i]["joints"] if not j["ratio"]}
    assert len(root.keys()) == 11 + len(controls)
    assert controls == {k for k in root.keys() if k.startswith("open_")}
    root.location.x = i * 4
    root.scale = (0.73 + 0.085 * i,) * 3
    root.rotation_euler.z = i * 0.37
    root.update_tag()
assert len(sc.objects) == sum(len(c.objects) for c in load.collections)
assert not bpy.data.cameras
# Blender may keep an append history pointer until the file is saved.
assert not any(item.library for item in bpy.data.user_map())
assert len(bpy.data.lights) == 24
images = [im for im in bpy.data.images if im.source == "FILE" and im.users]
assert images and all(im.packed_file and im.packed_file.size > 0 for im in images)
report["packed"] = len(images)


def refresh(root):
    root.update_tag()
    bpy.context.view_layer.update()


for i, root in enumerate(roots):
    group = load.collections[i]
    refresh(root)

    def member(s):
        return group.objects[root.name + s]

    def corner(c, k):
        return member(" / " + c + " • " + k)

    positions = ("FL", "FR", "RL", "RR")

    def height(c):
        return corner(c, "Hub").location.z

    radii = {c: height(c) for c in positions}
    chords = []

    # World-space linkage endpoints after independent scale, steer, lean and bump.
    def gap():
        for c in positions:
            for k, axis, start, end in [
                ("Lower link", (1, 0, 0), "Inboard pivot", "Ball joint"),
                ("Coilover", (0, 0, 1), "Spring seat", "Turret"),
            ]:
                mat = corner(c, k).matrix_world
                chords.extend(
                    [
                        (
                            mat.translation - corner(c, start).matrix_world.translation
                        ).length,
                        (
                            (mat @ Vector(axis))
                            - corner(c, end).matrix_world.translation
                        ).length,
                    ]
                )

    def lamps(obj):
        return [
            (n.data.type, n.data.energy)
            for n in obj.children_recursive
            if n.type == "LIGHT"
        ]

    def lens(obj):
        for part in obj.children_recursive:
            for slot in part.material_slots:
                m = slot.material
                if m and m.node_tree and m.node_tree.animation_data:
                    yield (
                        m.node_tree.nodes["Principled BSDF"]
                        .inputs["Emission Strength"]
                        .default_value
                    )

    gap()
    for c in positions:
        key = "travel_" + c
        limit = root.id_properties_ui(key).as_dict()["max"]
        root[key] = limit
        refresh(root)
        for other in positions:
            assert (
                abs(height(other) - radii[other] - (limit if c == other else 0)) < 1e-5
            )
        gap()
        root[key] = 0.0
    for sign in (-1, 1):
        for key, value in dict(
            rack=sign * 0.71,
            distance=1.177 * sign,
            roll=sign * 0.076,
            pitch=-0.081 * sign,
            ride=0.032,
            lamps=1.0,
            brake=0.85,
            travel_FL=0.04,
            travel_RR=-0.025,
        ).items():
            root[key] = value
        refresh(root)
        gap()
        for c in positions:
            target = (1 if c[1] == "L" else -1) * root["distance"] / radii[c]
            assert abs(corner(c, "Tyre").rotation_euler.x - target) < 0.0001
            if c.startswith("R"):
                assert abs(corner(c, "Knuckle").rotation_euler.z) < 0.0001
        left, right = [corner(c, "Knuckle").rotation_euler.z for c in positions[:2]]
        assert left > right and left * sign > 0 and right * sign > 0
        assert (
            abs(member(" • Steering wheel").rotation_euler.y - 1.83 * root["rack"])
            < 1e-5
        )
        if root.name == "Tangerine":
            assert abs(member(" • Headlamp lift").rotation_euler.x - 0.735) < 0.0001
        lights = lamps(root)
        assert len(lights) == 4
        for kind, power in lights:
            assert abs(power - (51 if kind == "SPOT" else 7.2 * (0.26 + 0.74 * 0.85)**2)) < 0.0001
        live = list(lens(root))
        assert len(live) >= 2 and min(live) > 3
        root["brake"] = 0.0
        refresh(root)
        assert all(abs(p - 7.2 * 0.26**2) < 1e-5 for kind, p in lamps(root) if kind == "POINT")
        assert 1.0 < min(lens(root)) < 1.25
        for other in roots:
            if other == root:
                continue
            assert all(p == 0 for _, p in lamps(other)) and max(lens(other)) < 0.03
    assert max(chords) < 0.00005, (root.name, max(chords))
    for k in root.keys():
        root[k] = 0.0
    refresh(root)
    tris = sum(
        len(poly.vertices) - 2
        for p in group.objects
        if p.type == "MESH"
        for poly in p.data.polygons
    )
    assert tris == toys[i]["triangles"], (root.name, tris, toys[i]["triangles"])
    report["assets"].append(
        dict(
            name=root.name,
            triangles=tris,
            controls=len(root.keys()),
            hinges=cycle_garage(root, toys[i], radii["FL"]),
            joints_checked=len(chords),
            worst_error=max(chords),
            live_lenses=len(live),
            lights=len(lights),
        )
    )
    print("APPEND", root.name, tris, round(max(chords), 8), flush=True)
for data in [
    *bpy.data.objects,
    *bpy.data.lights,
    *(m.node_tree for m in bpy.data.materials if m.node_tree),
]:
    if data.animation_data:
        for path in data.animation_data.drivers:
            assert path.is_valid and path.driver.is_valid, (data.name, path.data_path)

# Inspect the actual Asset Browser entries and six default scenes in the saved file.
bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
assert len(bpy.data.scenes) == 6 and len(bpy.data.collections) == 7
for i, scene in enumerate(bpy.data.scenes):
    bpy.context.window.scene = scene
    group = bpy.data.collections[names[i]]
    assert scene.camera and group in list(scene.collection.children)
    assert bpy.context.view_layer.objects.active.name == toys[i]["name"]
    assert (
        group.preview
        and group.preview.is_image_custom
        and min(group.preview.image_size) > 100
    )
    assert group.asset_data and "Floor It" in [
        tag.name for tag in group.asset_data.tags
    ]
    report["assets"][i]["preview"] = list(group.preview.image_size)
(home / "evidence/garage.json").write_text(json.dumps(report, indent=2) + "\n")
print(
    "Checked six collection imports, independent steering, springs, lights and packed images.",
    flush=True,
)
