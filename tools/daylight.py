"""Light the assembled bedroom, including the space the two players can drive through."""

from argparse import ArgumentParser
import json
from pathlib import Path
import math
import os
import subprocess
import time

import numpy as np
from scipy.ndimage import gaussian_filter
import trimesh

HOME = Path(__file__).resolve().parents[1]
CACHE = HOME / "target/daylight"
PLACES = (
    "bedroom",
    "fort",
    "teddy",
    "marmalade",
    "moon",
    "station",
    "town",
    "alarm",
    "arcade",
    "mixtape",
    "shortcut",
)
# Sub-cell details sit on an opaque shape. Trees beyond the wall don't belong
# to the enclosed volume. They continue to cast the renderer's direct shadows.
SKIP = {
    "Fleece",
    "Wool loops",
    "Fibres",
    "pnwbark",
    "alder",
    "dogwood",
    "deerfern",
    "salmonberry",
    "pnwforbs",
    "huckleberry",
    "Topstitch",
    "Pile",
    "Lawn tips",
    "Thread",
}
LOW = [-79.0, 0.0, -151.0]
HIGH = [264.0, 145.0, 112.0]
CELLS = [192, 82, 148]


def room():
    # Ignore tiny fittings and invisible surfaces. Collapse similar reflectances
    # so the TLAS can partition the scene without thousands of identical prims.
    parts = {}
    for place in PLACES:
        scene = trimesh.load(HOME / "assets/places" / (place + ".glb"), process=False)
        for node in scene.graph.nodes_geometry:
            transform, key = scene.graph[node]
            mesh = scene.geometry[key]
            mat = mesh.visual.material
            if (
                mat.name in SKIP
                or mat.name.startswith("Fibres /")
                or mat.alphaMode == "BLEND"
            ):
                continue
            p = trimesh.transform_points(mesh.vertices, transform)
            if np.ptp(p, axis=0).max() < 0.34:
                continue
            faces = np.asarray(mesh.faces)
            tri = p[faces]
            area = (
                np.linalg.norm(
                    np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=-1
                )
                * 0.5
            )
            keep = area > 0.035
            if not keep.any():
                continue
            base = mat.baseColorFactor
            linear = np.ones(3) if base is None else base[:3] / 255.0
            if mat.baseColorTexture:
                data = (
                    np.asarray(mat.baseColorTexture.convert("RGB"), np.float32)[
                        ::8, ::8
                    ]
                    / 255.0
                )
                linear = linear * (data**2.2).mean(axis=(0, 1))
            group = tuple(
                np.maximum(0, np.minimum(15, np.round(linear * 15))).astype(int)
            )
            # Group geometry spatially as well, so short rays through the
            # clutter by the desk have no work to do at the other end.
            bucket = np.floor(tri[keep].mean(axis=1) / 36.0).astype(np.int32)
            ii = faces[keep]
            for xyz in np.unique(bucket, axis=0):
                chosen = ii[(bucket == xyz).all(axis=1)]
                part = parts.setdefault(
                    (group, *xyz),
                    dict(
                        colour=(np.array(group) / 15.0).tolist(),
                        positions=[],
                        indices=[],
                    ),
                )
                vertex, index = np.unique(chosen.reshape(-1), return_inverse=True)
                part["indices"].extend((index + len(part["positions"])).tolist())
                part["positions"].extend(np.round(p[vertex], 5).tolist())
    return list(parts.values())


def sun_direction(height=21.8, bearing=294.5):
    h, b = map(math.radians, (height, bearing))
    return [math.sin(b) * math.cos(h), math.sin(h), -math.cos(b) * math.cos(h)]


def trace(baker, cells, samples):
    CACHE.mkdir(parents=True, exist_ok=True)
    parts = room()
    settings = dict(
        cells=cells,
        low=LOW,
        high=HIGH,
        toward_sun=sun_direction(),
        sun=[4.65, 4.14, 3.54],
        fill=[0.246, 0.258, 0.304],
        bounces=3,
        samples=samples,
    )
    source = CACHE / "scene.json"
    dest = CACHE / "light.f32"
    print(
        len(parts),
        "parts,",
        sum(len(p["indices"]) for p in parts) // 3,
        "triangles,",
        np.prod(cells) * samples,
        "rays",
        flush=True,
    )
    with source.open("w") as f:
        json.dump(dict(sky=settings, parts=parts), f, separators=(",", ":"))
    start = time.monotonic()
    subprocess.run([baker, source, dest], check=True)
    print("Baked in %.2fs" % (time.monotonic() - start))
    return dest


