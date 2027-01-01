"""Probe vehicle and camera corridors through the actual GLBs."""

from paths import WAYS, Y, MOON
from roadway import bumps, in_hills, rug_height
from workshop import *
import trimesh
from thrum_pipeline.asset.fabrication.clearance import Clearance


def check(w, files):
    air = w.k == 3
    lanes = np.r_[np.arange(-6.9, -0.35, 0.49), np.arange(0.53, 6.97, 0.49)]
    if air:
        lanes = np.linspace(-6.11, 6.11, 39)
    pts = []
    marks = []
    for s in np.arange(0.0, w.length, 0.42):
        base = w.path.at(s)
        side = w.path.frame(s)[0]
        offset = w.forks(s)
        heights = w.heights(s)
        turf = bumps(w, s, lanes) if in_hills(w, s) else np.zeros_like(lanes)
        runner = (
            rug_height(s, lanes)
            if w.k == 0 and 61.0 < s < 85.0
            else np.zeros_like(lanes)
        )
        for idx, x in enumerate(lanes):
            # Follow Player.rise. Both halves of a fork have a narrower airspace.
            fork = w.start < s < w.end or w.k == 0 and MOON[0] < s < MOON[1]
            if fork and abs(x) < (1.04 if air else .38):
                continue
            h = heights[int(x > 0)] + (0.0 if air else 0.19) + turf[idx] + runner[idx]
            for j in w.jumps:
                if w.k<3 and j.foot()-.22<s<j.lip+.22 and abs(abs(x-j.x)-j.width*.5)<.2:
                    h+=.68
                if (
                    j.foot() - 0.5 < s < j.lip + 0.48
                    and abs(x - j.x) < j.width * 0.5 + 0.7
                ):
                    h += (
                        j.h * np.clip(1.0 - (j.lip - s) / j.ramp, 0.0, 1.0) ** 1.39
                        + 0.32
                    )
            pts.append(base + side * (x + np.sign(x) * offset) + h * Y)
            marks.append((s, x, 1.0 if fork else 0.0))
    pts = np.asarray(pts)
    marks = np.asarray(marks)
    # Reach from below the lowest dive to above the highest climb. Leave
    # room for the spinner and an additional margin for the plane's bank.
    if air:
        side = np.abs(marks[:, 1])
        half = np.where(
            marks[:, 2] > 0, 4.94**2 - (side - 3.83) ** 2, 7.68**2 - side**2
        )
        reach = np.minimum(np.sqrt(half), 5.2) + 1.4
        pts = pts - Y * reach[:, None]
        height = reach * 2
    else:
        height = np.full(len(pts), 4.23)
    failures = 0
    for f in files:
        p = HOME / "assets" / "places" / (f + ".glb")
        m = trimesh.load(p, force="mesh", process=False)
        c = Clearance(m.vertices, m.faces)
        bad = np.flatnonzero(c.distances(pts, Y, float(height.max())) < height)
        print(f, len(pts), "probes", len(bad), "hits")
        if not len(bad):
            continue
        failures += len(bad)
        for group in np.split(bad, np.flatnonzero(np.diff(marks[bad, 0]) > 1.8) + 1):
            print(
                "  s,x",
                np.round(marks[group, :2].min(axis=0), 2),
                np.round(marks[group, :2].max(axis=0), 2),
                "world",
                np.round(pts[group].mean(axis=0), 2),
            )
    return failures


if __name__ == "__main__":
    groups = [
        [
            "bedroom",
            "fort",
            "marmalade",
            "teddy",
            "moon",
            "station",
            "town",
            "alarm",
            "arcade",
            "mixtape",
        ],
        ["kitchen"],
        ["lawn"],
        ["skyroom"],
        ["tub"],
    ]
    hits = sum(check(WAYS[k], v) for k, v in enumerate(groups))
    sys.exit(1 if hits else 0)
