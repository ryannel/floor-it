"""Sample the bedroom's static colour maps from both 4K driving cameras.

Use the actual solver, field of view, roll and camera spring at half-second
intervals. A ray every 24 display pixels measures source texels on the
nearest triangle. This is a conservative art check, not a GPU visibility
counter. Ignore alpha cutouts, moving toys, overhead graphics and mip bias.
"""

import csv
import math
import subprocess
from collections import defaultdict

import bpy  # noqa: F401  Registers mathutils including its BVH.
import numpy as np
from art_check import GAME, inspect
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from verify import compile_tool

LAYERS = "bedroom alarm arcade mixtape teddy moon station town marmalade fort shortcut"
WIDTH, HEIGHT = 1920, 2160
PITCH = 24
OFFSETS = np.array(
    [
        [x - WIDTH * 0.5, HEIGHT * 0.5 - y]
        for x in range(PITCH // 2, WIDTH, PITCH)
        for y in range(PITCH // 2, HEIGHT, PITCH)
    ]
)


class Room:
    def __init__(self):
        points, texels, indices, sections = [], [], [], []
        self.labels = []
        first = 0

        def add(pos, faces, material, uv, size):
            nonlocal first
            points.append(pos)
            texels.append(
                np.zeros((len(pos), 2), np.float32)
                if uv is None
                else uv * np.array(size, np.float32)
            )
            indices.append(faces.astype(np.int32) + first)
            sections.append(np.full(len(faces), len(self.labels), np.int32))
            self.labels.append(f"{name}/{material}")
            first += len(pos)

        for name in LAYERS.split():
            inspect(GAME / "assets" / "places" / (name + ".glb"), HEIGHT / 2, add)

        self.pos = np.concatenate(points)
        self.uv = np.concatenate(texels)
        self.faces = np.concatenate(indices)
        self.sections = np.concatenate(sections)
        self.bvh = BVHTree.FromPolygons(self.pos, self.faces, all_triangles=True)

    def sample(self, frame):
        def vector(prefix):
            return np.array([float(frame[prefix + "_" + axis]) for axis in "xyz"])

        eye = Vector(vector("eye"))
        forward, up = vector("fw"), vector("up")
        rotation = np.array([np.cross(forward, up), up, forward]).T
        focal = HEIGHT * 0.5 / math.tan(math.radians(float(frame["field"])) * 0.5)
        vectors = forward + OFFSETS @ rotation[:, :2].T / focal
        hits = np.array(
            [
                (i, d) if i is not None else (-1, 0)
                for _, _, i, d in (
                    self.bvh.ray_cast(eye, Vector(ray), 414) for ray in vectors.tolist()
                )
            ]
        )
        seen = hits[:, 0] >= 0
        ids = hits[seen, 0].astype(int)
        xy = OFFSETS[seen] / focal
        z = hits[seen, 1] / np.sqrt(1 + (xy**2).sum(axis=1))

        # Screen derivative at the hit. Project the two edges onto the
        # image plane and solve for two one-texel steps on that triangle.
        faces = self.faces[ids]
        a, b, c = self.pos[faces].transpose(1, 0, 2)
        u, v, w = self.uv[faces].transpose(1, 0, 2)
        uv = np.stack((v - u, w - u), axis=1).astype(float)
        mapped = (np.abs(np.linalg.det(uv)) > 1e-7) & (z > 0.01)
        edges = np.stack((b - a, c - a), axis=1)[mapped] @ rotation
        flat = edges[:, :, :2] - edges[:, :, 2:] * xy[mapped, None, :]
        pixels = flat * (focal / z[mapped])[:, None, None]
        mapped_ids = self.sections[ids[mapped]]
        transform = np.linalg.solve(uv[mapped], pixels)
        # One scalar for coverage, one for an especially stretched direction.
        steps = np.linalg.svd(transform, compute_uv=False)
        return mapped_ids, np.sqrt(np.prod(steps, axis=1)), steps[:, 0]


def report():
    logs = GAME / "target" / "detail"
    logs.mkdir(parents=True, exist_ok=True)
    with (logs / "duel.log").open("w") as log:
        subprocess.run(
            [compile_tool("art-drive", "tools/duel.rs"), logs, "0", "normal", "uhd"],
            check=True,
            stdout=log,
            stderr=subprocess.STDOUT,
            cwd=GAME,
        )
    with (logs / "view.csv").open() as source:
        drive = list(csv.DictReader(source))
    room = Room()
    bands = defaultdict(list)
    views = 0
    for seat in range(2):
        lap = [f for f in drive if int(f["seat"]) == seat and 0 < float(f["time"]) < 36]
        if len(lap) < 4000:
            raise RuntimeError(f"Short camera run on seat {seat + 1}")
        for frame in lap[::60]:
            ids, size, stretch = room.sample(frame)
            for tag in np.unique(ids):
                present = tag == ids
                bands[room.labels[tag]].append(
                    np.column_stack((size[present], stretch[present]))
                )
            views += 1
    measurements = {k: np.vstack(v) for k, v in bands.items()}
    total = np.vstack(list(measurements.values()))
    over = (total[:, 0] > 4).mean()
    print(
        f"{len(total):,} mapped hits in {views} views. Above 4 pixels/texel {over:.3%}"
    )
    with (logs / "materials.csv").open("w", newline="") as out:
        rows = csv.writer(out)
        rows.writerow(["material", "samples", "median", "p95", "long_axis_p95"])
        for name in sorted(measurements):
            data = measurements[name]
            median, high = np.percentile(data[:, 0], [50, 95])
            peak = np.percentile(data[:, 1], 95)
            rows.writerow(
                [name, len(data), round(median, 3), round(high, 3), round(peak, 3)]
            )
    if len(total) < 600_000 or over > 0.005:
        raise SystemExit(
            "Check coverage and stretched maps in target/detail/materials.csv"
        )


if __name__ == "__main__":
    report()
