"""The old cardboard insert, rippled blue tape and the corner of the rug."""

from atelier import *
from house import star
from needlework import CUT, star_mask, indigo as star_pile
from random import Random
from math import ceil
from thrum_pipeline.asset.fabrication.loops import loops
from thrum_pipeline.asset.fabrication.nap import nap

BOX = 6.131
DEPTH = 4.704
HEIGHT = 0.856
WALL = 0.104
lip = sw("Kraft torn edge", 0xD3A064, 0.91)
inner = sw("Flutes", 0xB58556, 0.95)
deep = sw("Kraft shadow", 0x6D4023, 0.98)
wax = stock("Wax crayon", "shop", 3, 0.414, 0.087, colour=0xF5A719)
gold = sw("Exposed wax", 0xCC7D0F, 0.453)
charcoal = sw("Graphite", 0x3C2320, 0.83)
cream = sw("Paper scrap", 0xF4DEBB, 0.79)
spot = sw("Rubbed paint", 0x995931, 0.921)


def folded(a, at, width, high, angle, seed, thick=WALL, decor=False, *, fine=True):
    # Two distinct sheets around a wavy core. Long paper edges cockle a little.
    rng = np.random.default_rng(seed)
    X, Y, Z = rot_y(angle)
    c = np.asarray(at)
    flutes = int(ceil(width / (thick * 1.95)))
    points = flutes * (8 if fine else 3) + 1
    s = np.linspace(-width * 0.5, width * 0.5, points)
    fold = (
        0.016 * np.sin(s * 3.0 + seed)
        + 0.012 * np.sin(s * 5.31 + seed * 3.0)
        + 0.012 * np.sin(s * 1.66)
    )
    end = np.clip((np.abs(s) - width * 0.5 + 0.296) / 0.283, 0.0, 1.0)
    crush = (0.47 + 0.26 * np.sin(s * 5.0 + seed)) * end**2
    heights = high + fold * 0.61 + rng.normal(0, 0.0062, points) - 0.109 * crush
    shape = (
        0.36 * np.sin(s * 2.7 + seed)
        + 0.26 * np.sin(s * 5.7 + seed)
        + 0.41 * np.sin(s * 0.76 + seed)
    ) * thick
    shape = shape * 0.604 - 0.052 * end**2

    def pos(t, h, side=0):
        v = np.interp(t, s, heights)
        x = np.interp(t, s, shape)
        return (
            c
            + t[..., None] * X
            + h[..., None] * Y
            + ((h + 0.115) / (v + 0.12) * x + thick * side)[..., None] * Z
        )

    for side in (-1, 1):
        dv = rng.normal(0, 0.0057, len(s))
        y = np.stack(
            [
                np.full_like(s, -0.127),
                heights * 0.25,
                heights * 0.72,
                heights - 0.065,
                heights - 0.022,
                heights + dv,
            ],
            axis=0,
        )
        if not fine:
            y = y[[0, 3, -1]]
        x = np.broadcast_to(s, y.shape)
        v = np.interp(x, s, shape)
        body = pos(x, y, 0.435 * side)
        a.grid(box_paper, body, np.stack([x, y], -1) / 2.69, flip=side < 0)
        edge = body[-1]
        lower = edge - Z * side * thick * 0.157 - Y * 0.0067
        a.grid(lip, np.stack([edge, lower]), flip=side < 0)
        a.grid(inner, np.stack([lower, lower - Y * 0.172]), flip=side < 0)
        if fine:
            a.hose(lip, edge, 0.008, 4)
        picks = rng.integers(0, len(s), int(width * (32 if fine else 7)))
        hairs = rng.normal(size=(len(picks), 3)) * 0.014
        hairs[:, 1] = rng.uniform(0.009, 0.029, len(picks))
        nap(
            a,
            lip,
            edge[picks] - Y * 0.002,
            Y,
            hairs,
            np.linalg.norm(hairs, axis=1),
            0.0069,
            lift=0.83,
            curl=0.081,
            steps=2,
            seed=seed,
        )
    # Micro-flutes are visible through the top. The cavity underneath is dark.
    wav = 0.387 * np.cos(
        np.linspace(0, tau * flutes, points) + rng.normal(0, 0.104, points)
    )
    waves = pos(s, heights - 0.012 + rng.normal(0.0, 0.004, len(s)), wav)
    a.grid(inner, np.stack([waves - Y * 0.177, waves]))
    if fine:
        a.hose(lip, waves, 0.0084, 4)
    a.grid(
        deep,
        np.stack([pos(s, heights - 0.108, 0.441), pos(s, heights - 0.108, -0.441)]),
    )
    if decor:
        # Each square was drawn in marker. Let Kraft show through the thin hatches.
        for j in range(16):
            mid = (j - 7.5) * 0.331
            y = 0.3515 + 0.159 * (j % 2 * 2 - 1)
            t = np.linspace(mid - 0.164, mid + 0.165, 9)
            x, l = np.meshgrid(t, y + np.array([-0.159, 0.159]))
            l += rng.normal(0, 0.007, l.shape)
            a.grid(spot, pos(x, l, 0.458), np.stack([x, l], -1) * 3.0)
            for p in np.linspace(-0.157, 0.159, 21 if fine else 9):
                low = max(-0.151, -0.15 - p)
                top = min(0.151, 0.15 - p)
                x0 = (
                    np.array(
                        [p + mid - 0.049 + low * 0.319, p + mid - 0.049 + top * 0.319]
                    )
                    + rng.uniform(-0.005, 0.005, 2)
                    + 0.052
                )
                x0 = np.clip(x0, mid - 0.158, mid + 0.158)
                h = np.array(
                    [y - 0.145 + rng.random() * 0.018, y + 0.141 + rng.random() * 0.018]
                )
                a.bar(charcoal, *pos(x0, h, 0.469), rng.uniform(0.0051, 0.0093), 4)
    if decor or seed == 11:
        s0 = 4.449 if decor else 1.821
        # Wrap around the lip. Individual little teeth across the tape edge.
        t = np.linspace(-0.35, 0.35, 53)
        q = (
            np.array([s0 + 0.137, 0.117 + s0, s0, s0, s0, s0 - 0.019, s0 - 0.151])[
                :, None
            ]
            + t
        )
        h = (
            np.array(
                [
                    -0.107,
                    0.0,
                    high - 0.036,
                    high + 0.022,
                    high + 0.025,
                    high - 0.033,
                    high - 0.561,
                ]
            )[:, None]
            + t[None] * -0.003
        )
        h[0] += rng.uniform(0.0, 0.037, len(t))
        h[-1] += rng.uniform(0.0, 0.051, len(t))
        h[2:6] += np.interp(q[2:6], s, heights) - high
        wrap = pos(
            q, h, np.array([0.493, 0.49, 0.539, 0.429, -0.416, -0.512, -0.508])[:, None]
        )
        v = np.linalg.norm(np.diff(wrap, axis=0), axis=-1).cumsum(axis=0)
        a.grid(
            indigo,
            wrap,
            np.stack(
                [np.tile(t, (len(h), 1)), np.vstack([np.zeros_like(t), v])], axis=-1
            )
            / 1.53,
        )
        a.grid(
            indigo,
            wrap - Z * 0.003,
            np.stack(
                [np.tile(t, (len(h), 1)), np.vstack([np.zeros_like(t), v])], axis=-1
            )
            / 1.53,
            flip=True,
        )


