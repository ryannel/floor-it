"""Light in the upstairs room.

The sashes are real openings in the shell. The view from the car, the
light on the car and the illuminated dust see the same rails and drapes.
"""

import numpy as np
from random import Random
from math import pi
from play import (
    line,
    band,
    sw,
    rounded,
    textile,
    part,
    rot_y,
    X,
    Y,
    Z,
    timber,
    unit,
)
from garden import border
from sleepover import BRASS, CHALK
from dataclasses import replace
from atelier import stock

EGGSHELL = sw("Warm frame shadow", 0xD6C6A7, 0.38)
CURTAIN = replace(
    stock(
        "Cotton twill", "canvas", 0, 0.867, 0.0, gain=(0.617, 0.762, 0.869), bump=0.239
    ),
    two_sided=True,
)
TRIM = textile("Curtain braid", 0xD58E31)
LACING = sw("Twine", 0xD9C499, 0.868)
BLIND = textile("Linen shade", 0xE2B968)


def tie_back(a, p, sign):
    """Gather the pleats into one loop. A satin rope sags on the room side
    of the folds. Its shape follows the outside of the actual fabric."""
    from scipy.spatial import ConvexHull
    from scipy.ndimage import gaussian_filter1d

    y0 = p[round(0.305 * (len(p) - 1)), :, 1].mean()
    fabric = p[(p[..., 1] > y0 - 1.6) & (p[..., 1] < y0 + 1.6)]
    flat = fabric[:, ::2]
    contour = flat[ConvexHull(flat).vertices]
    # The rope has a round section. Wrap a larger circle around each
    # convex corner, then ease the junctions with the straighter stretches.
    t = np.linspace(0, 2 * np.pi, 73)[:-1, None]
    offsets = np.hstack((np.cos(t), np.sin(t))) * 0.745
    guide = (contour[:, None] + offsets).reshape(-1, 2)
    guide = guide[ConvexHull(guide).vertices]
    guide = np.vstack([guide, guide[0]])
    station = np.r_[0, np.cumsum(np.linalg.norm(np.diff(guide, axis=0), axis=-1))]
    cuts = np.linspace(0, station[-1], 106)[:-1]
    x, z = gaussian_filter1d(
        np.stack([np.interp(cuts, station, f) for f in guide.T]),
        1.25,
        axis=1,
        mode="wrap",
    )
    y = y0 - 0.194 * (z - z.mean()) + 0.091 * sign * (x - x.mean())
    rope = np.stack((x, y, z), -1)
    slip = np.roll(rope, -1, axis=0) - np.roll(rope, 1, axis=0)
    front = unit(np.cross(slip, Y))
    down = unit(np.cross(slip, front))
    phase = np.linspace(0, np.pi * 34, len(rope), endpoint=False)[:, None]
    for j in range(3):
        turn = phase + j * np.pi * 2 / 3
        strand = rope + 0.224 * (np.cos(turn) * front + np.sin(turn) * down)
        line(a, LACING if j == 2 else TRIM, np.vstack([strand, strand[:1]]), 0.212, 6)
    # The knotted ends dangle at different lengths.
    knot = rope[np.argmax(z + 0.38 * sign * (x - x.mean()))]
    a.ball(TRIM, knot, (0.771, 0.732, 0.708), 17, 10)
    for i in [1, -1]:
        t = np.linspace(0, 1, 32)[:, None]
        path = (
            knot
            + 0.43 * Z
            + (0.679 + 0.633 * i) * Z * t
            + 1.184 * i * X * (2 * t - t * t)
            - Y * t * (4.88 + i * 1.24)
        )
        line(a, TRIM, path, 0.254, 6)
        k = path[-1]
        a.revolve(
            BRASS,
            k,
            [(-0.39, 0.328), (-0.32, 0.407), (0.32, 0.435), (0.43, 0.354)],
            Y,
            20,
        )
        a.ball(LACING, k - Y * 0.691, (0.727, 0.654, 0.727), 18, 10)
        a.revolve(
            TRIM,
            k,
            [(1.097, 0.443), (1.54, 0.486), (3.09, 0.919), (3.91, 0.956)],
            -Y,
            17,
        )
        for t in np.linspace(0, np.pi * 2, 18, endpoint=False):
            tail = np.cos(t) * X + np.sin(t) * Z
            line(
                a,
                TRIM if abs(np.cos(t * 2)) > 0.24 else LACING,
                [
                    k - Y * 1.293 + tail * 0.421,
                    k - Y * 2.85 + tail * 0.884,
                    k - Y * (4.167 + 0.17 * np.sin(5 * t)) + tail * 1.036,
                ],
                0.139,
                5,
            )


