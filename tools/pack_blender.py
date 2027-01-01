"""Store the source scenes with portable file paths and their packed textures."""

from pathlib import Path
import sys
import bpy


def portable():
    for scene in bpy.data.scenes:
        scene.render.filepath = "//renders/" + bpy.path.clean_name(scene.name) + "-"
    for image in bpy.data.images:
        if not image.packed_files:
            continue
        image.filepath_raw = "//textures/" + Path(image.filepath).name
        for packed in image.packed_files:
            packed.filepath = "//textures/" + Path(packed.filepath).name
    bpy.ops.file.make_paths_relative()


def batch():
    root = Path(__file__).resolve().parents[1]
    incoming = root / "art/blender"
    dst = root / "target/portable-blend"
    for src in sorted(incoming.rglob("*.blend")):
        bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
        bpy.context.preferences.filepaths.save_version = 0
        packed = sum(len(i.packed_files) for i in bpy.data.images)
        counts = len(bpy.data.objects), len(bpy.data.scenes), packed
        out = dst / src.relative_to(incoming)
        out.parent.mkdir(parents=True, exist_ok=True)
        portable()
        bpy.ops.wm.save_as_mainfile(
            filepath=str(out), compress=True, copy=True, relative_remap=False
        )
        bpy.ops.wm.open_mainfile(filepath=str(out), load_ui=False, use_scripts=False)
        assert counts == (
            len(bpy.data.objects),
            len(bpy.data.scenes),
            sum(len(i.packed_files) for i in bpy.data.images),
        )
        assert not any(
            i.source == "FILE" and i.filepath and not i.packed_files
            for i in bpy.data.images
        )
        print("Checked", src.name, counts, flush=True)
        if "--first" in sys.argv:
            break


if __name__ == "__main__":
    batch()
