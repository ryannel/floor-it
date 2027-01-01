"""Use Tripo as a set of vernier measurements, never as the render mesh."""

from workshop import HOME, CRAFT, np
from thrum_pipeline.asset.fabrication.gauge import align_mesh, Gauge, silhouette_scores
import subprocess
import json
import hashlib
from pathlib import Path
from functools import lru_cache
from scipy.interpolate import RegularGridInterpolator
from thrum_pipeline.asset.fabrication.rollers import trace_wheel

NAMES = ["button", "parcel", "comet", "grape", "tango", "frank"]
LENGTH = [2.83, 2.88, 2.94, 3.01, 2.96, 2.97]
GUESTS = [
    "skipper",
    "scoops",
    "orbit",
    "chomp",
    "cabbie",
    "whistle",
    "alarm",
    "static",
    "matchstick",
    "kickflip",
    "dodgem",
    "sunset",
    "soapbox",
    "rally",
]
TAGS = NAMES + GUESTS
LENGTH.extend(
    [
        2.84,
        2.77,
        3.01,
        3.13,
        3.086,
        2.88,
        3.126,
        2.983,
        3.032,
        2.75,
        2.765,
        3.224,
        2.875,
        3.071,
    ]
)
FRONT = [(1, 0, 0)] * len(TAGS)


def folder(i):
    return HOME / "art/tripo" / TAGS[i]


def source(i):
    return folder(i) / "source.glb"


def read(i):
    src = source(i)
    sha = hashlib.sha256(src.read_bytes()).hexdigest()
    receipt = json.loads((src.parent / "studio.json").read_text())
    if receipt["sha256"] != sha:
        raise ValueError("Reference checksum changed")
    dest = HOME / "target/bench" / TAGS[i] / "expanded.glb"
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["node", CRAFT / "pipeline/glb_expand.mjs", src, dest], check=True)
    import trimesh

    ref = trimesh.load(dest, force="mesh", process=False)
    return align_mesh(ref.vertices, front=FRONT[i], length=LENGTH[i]), ref.faces, sha


def measure_wheels(z, y, side, tandem=False):
    # A through-spoked coaster has three or more hits on the same scanline.
    # Trace the outer contour on both sides of the footprint independently.
    windows = [(-1.6, -0.135)]
    windows.extend([(0.141, 0.796), (0.805, 1.52)] if tandem else [(0.135, 1.6)])
    outside = np.nanmax(side) * 0.731
    circles = []
    for window in windows:
        fit = trace_wheel(
            z, y, side, window=window, outside=outside, radii=(0.127, 0.621)
        )
        circles.append(
            dict(
                z=round(fit.centre, 4),
                height=round(fit.height, 4),
                r=round(fit.radius, 4),
                samples=fit.samples,
                median_error=round(fit.median_error, 5),
            )
        )
    return circles


def retrace(i):
    """Refresh the wheel measurements from the untouched depth maps."""
    meta = folder(i) / "calipers.json"
    values = json.loads(meta.read_text())
    with np.load(folder(i) / "calipers.npz") as grid:
        wheels = measure_wheels(grid["z"], grid["y"], grid["side"], TAGS[i] == "alarm")
    values["wheels"] = wheels
    meta.write_text(json.dumps(values, indent=2) + "\n")
    print(values["toy"], [(wheel["z"], wheel["r"]) for wheel in wheels], flush=True)


def observe(i):
    p, f, sha = read(i)
    probe = Gauge(p, f)
    # Ordered half sections. A miss remains NaN, even near the outline.
    z = np.linspace(-1.6, 1.6, 641)
    x = np.linspace(0.0, 1.24, 249)
    y = np.linspace(0.0005, 2.6005, 521)
    side = probe.symmetrical_width(y[:, None], z)
    roof = probe.face(1, z, x[:, None])
    offside = probe.face(1, z, -x[:, None])
    roof = np.where(
        np.isnan(roof),
        offside,
        np.where(np.isnan(offside), roof, 0.5 * (roof + offside)),
    )
    nose = probe.face(2, x, y[:, None], positive=False)
    tail = probe.face(2, x, y[:, None])
    wheels = measure_wheels(z, y, side, TAGS[i] == "alarm")
    meta = dict(
        toy=TAGS[i],
        source_sha256=sha,
        triangles=int(len(f)),
        size=np.round(probe.hi - probe.lo, 5).tolist(),
        front=FRONT[i],
        wheels=wheels,
    )
    (folder(i) / "calipers.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(i, meta["size"], len(f), wheels, flush=True)
    np.savez_compressed(
        folder(i) / "calipers.npz",
        x=x,
        y=y,
        z=z,
        **{
            k: v.astype("f")
            for k, v in dict(side=side, roof=roof, nose=nose, tail=tail).items()
        },
    )
    return meta


class Calipers:
    def __init__(self, i):
        self.meta = json.loads((folder(i) / "calipers.json").read_text())
        self.tables = {}
        with np.load(folder(i) / "calipers.npz") as data:
            for label, axes in zip(
                ["side", "roof", "nose", "tail"], ["yz", "xz", "yx", "yx"]
            ):
                f = RegularGridInterpolator(
                    tuple(data[k] for k in axes), data[label], bounds_error=False
                )
                setattr(self, label, f)
                self.tables[label] = data[label]
        self.dims = np.array(self.meta["size"])
        self.front = self.meta["wheels"][0]
        self.rear = self.meta["wheels"][-1]

    def widths(self, y, z):
        return self.side((y, z))

    def heights(self, x, z):
        return self.roof((np.abs(x), z))

    def width_report(self, y, z):
        print("    z      top   ", " ".join("%5.2f" % v for v in y))
        for t in z:
            p = self.side((y, t))
            h = self.heights(0.0, t)
            print(
                "%6.3f    %5.3f  " % (t, h),
                " ".join(("  -- " if not np.isfinite(v) else "%5.3f" % v) for v in p),
            )


@lru_cache(None)
def gauge(k):
    return Calipers(k)


if __name__ == "__main__":
    import sys

    for i in range(6, len(TAGS)) if "--rivals" in sys.argv else range(6):
        if not source(i).exists():
            continue
        if not (folder(i) / "calipers.npz").exists() or "--refresh" in sys.argv:
            observe(i)
        elif "--wheels" in sys.argv:
            retrace(i)