def corner(a, x, z, r):
    # Loose glued tabs at the corners.
    q = rot_y(r)
    p = np.asarray([x, 0.0, z])
    stripe = np.array(
        [
            [-0.467, 0.061],
            [-0.256, 0.076],
            [-0.101, 0.065],
            [-0.031, 0.076],
            [0.061, 0.026],
            [0.093, -0.059],
            [0.083, -0.207],
            [0.073, -0.358],
        ]
    )
    h = HEIGHT + np.array(
        [-0.442, -0.244, -0.137, -0.094, -0.077, -0.127, -0.265, -0.368]
    )
    uv = np.c_[np.linspace(0.0, 1.0, len(h)), np.ones_like(h)]
    top = np.c_[stripe[:, 0], h, stripe[:, 1]] @ q + p
    root = np.c_[stripe[:, 0], h * 0.0 - 0.117, stripe[:, 1]] @ q + p
    a.grid(box_paper, np.stack([root, top]), np.stack([uv * [1, 0], uv]))
    a.hose(lip, top, 0.019, 5)
    a.hose(lip, root, 0.013, 5)


def box(a, fine=True):
    from functools import partial

    edge = partial(folded, fine=fine)
    rounded(
        a,
        box_paper,
        (0.0, -0.068, 0.0),
        (BOX * 2 + 0.055, 0.136, DEPTH * 2 + 0.071),
        0.054,
        rep=0.389,
    )
    edge(a, (0.0, 0.0, DEPTH), BOX * 2 + 0.024, HEIGHT, 0.0, 9, decor=True)
    edge(a, (0.0, 0.0, -DEPTH), BOX * 2 + 0.024, HEIGHT, pi, 11)
    for t in (1, -1):
        edge(a, (t * BOX, 0.0, 0.0), DEPTH * 2, HEIGHT, pi * 0.5 * t, 14 + t)
        edge(
            a,
            (t * BOX / 3 + 0.094, 0.0, 0.0),
            DEPTH * 2 - 0.08,
            0.446,
            pi * 0.5,
            43 + t,
            0.081,
        )
    for j in range(3):
        edge(
            a,
            ((j - 1) * BOX * 2 / 3 + 0.072 * (1 if j != 1 else 1.3), 0.0, -0.084),
            2 * BOX / 3 - 0.06,
            0.477,
            0.0,
            21 + j,
            0.081,
        )
    for x, z, d in [
        (BOX, DEPTH, 0.0),
        (BOX, -DEPTH, pi * 0.5),
        (-BOX, -DEPTH, pi),
        (-BOX, DEPTH, -pi * 0.5),
    ]:
        corner(a, x, z, d)