def volume(src, cells):
    x, y, z = cells
    f = np.fromfile(src, dtype="<f4").reshape((z, y, x, 13))
    assert np.isfinite(f).all()
    # Nearby surfaces vary little within a few cm on the real floor. Denoise
    # the smooth indirect field while preserving the sharp window projection.
    for band in range(12):
        f[..., band] = gaussian_filter(
            f[..., band], sigma=(0.83, 0.56, 0.83), mode="nearest"
        )
    out = np.zeros((z, 4, y, x, 4), dtype=np.uint8)
    for k in range(4):
        coeff = f[..., k * 3 : k * 3 + 3]
        # Bring up reflected light without raising direct sun or clipping the window.
        coeff *= np.asarray(BOUNCE_GAIN, dtype=np.float32)
        if k == 0:
            encode = coeff * 127.5
        else:
            encode = 128.0 + coeff * 100.0
        out[:, k, :, :, :3] = np.clip(np.rint(encode), 0, 255).astype(np.uint8)
    out[:, 0, :, :, 3] = np.rint(f[..., 12] * 255.0).astype(np.uint8)
    print(
        "Irradiance Y+",
        np.round(
            np.percentile(f[:, :4, :, 1] + f[:, :4, :, 7], [1, 10, 50, 80, 95, 99]), 3
        ),
    )
    return out


# All three maps must use the same scene snapshot. The lower XZ face
# corresponds to the varnished boards. Reflection tiles only need to span
# the space the toys can get to, including the bridge and airborne poses.
FLOOR = dict(
    origin=[LOW[0], 0.094, LOW[2]],
    span=[HIGH[0] - LOW[0], HIGH[2] - LOW[2]],
    size=[1856, 1424],
    samples=52,
    reach=21.0,
)
REFLECTIONS = dict(side=96, cells=[19, 3, 15], height=17.4)
BOUNCE_GAIN = [3.03, 3.21, 3.42]


def bake(baker, output, check):
    source = trace(baker, CELLS, 80)
    field = volume(source, CELLS)
    targets = {"daylight.rgba": field.tobytes()}
    for name, config in (("ground", FLOOR), ("specular", REFLECTIONS)):
        settings = CACHE / f"{name}.json"
        settings.write_text(json.dumps(config))
        raw = CACHE / f"{name}.bin"
        subprocess.run([baker, CACHE / "scene.json", raw, settings], check=True)
        if name == "ground":
            width, height = FLOOR["size"]
            values = np.fromfile(raw, dtype=np.uint8).reshape((height, width))
            result = gaussian_filter(values.astype(np.float32), 0.646)
            targets[raw.name] = result.round().astype(np.uint8).tobytes()
        else:
            assert raw.stat().st_size == 4 * math.prod(REFLECTIONS["cells"]) * sum(
                (REFLECTIONS["side"] >> mip) ** 2 for mip in range(4)
            )
            targets[raw.name] = raw.read_bytes()
    output.mkdir(parents=True, exist_ok=True)
    for name, pixels in targets.items():
        dest = output / name
        print(name, len(pixels), "bytes")
        if check:
            if not dest.is_file() or dest.read_bytes() != pixels:
                raise RuntimeError(f"{dest} differs from a fresh bake")
        else:
            temp = dest.with_suffix(dest.suffix + ".tmp")
            temp.write_bytes(pixels)
            temp.replace(dest)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--baker", type=Path, help="Prebuilt Thrum sky_volume executable")
    cli.add_argument(
        "--to", type=Path, default=HOME / "src", help="Directory for all three fields"
    )
    cli.add_argument(
        "--check", action="store_true", help="Compare the existing maps to a fresh bake"
    )
    args = cli.parse_args()
    if not args.baker:
        sdk = Path(
            os.environ.get("FLOOR_IT_ENGINE", HOME.parents[1] / "thrum-studio/engine")
        ).resolve()
        result = subprocess.run(
            [
                sdk / "dev",
                "cargo",
                "build",
                "--offline",
                "--release",
                "-p",
                "thrum-lightbake",
                "--example",
                "sky_volume",
                "--message-format=json-render-diagnostics",
            ],
            cwd=sdk,
            stdout=subprocess.PIPE,
            text=True,
            check=True,
        )
        messages = (
            json.loads(line)
            for line in result.stdout.splitlines()
            if line.startswith("{")
        )
        args.baker = Path(
            next(
                m["executable"]
                for m in messages
                if m.get("executable") and m["target"]["name"] == "sky_volume"
            )
        )
    bake(args.baker, args.to, args.check)