def drape(a, inner, span, bottom, h, sign, seed):
    # A rod through the top seam and a tie-back, with the longer loose hem
    # buckling on the floor. Keep the two sides slightly different.
    rng = Random(seed)
    q = rng.uniform(0.0, 2.0)
    n = rng.choice([6, 7, 8])
    u, v = np.meshgrid(
        np.linspace(0.0, 1.0, n * 12 + 1),
        np.r_[0.0, np.linspace(0.005, 0.995, 40), 1.0],
    )
    gathering = np.exp(-(((v - 0.305) / 0.105) ** 2))
    belly = 0.95 + np.sin(pi * v * 1.14) * 0.143 + 0.423 * (1.0 - v) ** 4
    pleat = np.sin(
        (u * n + 0.1 * np.sin(u * 2 * pi + q)) * 2 * pi
        + 0.58 * np.sin(7.0 * v + 7 * u + q)
    )
    drop = bottom + h + 5.33
    x = sign * (
        inner
        + span
        * (
            (u - 0.36) * belly * (1.0 - 0.53 * gathering)
            - 0.36 * np.sin(pi * v)
            + 0.14 * gathering
        )
    )
    y = (
        0.67
        + v * (drop - 0.92)
        + 0.786 * pleat * (1.0 - v) ** 6
        - 0.26 * np.cos(2.0 * pi * u * n) * v**5
    )
    z = (
        10.61
        + (1.97 - 0.862 * gathering) * pleat
        + 1.482 * np.cos(v * 5.87 + q)
        + (1.0 - v) ** 13 * 3.47
    )
    z += 1.53 * np.sin(u * 9.52 + v * 3.7)
    # Sweep forward over the ledge. Bring the heading up to its brass
    # rings while the long loose pleats keep their silhouette.
    approach = np.exp(-np.square((y - bottom + 1.31) / 12.6))
    z += 5.84 * approach
    z += 0.438 * np.sin(3.42 * v + u * 5.829) * np.sin(pi * v)
    z = 10.87 + (z - 10.87) * np.minimum(1.0, 12.21 * (1.0 - v)) ** 0.578
    y += 0.418 * (1.0 - v) ** 6 - 0.31 * v**8
    # On the two low windows the reading cabinet and clock stand
    # immediately in front of the sill. Gather the folds in the gap.
    if bottom <= 21.0:
        tuck = np.clip((50.0 - y) / 18.0, 0.0, 1.0)
        folded = 11.84 + 1.72 * np.tanh((z - 13.0) / 5.24)
        z += tuck * tuck * (3.0 - 2.0 * tuck) * (folded - z)
    p = np.stack([x, y, z], -1)
    uv = np.stack([u * 2.174, v * 9.472], axis=-1)
    # Binding replaces the cotton at the two cut edges. A fat cylinder
    # following every corner of the pleat would turn through itself.
    hem = np.zeros((len(p) - 1, len(p[0]) - 1), bool)
    hem[[0, -1]] = True
    a.grid(CURTAIN, p, uv, flip=sign < 0, cells=~hem)
    a.grid(TRIM, p, uv, flip=sign < 0, cells=hem)
    for k in (0, -1):
        line(a, CURTAIN, p[:, k], 0.138, 5)
    tie_back(a, p, sign)
    for r in p[-1, ::12]:
        ring = np.array([r[0] - 0.182, bottom + h + 5.9, 10.87])
        band(a, BRASS, ring, X, 1.252, 0.364, 0.241, 18)
        a.bar(BRASS, ring + 0.182 * X - Y * 1.086, r - Y * 0.246, 0.146, 8)


