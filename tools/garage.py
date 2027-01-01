"""Build the portable six-scene Blender asset library from the packed tray."""

import sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

home = Path(__file__).resolve().parents[1]
craft = home.parents[1] / "thrum-studio/world-builder/craft"
sys.path.insert(0, str(craft))
sys.path.append(str(craft / ".venv/lib/python3.13/site-packages"))
from thrum_pipeline.asset.fabrication.blender import (
    evaluated_points,
    frame_subject,
    mark_collection_asset,
)

destination = home / "art/blender/Floor It - Garage.blend"
assert Path(bpy.data.filepath).resolve() == home / "art/blender/Floor It.blend"
toys = [
    ("button", "Button", "Teal number eight rally car with spotlights", "Rally"),
    (
        "parcel",
        "Special Delivery",
        "Yellow van with a rocket strapped to its roof",
        "Van",
    ),
    ("comet", "Red Racer", "Open red single-seater with a chrome grille", "Open wheel"),
    (
        "grape",
        "Grape Stomper",
        "Purple monster truck with long-travel suspension",
        "Truck",
    ),
    ("tango", "Tangerine", "Orange wedge with lifting headlamps", "Sports car"),
    ("frank", "Top Dog", "Hot dog roadster with blue wheels and mustard", "Roadster"),
]
# Rebuild the staging only. Each source collection contains a complete movable toy.
original = bpy.context.scene
window = bpy.context.window
assert len(bpy.data.scenes) == 1
cars = [bpy.data.objects[name].users_collection[0] for _, name, *_ in toys]
for group in list(original.collection.children):
    if group not in cars:
        bpy.data.collections.remove(group)
    else:
        original.collection.children.unlink(group)
for text in list(bpy.data.texts):
    bpy.data.texts.remove(text)
original.camera = None


def add(collection, data):
    obj = bpy.data.objects.new(data.name, data)
    collection.objects.link(obj)
    return obj


stage = bpy.data.collections.new("Photo table")
stage.hide_select = True
# A neutral paper sweep and warm white cards. No set pieces inside the reusable toys.
mesh = bpy.data.meshes.new("Matte paper")
mesh.from_pydata(
    [
        (-100, -100, -0.002),
        (100, -100, -0.002),
        (100, 100, -0.002),
        (-100, 100, -0.002),
    ],
    [],
    [(0, 1, 2, 3)],
)
paper = bpy.data.materials.new("Oatmeal paper")
paper.diffuse_color = (0.54, 0.454, 0.384, 1)
paper.roughness = 0.73
mesh.materials.append(paper)
add(stage, mesh)


def softbox(name, xyz, energy, size, tint):
    lamp = bpy.data.lights.new(name, "AREA")
    lamp.shape = "RECTANGLE"
    lamp.size, lamp.size_y = size
    lamp.energy = energy
    lamp.color = tint
    light = add(stage, lamp)
    light.location = xyz
    light.rotation_euler = (
        (Vector((0, 0, 0.61)) - light.location).to_track_quat("-Z", "Y").to_euler()
    )


