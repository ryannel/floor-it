"""Check the closed bands on Special Delivery and the luggage rack on Sunset."""

from collections import Counter

import numpy as np
import trimesh

from glazing import split
from castings import EXHAUST, base, butter, elastic, parcel, rouge
from inspect_toys import Clearance, geom
from rival_garage import MODELS
from rival_press import iron, valise
from rival_sunset import claret, strap


def check_roof(van):
    # The barrel sits against the crown between the two loops. Check its
    # lower face against the actual roof triangles, including the fins.
    v, f, finish = geom(van)
    body = f[np.array(finish) == butter.name]
    red = f[np.array(finish) == rouge.name]
    roof = Clearance(v, body).tree
    rocket = Clearance(v, red).tree
    assert not roof.overlap(rocket), "rocket cuts through roof"
    gap = min(rocket.find_nearest(p)[3] for p in v[np.unique(body)])
    assert gap < 0.001, ("rocket floats over roof", gap)


def check_wrap(band, tree, load):
    # A closed belt can touch both objects on the outside and still leave one
    # loose. Sight out from the load and from the chassis or both rack members.
    if load == rouge.name:
        points = [(0, EXHAUST[1][1][1], 0.238), (0, 0.5, 0.238)]
    elif load == valise.name:
        points = [(0, 1.45, 0.319), (-0.139, 1.293, 0.319), (0.139, 1.293, 0.319)]
    else:
        assert load == claret.name
        points = [(0, 1.493, 0.949), (0, 1.271, 0.801), (0, 1.271, 1.04)]

    # The short principal axis runs across the width of the strap. Project
    # each point into its mid-plane, including for the slightly skew bands.
    centre = band.vertices.mean(axis=0)
    _, _, (u, v, normal) = np.linalg.svd(band.vertices - centre, full_matrices=False)
    for p in points:
        start = p - normal * np.dot(p - centre, normal)
        for t in np.arange(32) * np.pi / 16:
            ray = u * np.cos(t) + v * np.sin(t)
            assert tree.ray_cast(start, ray, 3.0)[2] is not None, (load, "unbound", p)


def check(body, material, supports, loads):
    # Test the actual latched casting, including trim, rather than the smaller
    # subset of surfaces used to form a strap. Never repair gaps in the test.
    verts, faces, _ = geom(split(body, material, "Bands"))
    bands = trimesh.Trimesh(verts, faces).split(only_watertight=False, repair=False)
    assert len(bands) == len(loads), (material.name, len(bands))
    v, f, finish = geom(body)
    shell = Clearance(v, f).tree
    others = []
    observed = Counter()
    for band in bands:
        name = material.name, band.centroid.round(3)
        assert band.is_volume and band.euler_number == 0, (name, "open or broken loop")
        tree = Clearance(band.vertices, band.faces).tree
        hits = tree.overlap(shell)
        assert not hits, (name, Counter(finish[j] for _, j in hits))
        assert not any(tree.overlap(other) for other in others), (name, "crossed straps")
        others.append(tree)

        # The strip sits 0.0003 above the hull at a contact point. Allow for
        # edge rounding and splitting a face across two mesh triangles.
        touching = set()
        for p in band.vertices:
            _, _, index, distance = shell.find_nearest(p)
            if distance < 0.001:
                touching.add(finish[index])
        assert all(m.name in touching for m in supports), (name, "missed support", touching)
        held = {m.name for m in loads if m.name in touching}
        assert len(held) == 1, (name, "missed load", touching)
        check_wrap(band, tree, next(iter(held)))
        observed.update(held)
    assert observed == Counter(m.name for m in loads), (material.name, observed)
    print(material.name, len(bands), "closed loops", dict(observed))


if __name__ == "__main__":
    van = parcel()
    check_roof(van)
    check(van, elastic, [butter, base], [rouge, rouge])
    wagon = next(m for m in MODELS if m.key == "sunset")
    check(wagon.casting().sample(details=False), strap, [iron], [valise, valise, claret, claret])