def below_window(a, width, n, seed):
    """Two staggered crowns outside a first-floor window.

    Leave a clear path for the low sun to reach the toys. Much lower,
    overlapping boughs take the place of the bare sky under the alders.
    At one end of the sill a higher branch grows up against the window.
    """
    from garden import nursery

    rng = Random(4918 + seed)

    def tree(species, i, at, h, spread, lit, level=2):
        sapling, height, radius = nursery(species, (i % 2) + 1, level)
        basis = np.diag([spread / radius, h / height, spread / radius]) @ rot_y(
            rng.uniform(-pi, pi)
        )
        # Late summer foliage is lighter at the glass. We see the sun
        # through a near leaf and cool gaps beneath the distant crowns.
        for mat, (pos, normals, tex, faces) in sapling.batches():
            if mat.mask is not None:
                mat = replace(
                    mat,
                    rgb=(255, 241 + 3 * (i % 4), 156 + 12 * (i % 5)),
                    glow=(0.276 * lit, 0.228 * lit, 0.047 * lit),
                    emission=mat.diffuse,
                )
            p = pos @ basis + at
            normal = unit(normals @ np.linalg.inv(basis).T)
            a.mesh(mat, p, normal, tex, faces)

    # The bark stays well outside the playspace.
    for i, x in enumerate(
        np.linspace(-width * 0.934 - 43.0, width * 0.934 + 43.0, n + 6)
    ):
        tree(
            "dogwood",
            i,
            (x, -64.0, -rng.uniform(135.0, 181.0)),
            rng.uniform(94.0, 133.0),
            rng.uniform(46.0, 69.0),
            rng.uniform(0.83, 1.14),
        )
    for i, x in enumerate(
        np.linspace(-width * 0.72 - 23.0, width * 0.72 + 23.0, n + 3)
    ):
        tree(
            "huckleberry",
            i + 3,
            (x, -41.0, -rng.uniform(71.0, 102.0)),
            rng.uniform(56.0, 84.0),
            rng.uniform(23.0, 44.0),
            rng.uniform(0.71, 1.47),
        )
    if seed == 81:
        tree("dogwood", 1, (46.0, -30.0, -49.0), 94.0, 39.0, 2.43, 1)
        tree("dogwood", 0, (-54.0, -34.0, -64.0), 114.0, 41.0, 2.06, 1)


def sash(a, width, bottom, top, n, seed):
    h = top - bottom

    # The outer moulding rolls back toward a shadow line around the reveal.
    def moulding(x, y, z, w, v, d, mat=CHALK, r=0.267):
        rounded(a, mat, (x, y, z), (w, v, d), r, q=2, rep=0.064)

    for sign in (-1, 1):
        x = sign * width * 0.5
        moulding(x, (bottom + top) * 0.5, 0.0, 3.047, h, 3.8)
        moulding(x + sign * 2.731, (bottom + top) * 0.5, 1.321, 3.336, h + 4.663, 2.184)
        moulding(
            x + sign * 3.921,
            (bottom + top) * 0.5,
            2.371,
            0.971,
            h + 5.833,
            1.736,
            EGGSHELL,
        )
        moulding(x + sign * 4.371, (bottom + top) * 0.5, 2.793, 1.04, h + 5.214, 1.431)
        moulding(
            0.0, (bottom + top) * 0.5 + sign * h * 0.5, 0.34, width + 6.648, 3.73, 3.653
        )
    moulding(0.0, bottom + 0.09, 4.569, width + 13.0, 1.618, 12.967)
    moulding(0.0, bottom - 1.02, 6.29, width + 10.0, 1.023, 8.48, EGGSHELL)
    moulding(0.0, bottom - 2.95, 2.57, width + 6.0, 3.03, 2.672)
    for y in (0.31, 0.655):
        moulding(0.0, bottom + h * y, 0.45, width + 0.16, 1.371, 2.176)
        moulding(
            0.0,
            bottom + h * y - 0.32,
            1.209,
            width + 0.15,
            0.68,
            1.391,
            EGGSHELL,
            0.088,
        )
    for j in range(1, n):
        x = width * (j / n - 0.5)
        thick = 2.481 if j % 2 == 0 else 1.305
        moulding(x, (bottom + top) * 0.5, 0.214, thick, h + 1.61, 2.62)
        moulding(
            x, (bottom + top) * 0.5, 1.726, thick * 0.662, h - 0.942, 1.327, EGGSHELL
        )
        if j % 2 == 0:
            moulding(x, (bottom + top) * 0.5, 2.267, 1.782, h - 0.17, 1.514)
            moulding(x + 2.0, bottom + h * 0.31, 2.996, 4.919, 1.352, 1.328, BRASS)
    # A wooden curtain pole with turned ends.
    length = width * 0.5 + 16.0
    a.bar(timber, (-length, top + 5.9, 10.87), (length, top + 5.9, 10.87), 0.731, 14)
    for side in (-1, 1):
        p = np.array([length * side, top + 5.9, 10.87])
        a.ball(timber, p, (2.671, 1.518, 1.518), 16, 9)
        a.bar(BRASS, p - X * side * 6.834 - Z * 10.0, p - X * side * 6.834, 0.556, 12)
        drape(
            a,
            width * 0.5 + 1.5,
            min(19.2, width * 0.186),
            bottom,
            h,
            side,
            seed * 7 + side,
        )
    # One wonky roller blind leaves a lively shadow, without casting
    # extra directional lights in the opposite direction.
    a.bar(
        BLIND,
        (-width * 0.482, top - 1.468, 1.71),
        (width * 0.482, top - 1.468, 1.71),
        1.586,
        16,
    )
    moulding(-0.031, top - 4.095, 2.96, width * 0.958, 6.68, 0.321, BLIND, 0.114)
    line(
        a,
        LACING,
        [
            (width * 0.415, top - 1.67, 4.1),
            (width * 0.417, top - 42.37, 5.08),
            (width * 0.422, top - 43.98, 5.2),
            (width * 0.435, top - 43.93, 5.18),
            (width * 0.438, top - 42.0, 5.11),
            (width * 0.441, top - 1.67, 4.1),
        ],
        0.057,
        5,
    )
    below_window(a, width, n, seed)
    # Keep nearby leaves large enough to catch glints through the panes.
    rng = Random(seed)
    for j in range(n + 1):
        height = rng.uniform(71.0, 149.0)
        border(
            a,
            (
                -width * 0.81 + j * width * 1.64 / n,
                -24.0,
                -76.0 - rng.uniform(0.0, 73.0),
            ),
            "alder",
            height,
            rng.uniform(25.0, 57.0),
            rng.uniform(0.0, 2.0 * pi),
            j,
        )


