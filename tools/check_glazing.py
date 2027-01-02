"""Check the fitted seats, panels and fittings against the exposed glazing.

Run this after the geometry and travel checks. A clean silhouette can hide
a cab detail piercing the window. Measure how far each crossing reaches
into the visible area, allowing only for the thickness of the surrounding
gasket. The larger sections below are the three exposed metal or painted
rails that hold the edge of a curved screen.
"""

from collections import Counter
import json
from pathlib import Path
import numpy as np
from thrum_pipeline.asset.fabrication.crossings import crossings

import deliver
from inspect_toys import Clearance, geom, triangle_count
from rival_garage import MODELS
from glazing import split


# Toy-local distance from the edge. Includes the corners of the stamped surround.
LIP = 0.006
RAILS = {
    ("comet", "Polished nickel"): 0.024,
    ("comet", "Gunmetal"): 0.018,
    ("static", "Enamel / Plum rim"): 0.014,
    ("orbit", "Polished steel"): 0.010,
}


def distance_to_seal(vertices, faces, points):
    # A pressing and its dome may share an edge across two primitives.
    xyz, indices = np.unique(vertices, axis=0, return_inverse=True)
    ed = Counter(
        tuple(sorted((e[i - 1], e[i])))
        for e in indices.ravel()[faces]
        for i in range(3)
    )
    rim = [edge for edge, n in ed.items() if n == 1]
    if not rim:
        raise ValueError("expected open sheets with a seal around each edge")
    a, b = xyz[np.asarray(rim)].transpose(1, 0, 2)
    span = b - a
    proj = span / (span * span).sum(axis=1, keepdims=True)
    return np.array(
        [
            np.linalg.norm(
                (x - a)
                - np.clip(np.sum((x - a) * proj, axis=1, keepdims=True), 0, 1) * span,
                axis=1,
            ).min()
            for x in points
        ]
    )


def contact(body, glass):
    p, f, materials = geom(body)
    w, g, _ = geom(glass)
    overlaps = Clearance(p, f).tree.overlap(Clearance(w, g).tree)
    if not overlaps:
        return [], 0
    ij = np.asarray(sorted(overlaps))
    i, j = ij.T
    faces = p[f[i]]
    idx, pts = crossings(faces, w[g[j]])
    # Include the midpoint. A long piece can cut the entire sheet from edge to edge.
    counts = np.bincount(idx, minlength=len(i))
    means = np.zeros((len(i), 3))
    np.add.at(means, idx, pts)
    cut = np.flatnonzero(counts >= 2)
    means = means[cut] / counts[cut, None]
    idx = np.r_[idx, cut]
    pts = np.concatenate([pts, means])
    distances = distance_to_seal(w, g, pts)
    return [
        (materials[i[k]], float(d), x)
        for k, d, x in zip(idx, distances, pts)
        if d > 1.0e-5
    ], int(np.count_nonzero(counts == 0))


def audit(name, mech):
    maxima = {}
    missing = 0
    faults = []
    panes = 0
    # Open the lids and doors together. The independent pairs and hardware
    # around each hinge get a denser sweep in check_openings and rival_check.
    poses = [("race", {}, False)]
    for p in (0.0, 0.04, 0.088, 0.16, 0.28, 0.39, 0.5, 0.75, 1.0):
        poses.append((f"bench {p:.3f}", {key: p for key in mech.leaves}, True))

    for label, pose, details in poses:
        obj = mech.sample(pose, details=details)
        glass = split(obj, deliver.pane, "Glass")
        if not glass.parts:
            if panes or name not in ("frank", "kickflip", "dodgem", "soapbox"):
                raise AssertionError(f"{name} lost its glass in {label}")
            return dict(name=name, triangles=0, poses=0)
        if not panes:
            panes = triangle_count(glass)
        assert triangle_count(glass) == panes, (name, label, "glass count")
        hits, lost = contact(obj, glass)
        missing += lost
        for mat, d, x in hits:
            maxima[mat] = max(maxima.get(mat, 0.0), d)
            if d > RAILS.get((name, mat), LIP):
                faults.append((d, mat, label, x))
    if missing:
        raise AssertionError(f"{name} has {missing} unresolved overlaps to inspect")
    if faults:
        d, m, l, x = max(faults, key=lambda hit: hit[0])
        raise AssertionError(
            f"{name} {l} {m} crosses {d:.5f} from the glass edge at {x.round(5)}"
        )
    return dict(
        name=name,
        triangles=panes,
        poses=len(poses),
        maximum_inset={m: round(d, 6) for m, d in sorted(maxima.items())},
        unresolved_pairs=missing,
    )


def check_shading(key, named, glass):
    """Catch folded elbows and creases even on toys without windows.

    Compare the geometric and interpolated normal at each triangle's
    centre, on each side of the glass as well as on moving hardware.
    The area-weighted tolerance excludes dust below casting precision.
    """
    count = 0
    for part, shape in [*named.items(), ("glass", glass)]:
        for material, (points, normals, _, faces) in shape.batches():
            p = points[faces].astype(np.float64)
            flat = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            smooth = normals[faces].astype(np.float64).mean(axis=1)
            dot = np.einsum("ij,ij->i", flat, smooth)
            bad = dot < -1e-8
            if np.any(bad):
                point = p[np.argmin(dot)].mean(axis=0).round(5)
                raise AssertionError(
                    f"{key} {part} {material.name} has {bad.sum()} reversed faces near {point}"
                )
            count += len(faces)
    if not count:
        raise AssertionError(f"{key} has no faces")
    return count


def fleet():
    for k, key in enumerate(deliver.NAMES):
        yield key, *deliver.parts(k)
    for m in MODELS:
        yield m.key, *m.parts()


if __name__ == "__main__":
    result = []
    for key, named, glass in fleet():
        tested = check_shading(key, named, glass)
        row = audit(key, named[key].mechanism)
        row["faces_with_shading_checked"] = tested
        result.append(row)
        print(
            key,
            row["triangles"],
            row["poses"],
            row.get("unresolved_pairs", 0),
            flush=True,
        )
    evidence = Path(__file__).resolve().parents[1] / "evidence/glazing.json"
    evidence.write_text(json.dumps(result, indent=2) + "\n")