def crayon(a):
    a.revolve(
        wax,
        (0.0, 0.0, 0.0),
        [
            (-0.367, 0.001),
            (-0.346, 0.081),
            (-0.282, 0.116),
            (-0.03, 0.185),
            (0.0, 0.176),
            (0.48, 0.183),
            (1.541, 0.186),
            (1.607, 0.168),
            (1.623, 0.001),
        ],
        Z,
        24,
    )
    band(a, gold, Z * 0.03, Z, 0.189, 1.411, 0.026, 24)
    for t in (1.131, 1.257):
        band(a, charcoal, Z * t, Z, 0.193, 0.059, 0.014, 24)
    for t in (0.111, 1.422):
        band(a, wax, Z * t, Z, 0.192, 0.019, 0.012, 24)

    # Chips in the paper wrap expose pale wax along the shoulder.
    fleck = sw("Exposed cream", 0xFFD17E, 0.535)
    rng = Random(76)
    for i in range(133):
        t = rng.random() * tau
        at = 0.056 + rng.random() * 1.335
        pt = Z * at + (Y * cos(t) + X * sin(t)) * 0.19
        axis = X * cos(t) - Y * sin(t)
        width = rng.uniform(0.003, 0.019)
        length = rng.uniform(0.005, 0.04)
        a.plate(
            fleck,
            pt - axis * width,
            pt + axis * width,
            pt + length * Z + axis * width * 0.3,
            pt + Z * length - axis * width * 0.59,
        )


def dressing(a, *, props=True, bedroom=False):
    if bedroom:
        from prizes import scrap

        part(a, crayon, (4.442, 0.057, 5.506), rot_y(1.919) * 1.087)
        scrap(a, 0, np.array([2.928, -0.134, 5.612]), 1.393, 0.051)
        scrap(a, 1, np.array([1.711, -0.134, 5.461]), 0.855, -0.295)
        return

    # Dark, elongated wood grain and a few thin wear grooves between boards.
    b = rot_y(-0.899)
    for i in range(-4, 5):
        a.box(
            walnut,
            np.array([i * 3.61, -0.278, 0.0]) @ b,
            (3.601, 0.284, 46.0),
            b,
            scale=5.8,
        )
    if not props:
        return
    part(a, crayon, (4.244, 0.063, 5.394), rot_y(1.919))
    for j, (xx, zz, r, col) in enumerate(
        [(2.828, 5.584, 0.712, 0x1E4581), (1.799, 5.459, 0.433, 0xF3A716)]
    ):
        star(a, (xx, -0.109, zz), r, 1.03 + j * 0.53, cream)
        star(a, (xx, -0.102, zz), r * 0.718, 1.03 + j * 0.53, sw("Crayon", col, 0.738))


