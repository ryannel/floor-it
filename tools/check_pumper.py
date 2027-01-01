"""Local visibility and panel fit checks for the pumper, independent of global silhouettes.

Cast through the actual triangles in the same frame as the toy. A thin seal
below the front pressing, space for the moving wheels and the cab bulkhead
are separate requirements. A matching outline alone cannot establish them.
"""

import json
import numpy as np
from inspect_toys import Gauge, geom, HOME
from rival_garage import MODELS
import rival_alarm as design


def metal(part):
    points, faces, finishes = geom(part)
    return Gauge(points, faces[np.array(finishes) == design.r.name])


def seams(a):
    # A horizontal sweep across the mouth, sampled every 1/4000 unit
    # vertically. Check the visible bottom edge of the lid against the
    # visible top of the fixed return, excluding the two compound corners.
    cap = next(leaf for leaf in a.joints() if leaf.key == "bonnet")
    fixed = metal(a.frame(details=False))
    moving = metal(cap)
    lip = design.hood_skin()[0, ::-1]
    x = np.linspace(-0.303, 0.303, 141)
    y = np.interp(x, lip[:, 0], lip[:, 1])
    z = np.interp(x, lip[:, 0], lip[:, 2])
    step = 0.00025
    dy = np.arange(-0.044, 0.009, step)[:, None]

    def shell(g):
        return g.face(2, x, y + dy, positive=False) < z + 0.006

    lower = shell(fixed)
    upper = shell(moving)
    assert lower.any(axis=0).all() and upper.any(axis=0).all()
    lo = np.where(lower, dy, -np.inf).max(axis=0)
    hi = np.where(upper, dy, np.inf).min(axis=0)
    gap = hi - lo
    return dict(
        columns=len(x),
        pitch=step,
        minimum=float(gap.min()),
        maximum=float(gap.max()),
        median=float(np.median(gap)),
    )


def bulkhead(a):
    # See through neither side of the cab / pump junction. Omit the
    # removable doors, all six wheels, glazing and interior trim.
    v, f, mat = geom(a.frame(details=False))
    g = Gauge(v, f[np.array(mat) != "Canopy"])
    z = np.arange(-0.158, 0.063, 0.0023)
    y = np.arange(0.421, 1.229, 0.0021)[:, None]
    a = g.face(0, y, z)
    b = g.face(0, y, z, positive=False)
    holes = (~np.isfinite(a)) | (~np.isfinite(b))
    empty = np.argwhere(holes)
    return dict(
        rays=a.size * 2,
        through=int(holes.sum()),
        example_yz=[float(y[empty[0, 0], 0]), float(z[empty[0, 1]])]
        if len(empty)
        else None,
    )


def wheels(a, d):
    g = metal(a.frame(details=False))
    levels = []
    for axle, z in [(0, d.f), (2, d.b - 0.319), (2, d.b + 0.319)]:
        top = 2 * d.radius(axle)
        y = np.arange(top, 0.914, 0.0005)
        first = y[g.face(0, y, z) > 0.60]
        levels.append(round(float(first.min() - top), 6))
    return levels


def report():
    model = MODELS[6]
    a = model.casting()
    data = {"joint": seams(a), "cab": bulkhead(a), "arch_at_rest": wheels(a, model.d)}
    print(json.dumps(data, indent=2))
    assert 0 < data["joint"]["minimum"] <= data["joint"]["maximum"] <= 0.005
    assert data["cab"]["through"] == 0
    assert all(0.016 < v < 0.079 for v in data["arch_at_rest"])
    (HOME / "evidence/pumper-fit.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    report()
