"""Use the same rig and paint as the garage to photograph the app icon."""

from pathlib import Path
import runpy
import sys
import bpy
import numpy as np
from mathutils import Vector

tools = Path(__file__).resolve().parent
sys.argv = [
    sys.argv[0],
    "--",
    "--only",
    "0",
    "--angle",
    ".441",
    "--yaw",
    "-.165",
    "--ev",
    ".36",
    "--width",
    "1280",
    "--samples",
    "48",
    "--no-render",
]
baked = runpy.run_path(str(tools / "render_toybox.py"))
scene = bpy.context.scene
scene.render.film_transparent = True
scene.render.resolution_y = scene.render.resolution_x
scene.render.image_settings.color_mode = "RGBA"
output = tools.parent / "art" / "mark" / "Button.png"
output.parent.mkdir(parents=True, exist_ok=True)
scene.render.filepath = str(output)
cam = scene.camera
cam.data.dof.use_dof = False
cam.data.lens = 107.0
root = bpy.data.objects["Button"]
root["rack"] = -0.69
root["distance"] = 0.171
root.update_tag()
bpy.context.view_layer.update()
for ob in scene.objects:
    if ob.type == "MESH" and ob not in root.children_recursive:
        ob.hide_render = True
from bpy_extras.object_utils import world_to_camera_view

for _ in range(3):
    bpy.context.view_layer.update()
    screen = np.array(
        [
            world_to_camera_view(scene, cam, ob.matrix_world @ v.co)[:2]
            for ob in root.children_recursive
            if ob.type == "MESH" and not ob.hide_render
            for v in ob.data.vertices
        ]
    )
    extent = np.ptp(screen, axis=0).max()
    shift = screen.min(0) * 0.5 + screen.max(0) * 0.5 - 0.5
    cam.data.shift_x += float(shift[0])
    cam.data.shift_y += float(shift[1])
    cam.data.lens *= 0.979 / extent
bpy.ops.render.render(write_still=True)