softbox("Skylight", (3.85, 2.8, 5.3), 640, (3.4, 4.2), (1, 0.81, 0.65))
softbox("Strip", (-1.6, -3.3, 4.8), 440, (5.5, 0.87), (1, 0.93, 0.84))
softbox("Bounce", (-4.3, 3.8, 1.79), 103, (2.3, 2.1), (0.72, 0.83, 1))
softbox("Edge", (2.43, -3.52, 2.8), 194, (1.6, 2.5), (0.81, 0.94, 1))
world = bpy.data.worlds.new("Studio ambience")
world.color = (0.31, 0.30, 0.275)
scenes = [original] + [bpy.data.scenes.new(f"Toy {i + 1}") for i in range(1, len(cars))]
for index, (group, scene, (key, label, desc, kind)) in enumerate(
    zip(cars, scenes, toys, strict=True)
):
    scene.name = f"{index + 1:02d}   {label}"
    window.scene = scene
    scene.collection.children.link(group)
    scene.collection.children.link(stage)
    root = bpy.data.objects[label]
    assert set(root.children_recursive) == set(group.all_objects) - {root}
    assert root.parent is None and not root.animation_data
    root.matrix_world = Matrix.Identity(4)
    for attr in list(root.keys()):
        if isinstance(root[attr], float):
            root[attr] = 0.0
    root.update_tag()
    group.name = f"Floor It - {label}"
    group.instance_offset = (0, 0, 0)
    mark_collection_asset(
        group,
        home / f"captures/portraits/{key}.png",
        author="Floor It!",
        tags=("Floor It", "Toy", "Vehicle", "Rig", kind),
        description=f"{desc}. Select {label} to steer, roll, articulate the four springs and set the lights.",
    )
    scene.world = world
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.preview_samples = 12
    scene.cycles.use_denoising = True
    scene.cycles.use_preview_denoising = True
    scene.cycles.max_bounces = 10
    scene.cycles.transmission_bounces = 7
    scene.render.fps = 24
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1050
    scene.render.filepath = "//renders/" + key
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.14
    camera = add(scene.collection, bpy.data.cameras.new("Portrait - " + label))
    camera.hide_select = True
    scene.camera = camera
    bpy.context.view_layer.update()
    cloud = evaluated_points(
        root.children_recursive, bpy.context.evaluated_depsgraph_get()
    )
    centre = Vector(0.5 * (cloud.min(axis=0) + cloud.max(axis=0)))
    camera.location = centre + Vector((-4.55, 4.39, 3.38 if index != 3 else 2.47))
    camera.rotation_euler = (
        (centre - camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    bpy.context.view_layer.update()
    frame_subject(scene, camera, cloud, fill=(0.855, 0.765))
    for obj in scene.objects:
        obj.select_set(obj == root)
    bpy.context.view_layer.objects.active = root
    bpy.context.view_layer.active_layer_collection = (
        bpy.context.view_layer.layer_collection.children[group.name]
    )
    print(
        "GARAGE", scene.name, len(group.objects), round(camera.data.lens, 2), flush=True
    )
window.scene = original
for area in bpy.context.screen.areas:
    space = area.spaces.active
    if area.type == "VIEW_3D":
        space.shading.type = "SOLID"
        space.shading.color_type = "TEXTURE"
        space.shading.show_cavity = True
        space.overlay.show_overlays = False
        space.region_3d.view_rotation = original.camera.rotation_euler.to_quaternion()
        space.region_3d.view_location = (0, 0, 0.688)
        space.region_3d.view_perspective = "PERSP"
        space.region_3d.view_distance = 5.52
    elif area.type == "PROPERTIES":
        space.context = "OBJECT"
guide = bpy.data.texts.new("START HERE - Floor It")
guide.write("""FLOOR IT!   |   SIX CONTROL RIGS

Use the Scene menu for each of the six cars. Each car is one collection asset.
The root Empty is selected. Its Custom Properties drive the rig.
Try rack = 0.6, distance = 1.0, lamps = 1, brake = 1.
Use open_* sliders from 0 to 1 for doors and access covers.
Tangerine swings out, then lifts. Top Dog gears follow distance.
The four travel controls move individual hubs. Positive means compression.
Animate ride, pitch and roll for the sprung body. Use F12 for the materials.

Use File > Append > this file > Collection > the car in another project.
Disable Instance Collections when you want editable controls.
The lights in Photo table and the scene camera are separate from the car.
Blender axes are +Y forward and +Z up. Position the complete rig by its root.
No external scripts or texture directories are needed.
""")
bpy.data.orphans_purge(do_recursive=True)
assert len(bpy.data.collections) == 7
assert not bpy.data.libraries
for im in bpy.data.images:
    if im.source == "FILE" and im.users > 0:
        assert im.packed_file, im.name
# Save to a staging path before replacing an older library.
temp = destination.with_name(".garage-build.blend")
bpy.ops.wm.save_as_mainfile(filepath=str(temp), compress=True, copy=True)
temp.replace(destination)
print("GARAGE SAVED", destination, destination.stat().st_size, flush=True)