def wall(a, width, h, paint, windows, seed, doorway=None):
    last = -0.5 * width

    def panel(x0, x1, y0, y1):
        if x1 <= x0:
            return
        a.box(
            paint,
            ((x0 + x1) * 0.5, (y0 + y1) * 0.5, 0.0),
            (x1 - x0, y1 - y0, 3.0),
            scale=43.0,
        )

    for j, (center, w, bottom, top, n) in enumerate(windows):
        first = center - 0.5 * w
        end = center + 0.5 * w
        panel(last, first, 0.0, h)
        panel(first, end, 0.0, bottom)
        panel(first, end, top, h)
        part(a, sash, (center, 0.0, 0.0), np.eye(3), w, bottom, top, n, seed + j)
        last = end
    panel(last, width * 0.5, 0.0, h)
    # Continuous skirting with an ogee and a quarter round at the floor.
    edges = [(-width * 0.5, width * 0.5)]
    if doorway is not None:
        edges = [(-width * 0.5, doorway - 25.9), (doorway + 25.9, width * 0.5)]
    for y, dh, p in [
        (3.257, 6.51, 2.91),
        (6.725, 0.77, 2.68),
        (0.44, 0.8, 3.31),
        (h - 3.0, 5.0, 4.0),
    ]:
        for lo, hi in (edges if y < 10.0 else [(-width * 0.5, width * 0.5)]):
            rounded(a, CHALK, ((lo + hi) / 2, y, p * 0.781), (hi - lo, dh, p), 0.287, q=2, rep=0.047)
    for lo, hi in edges:
        a.bar(EGGSHELL, (lo, 6.22, 3.68), (hi, 6.22, 3.68), 0.419, 9)


def enclose(a, paint):
    # Local +Z points into the room. Keep depth over the two corners by
    # the desk. A single square of light marks the bed end of the room.
    part(
        a,
        wall,
        (-79.0, 0.0, -19.5),
        rot_y(pi * 0.5),
        263.0,
        143.0,
        paint,
        [(31.0, 153.0, 13.7, 117.0, 6)],
        81,
    )
    part(
        a,
        wall,
        (92.5, 0.0, -151.0),
        np.eye(3),
        343.0,
        143.0,
        paint,
        [(-128.5, 61.0, 21.0, 110.0, 3), (-16.5, 98.0, 41.0, 114.0, 4)],
        231,
    )
    part(a, wall, (264.0, 0.0, -19.5), rot_y(-pi * 0.5), 263.0, 143.0, paint, [], 61, -33.36)
    part(
        a,
        wall,
        (92.5, 0.0, 112.0),
        rot_y(pi),
        343.0,
        143.0,
        paint,
        [(3.0, 114.0, 24.0, 109.0, 5)],
        178,
    )
    a.plate(
        CHALK,
        (-79.0, 143.0, -151.0),
        (264.0, 143.0, -151.0),
        (264.0, 143.0, 112.0),
        (-79.0, 143.0, 112.0),
        (8.0, 6.0),
    )
