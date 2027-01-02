"""Cook fixed scenery at bumper height from the game models. Off-course is playable.

Routes or decals never supply a solid. Moving game objects have their own
tests. The generated lips, including the moving ruler, carry a layer tag.
"""

import sys
import hashlib

import numpy as np
from scipy.spatial import cKDTree
import trimesh
from thrum_pipeline.asset.fabrication.contour import section_xz
from kerbs import pieces, SHORTCUT
from roadway import ROAD, PIER
from paths import WAYS, HOME

SCENES = [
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
]
SOFT = {
    "Pile",
    "Crayon supporters",
    "Folding paper",
    "AV cable",
    "Saturday knits",
    "Fleece piping",
    "French seam",
    "Double welt",
    "Wool loops",
    "Fleece",
    "Star quilt",
    "Thread",
    "Fibres",
    "Lawn tips",
    "Fresh cut lawn",
    "Lawn",
    "Dandelion",
    "Molehill",
    "salmonberry",
    "pnwforbs",
    "deerfern",
    "alder",
    "huckleberry",
}
FORMAT = np.dtype([("tag", "<u4"), ("points", "<f4", (2, 2))])


def record(tag, lines):
    data = np.empty(len(lines), FORMAT)
    data["tag"] = tag
    data["points"] = lines
    return data


def strip(kind, world):
    return record(kind, np.stack((world[:-1, ::2], world[1:, ::2]), axis=1))


def solids(name, band):
    scene = trimesh.load(HOME / "assets/places" / (name + ".glb"), process=False)
    for node in scene.graph.nodes_geometry:
        tf, key = scene.graph[node]
        obj = scene.geometry[key]
        material = obj.visual.material.name
        # The trees are seen only through the upstairs windows. Keep their
        # branches out of the obstacle map even below the floor.
        if name == "bedroom" and material in {"pnwbark", "dogwood"}:
            continue
        if (
            material in SOFT
            or material.startswith("Fibres /")
            or material.startswith(ROAD)
        ):
            continue
        if material.startswith("Padded /"):
            start = 14
        elif material.startswith(PIER):
            start = 9
        else:
            start = 4
        pos = trimesh.transform_points(obj.vertices, tf)
        bot, top = pos[:, 1].min(), pos[:, 1].max()
        for level, h in enumerate(band):
            if bot <= h < top:
                cut, ids = section_xz(pos, obj.faces, h)
                if len(ids):
                    yield record(start + level, cut)


def make(w):
    # The playable floor and the ramps are sampled by the tyre solver.
    # Exclude their sections between the rails, including under the loft.
    s = np.arange(0.0, w.length, 0.12)
    centre = w.path.at(s)
    tree = cKDTree(centre[:, ::2])
    offset = w.forks(s)
    # Extrude neither the lane nor the tape. Keep the actual ends of objects
    # such as blocks or cases. Loose pencils have their own moving shapes.
    # The bedroom includes the far skirting
    # boards too. There is real drivable floor all the way to those walls.
    raw = []
    for name in SCENES[w.k]:
        items = list(solids(name, [0.354, 0.88, 1.52, 2.7, 4.4]))
        if not items:
            continue
        data = np.concatenate(items)
        mid = data["points"].mean(axis=1)
        dist, idx = tree.query(mid)
        x = dist - offset[idx]
        keep = (x > 7.23) | ((data["tag"] >= 9) & (data["tag"] < 14))
        if w.k != 0:
            keep &= x < 27.0
        raw.append(data[keep])
        print(name, len(raw[-1]), "scenery sections")
    for kind, ss, edges, _ in pieces(w):
        raw.append(strip(kind, edges))
    if w.k == 0:
        from shortway import line_at, chord, inner

        a, b, *_ = chord(w)
        ss = np.linspace(a, b, 131)
        for right in (False, True):
            # One rail, two faces. A car on the floor can scrape the outside
            # just as one on the ruler can skim its inside. The rolled ends
            # at the two gates are solved with the leading bumper in play.
            line = np.array(
                [line_at(w, t, 7.176 if right else inner(w, t)) for t in ss]
            )
            raw.append(strip(SHORTCUT, line))
            # The floor face uses the same skid profile as the deck.
    data = np.concatenate(raw)
    delta = data["points"][:, 0] - data["points"][:, 1]
    data = data[(delta**2).sum(axis=1) > 1.0e-10]
    blob = data.tobytes()
    dest = HOME / "src" / (SCENES[w.k][0] + ".edges")
    dest.write_bytes(blob)
    print(
        dest.name,
        len(data),
        "edges",
        len(blob),
        "bytes",
        hashlib.sha256(blob).hexdigest()[:16],
        flush=True,
    )


if __name__ == "__main__":
    for w in WAYS[:3]:
        if len(sys.argv) == 1 or SCENES[w.k][0] in sys.argv:
            make(w)