def plush(a, dense=True, *, bedroom=False):
    # A corner of the star rug, just touching the back-left edge.
    center = np.array([-11.061, -0.103, -14.777])
    radius = 10.996
    k = (2867 if bedroom else 5998) if dense else 2856
    rng = np.random.default_rng(66)
    runs = rng.uniform(0.028, 1.16, k) if bedroom else rng.uniform(-0.128, 1.633, k)
    v = radius - np.abs(rng.normal(0, 2.393 if bedroom else 1.936, k))
    if bedroom:
        v -= 0.081
    pos = center + X * (v * np.sin(runs))[:, None] + Z * (v * np.cos(runs))[:, None]
    pos = pos[(pos[:, 0] > (-10.72 if bedroom else -9.57)) & (pos[:, 2] > -9.71)]
    # Backing with a real rolled overlock stitch and uneven cut loops.
    cyl(a, indigo_wool, center + Y * 0.172, radius, 0.41 if bedroom else 0.366, Y, 148)
    # The curled ends stand proud of a densely knitted backing. Map a
    # quarter circle over the visible corner. The same cut locates the
    # ivory tips and their dyed roots even at the edge of the star.
    star = np.array([-5.944, -6.287] if bedroom else [-5.448, -6.126])
    at = star - center[::2]
    v = np.linspace(0, pi / 2, 97)
    ran = np.linspace(0.001, radius, 31)[:, None]
    local = np.stack([ran * np.sin(v), ran * np.cos(v)], -1)
    top = 0.411 if bedroom else 0.367
    cap = np.empty((*local.shape[:2], 3))
    cap[..., ::2] = local
    cap[..., 1] = top + 0.018 * np.sin(local[..., 0] * 4.1 + local[..., 1] * 3.9)
    a.grid(star_pile(*at), cap + center, local / CUT, flip=True)
    edge = [
        center + X * radius * sin(t) + Z * radius * cos(t) + Y * 0.111
        for t in np.linspace(0.035, 1.583, 142)
    ]
    line(a, indigo_wool, edge, 0.123, 7)
    if bedroom:
        # The overcast edge bends continuously over the binding. Enclose
        # the two strands at the bottom and below the crown of the pile.
        turn = np.linspace(0.029, 1.18, 321)
        normal = np.outer(np.sin(turn), X) + np.outer(np.cos(turn), Z)
        along = np.cross(Y, normal)
        roots = center + (radius - 0.034) * normal + Y * 0.193
        ink = sw("Overcast thread", 0x193B67, 0.94)
        loops(
            a,
            ink,
            roots,
            0.203 * normal + Y * 0.021,
            Y * 0.184 + 0.016 * along,
            0.023,
            steps=6,
            sides=4,
        )
        nap(
            a,
            ink,
            roots + 0.138 * normal,
            normal,
            -Y + 0.127 * along,
            0.157,
            0.049,
            lift=0.58,
            curl=0.23,
            steps=2,
            seed=3157,
        )

    cream_star = star_mask(*(pos[:, ::2] - star).T) > 0
    for light in [True, False]:
        roots = pos[cream_star == light]
        if len(roots) == 0:
            continue
        for color in range(3):
            p = roots[color::3]
            m = sw(
                "Felt pile",
                (
                    [0xF3C878, 0xFFE6BE, 0xFCEBD4]
                    if light
                    else [0x114880, 0x2A6798, 0x154E7F]
                )[color],
                0.925,
            )
            if bedroom:
                # Clusters have rubbed over in the same direction. Short
                # fuzzy ends lie over the tops of the rounded yarn.
                n = len(p)
                flow = 0.81 * np.sin(1.43 * p[:, 0] + p[:, 2] * 1.78) + 0.48 * np.cos(
                    2.4 * p[:, 2] - 1.74 * p[:, 0]
                )
                heading = flow + rng.uniform(-1.17, 1.17, n)
                across = np.outer(np.cos(heading), X) + np.outer(np.sin(heading), Z)
                inward = unit(np.cross(across, Y))
                lay = (0.17 + 0.091 * np.sin(heading))[:, None] * inward
                tall = 0.187 + 0.019 * flow + rng.uniform(-0.037, 0.049, n)
                loops(
                    a,
                    m,
                    p + Y * 0.321,
                    (Y + lay) * tall[:, None],
                    across * np.sqrt(tall * rng.uniform(0.041, 0.055, n))[:, None],
                    rng.uniform(0.018, 0.029, n),
                    steps=6,
                    sides=3,
                )
                for side in (-1, 1):
                    nap(
                        a,
                        m,
                        p + Y * 0.35 + side * 0.044 * across,
                        Y,
                        inward * (1 + 0.3 * side)
                        + rng.uniform(-1.1, 1.1, n)[:, None] * across,
                        tall * 1.449,
                        rng.uniform(0.024, 0.057, n),
                        lift=rng.uniform(0.67, 1.12, n),
                        curl=0.21,
                        steps=2,
                        seed=757 + color + side * 9,
                    )
                continue
            heights = 0.396 + rng.uniform(-0.071, 0.143, (len(p), 1))
            # Match the rolled loops next to the first turn. Orient the
            # shorter cut threads to the same direction of brushing.
            turn = rng.uniform(0.0, tau, (len(p), 1))
            span = (np.cos(turn) * X + np.sin(turn) * Z) * rng.uniform(
                0.127, 0.157, (len(p), 1)
            )
            loops(
                a,
                m,
                p + Y * 0.158,
                (heights - 0.112) * Y + span * 0.15,
                span,
                0.032 if dense else 0.036,
                steps=4,
                sides=3,
            )
            nap(
                a,
                m,
                p + Y * 0.262,
                Y,
                Z * (-0.41) + rng.normal(size=p.shape) * 0.63,
                heights.ravel() * 0.904,
                0.028 if dense else 0.036,
                lift=0.821,
                curl=0.19,
                steps=2,
                seed=156 + color,
            )


def tray(dense=False, *, bedroom=False):
    a = Assembly("Hand folded tray")
    box(a, dense or bedroom)
    dressing(a, bedroom=bedroom)
    plush(a, dense or bedroom, bedroom=bedroom)
    return a
