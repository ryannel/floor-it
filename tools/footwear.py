"""Two scuffed canvas plimsolls with punched facings and tied cotton laces."""

from functools import lru_cache

import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline

from atelier import stock
from shop import X, Y, Z, sw, pi, part, rot_y, unit, cyl
from thrum_pipeline.asset.fabrication.bends import bent_section


@lru_cache(None)
def cut(i):
    name = (
        "Padded / Vermilion canvas",
        "Padded / Chalk rubber",
        "Padded / Gum sole",
        "Basket weave",
    )[i]
    return stock(
        name,
        "../bedroom/playground",
        i,
        (0.872, 0.584, 0.77, 0.914)[i],
        0.0,
        gain=(0.892, 0.947, 0.938, 0.964)[i],
        bump=(0.314, 0.161, 0.27, 0.39)[i],
    )


black = sw("Padded / Rubber pinstripe", 0x293547, 0.615)
scarlet = sw("Canvas binding", 0x9E2824, 0.791)
cream = sw("Thread", 0xFDF1CD, 0.84)
inside = sw("Deep insole", 0x51362D, 0.889)
ring = sw("Eyelet", 0xC6C4B8, 0.281, 0.761)
grommet = sw("Lacing holes", 0x46342D, 0.933)

# The last widens at the ball of the foot and turns in towards the toes.
# Z, width from the centre, centre offset for one foot, toe spring,
# height over the arch, opening of collar and facing as a share of the arc.
SHAPE = np.array(
    [
        (-10.236, 0.051, -0.16, 0.114, 0.151, 0.0),
        (-10.12, 0.889, -0.162, 0.097, 1.63, 0.0),
        (-9.69, 1.891, -0.176, 0.062, 4.339, 0.0),
        (-9.125, 2.528, -0.211, 0.035, 5.377, 0.234),
        (-8.487, 2.979, -0.221, 0.011, 5.686, 0.402),
        (-6.22, 3.368, -0.279, 0, 5.971, 0.533),
        (-4.59, 3.199, -0.292, 0.017, 5.46, 0.532),
        (-3.287, 3.124, -0.183, 0.062, 5.062, 0.474),
        (-1.357, 3.289, 0.063, 0.133, 4.525, 0.339),
        (0.095, 3.476, 0.311, 0.097, 3.955, 0.268),
        (2.31, 3.89, 0.565, 0.016, 3.264, 0.181),
        (4.39, 4.007, 0.621, 0, 2.828, 0.133),
        (5.412, 3.968, 0.632, 0.02, 2.608, 0.08),
        (5.815, 3.917, 0.602, 0.054, 2.542, 0),
        (7.587, 3.439, 0.466, 0.192, 2.08, 0),
        (8.765, 2.749, 0.341, 0.281, 1.834, 0),
        (9.777, 1.653, 0.225, 0.407, 1.076, 0),
        (10.13, 0.913, 0.167, 0.519, 0.553, 0),
        (10.289, 0.036, 0.166, 0.568, 0.068, 0),
    ]
)
LAST = PchipInterpolator(SHAPE[:, 0], SHAPE[:, 1:])
N = 145
t = np.linspace(0, 1, N)
stations = SHAPE[0, 0] + (SHAPE[-1, 0] - SHAPE[0, 0]) * (0.5 - 0.5 * np.cos(pi * t))
upper = 1.697


def roof(z, s, side, foot, extra=0.0):
    # A measured transverse section. A second, smaller section sits
    # inside the opening so the fabric is never infinitely thin.
    w, mid, spring, h, _ = np.moveaxis(LAST(z), -1, 0)
    a = pi * 0.5 * s
    x = mid * foot + (w - 0.195 * w / 4.0) * side * np.sin(a)
    y = upper + spring + h * np.clip(np.cos(a), 0, 1) ** 0.851
    y += 0.041 * np.sin(3.21 * z + 0.368 * a) * np.sin(pi * s) ** 2
    p = np.stack([x, y, z], axis=-1)
    if np.any(extra):
        p = (
            p
            + (side * np.sin(a)[..., None] * X + np.cos(a)[..., None] * Y)
            * np.asarray(extra)[..., None]
        )
    return p


def normal(z, s, side, foot):
    dx = roof(z, s + 0.002, side, foot) - roof(z, s - 0.002, side, foot)
    dz = roof(z + 0.017, s, side, foot) - roof(z - 0.017, s, side, foot)
    return unit(side * np.cross(dz, dx))


def sole(a, foot):
    # The gum outsole is flat at the heel and under the ball. A slight
    # toe spring curls the front lip, so the sole has weight on the floor.
    w, mid, h, *_ = LAST(stations).T
    p = np.vstack(
        [
            np.column_stack([w + foot * mid, h, stations]),
            np.column_stack([-w + foot * mid, h, stations])[::-1],
        ]
    )
    p = np.vstack([p, p[:1]])
    # Smooth front and back corners independently of the seam.
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=-1))]
    unit_d = np.linspace(0, d[-1], 173)
    q = np.stack([np.interp(unit_d, d, c) for c in p.T], axis=-1)
    tan = np.roll(q[:-1], -1, axis=0) - np.roll(q[:-1], 1, axis=0)
    out = unit(np.cross(Y, tan))
    out = np.vstack([out, out[:1]])

    def welt(m, *shape):
        y, r = np.array(shape).T
        grid = q[None] + out[None] * r[:, None, None] + Y * y[:, None, None]
        uv = np.stack(np.meshgrid(unit_d / 7.71, 1.0 - y * 0.235), axis=-1)
        a.grid(m, grid, uv, flip=True, crease=1.314)

    welt(cut(2), (0.013, -0.162), (0.054, -0.074), (0.15, 0.024), (0.311, 0.054))
    welt(
        cut(1),
        (0.311, 0.054),
        (0.378, 0.122),
        (0.444, 0.138),
        (0.694, 0.138),
        (0.754, 0.146),
    )
    welt(black, (0.754, 0.146), (0.858, 0.153), (0.888, 0.136))
    welt(cut(1), (0.888, 0.136), (1.484, 0.117), (1.522, 0.13))
    welt(black, (1.522, 0.13), (1.551, 0.145), (1.663, 0.147), (1.689, 0.128))
    welt(
        cut(1),
        (1.689, 0.128),
        (1.836, 0.094),
        (1.881, 0.021),
        (1.876, -0.202),
        (1.723, -0.291),
    )
    for height, r, m, face in ((0.013, -0.162, cut(2), 1), (1.818, -0.179, inside, -1)):
        edge = q[:-1] + out[:-1] * r + Y * height
        f = np.arange(1, len(q))
        p = np.vstack([Y * height, edge])
        tri = np.stack([f * 0, f, np.roll(f, -1)], axis=-1)
        a.mesh(m, p, np.tile(-Y * face, (len(p), 1)), p[:, ::2] * 0.147, tri[:, ::face])
    # Foxing tape, wrapped round the toe and separately through the heel.
    for sign, limit in ((1, 6.51), (-1, 8.48)):
        # Only the back patch crosses the UV seam.
        ids = np.where(sign * q[:-1, 2] > limit)[0]
        if sign == -1:
            ids = np.r_[ids[ids > len(q) // 2], ids[ids < len(q) // 2]]
        pts = q[ids]
        v = out[ids]
        y = np.array([0.461, 0.519, 1.403, 1.475, 1.524])
        r = np.array([0.137, 0.179, 0.172, 0.158, 0.121])
        rows = pts[None] + r[:, None, None] * v + Y * y[:, None, None]
        a.grid(cut(1), rows, flip=True)
        for k in range(1, len(pts) - 1):
            p = pts[k] + v[k] * 0.168
            a.bar(cut(1), p + 0.628 * Y, p + Y * 1.277, 0.037, 5)


def thread(a, p, r, m=cream, sides=7):
    section, normals = bent_section(p, r, sides)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=-1))]
    uv = np.stack(np.meshgrid(np.linspace(0, 0.334, sides + 1), s * 0.232), axis=-1)
    a.grid(m, section, uv, normal=normals)


def stitch(a, p):
    for i in range(len(p) - 1):
        a.bar(cream, p[i], p[i] * 0.371 + p[i + 1] * 0.629, 0.032, 5)


def uppers(a, foot):
    # Sidewall, padded topline and inside facing, stitched at the binding.
    zs = np.unique(np.r_[stations, -9.69, 5.815])
    for side in (-1, 1):
        for toe in (False, True):
            zz = zs[zs >= 5.815] if toe else zs[zs <= 5.815]
            z, v = np.meshgrid(zz, np.linspace(0, 1, 16), indexing="ij")
            s0 = LAST(z)[..., 4]
            s = s0 + (1 - s0) * v
            p = roof(z, s, side, foot)
            uv = np.stack([z / 6.615, 0.841 * s], axis=-1)
            a.grid(cut(1 if toe else 0), p, uv, flip=side > 0)
        # Double welt around the off-white toe cap.
        t = np.linspace(0, 1, 32)
        seam = roof(np.full_like(t, 5.815), t, side, foot, 0.031)
        thread(a, seam, 0.074, cut(1))
        z = zs[(zs >= -9.69) & (zs <= 5.815)]
        u = LAST(z)[:, 4]
        p = roof(z, u, side, foot)
        inside_p = p - 0.128 * Y - 0.273 * side * X * np.clip(u[:, None] * 3, 0, 1)
        low = inside_p.copy()
        low[:, 1] = 1.803
        # The flare at the back is soft, the inside edge with a line of piping.
        a.grid(cut(3), np.stack([inside_p, low], axis=1), flip=side < 0)
        a.grid(cut(1), np.stack([p, inside_p], axis=1), flip=side < 0)
        thread(a, p, 0.114, scarlet)
        patch = np.linspace(-4.456, 5.417, 57)
        z, t = np.meshgrid(patch, np.linspace(0, 1, 7), indexing="ij")
        start = LAST(z)[..., 4] + 0.017
        end = start + 0.242 + 0.031 * np.cos(0.621 * z)
        tab = roof(z, start + (end - start) * t, side, foot, 0.075)
        a.grid(cut(0), tab, np.stack([z * 0.18, t * 0.333], axis=-1), flip=side > 0)
        for j in (0, -1):
            stitch(a, tab[:, j] + 0.039 * Y)
        # Canvas from the apron overlaps the rear quarter, with short
        # double seams running from the last eyelet to the foxing.
        t = np.linspace(0, 1, 27)
        for k in (0.0, 0.15):
            split = roof(
                4.761 - t * 3.869 + k + 0.31 * np.sin(3 * t),
                0.478 + t * 0.51,
                side,
                foot,
                0.087,
            )
            stitch(a, split)
        for z in (-5.146, -4.071):
            p = roof(np.array(z), 0.888, side, foot)
            q = normal(np.array(z), 0.888, side, foot)
            cyl(a, ring, p, 0.221, 0.112, q, 15)
            cyl(a, grommet, p + 0.063 * q, 0.153, 0.025, q, 15)

    # A bent tongue laps under the two eyelet tabs. This avoids seeing
    # daylight between the strips at the front of the opening.
    z, s = np.meshgrid(
        np.linspace(-4.692, 5.844, 42), np.linspace(-1, 1, 17), indexing="ij"
    )
    u = s * (LAST(z)[..., 4] + 0.076)
    bulge = 0.386 * np.maximum((-z - 3.114) * 0.626, 0) ** 2
    p = roof(z, u, 1.0, foot, -0.086) + bulge[..., None] * Y
    uv = np.stack([u, z / 7.566], axis=-1)
    a.grid(cut(0), p, uv, flip=True)
    a.grid(cut(3), p - 0.14 * Y, uv)
    thread(a, p[0], 0.109, cut(1))
    # A woven name tab is caught in the top seam.
    a.grid(cut(1), p[:5, 6:11] + Y * 0.054, flip=True)


def lace(a, points, r=0.125):
    p = np.asarray(points)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=-1))]
    res = CubicSpline(d, p, bc_type="natural")(np.linspace(0, d[-1], 31))
    thread(a, res, r, cut(3), 9)


def lacing(a, foot):
    # Each eyelet is a rolled ring let into the fabric. The laces
    # actually cross over and under, then tie into a pair of floppy bows.
    holes = np.zeros((6, 2, 3))
    for j, z in enumerate(np.linspace(-3.011, 4.717, 6)):
        v = LAST(z)[4] + 0.135
        for k, side in enumerate((-1, 1)):
            p = roof(np.array(z), v, side, foot, 0.091)
            q = normal(np.array(z), v, side, foot)
            a.revolve(
                ring,
                p,
                [
                    (0.0, 0.144),
                    (0.0, 0.299),
                    (0.034, 0.338),
                    (0.086, 0.311),
                    (0.123, 0.243),
                    (0.091, 0.141),
                ],
                q,
                18,
            )
            cyl(a, grommet, p + q * 0.067, 0.162, 0.024, q, 14)
            holes[j, k] = p + q * 0.104
    for j in range(5):
        for k in (0, 1):
            p = holes[j, k]
            q = holes[j + 1, 1 - k]
            z = 0.5 * (p[2] + q[2])
            c = roof(z, 0.0, 1.0, foot, 0.129 + 0.287 * k)
            lace(
                a,
                [
                    p,
                    p * 0.81 + c * 0.19 + Y * 0.213,
                    c,
                    q * 0.753 + c * 0.247 + Y * 0.183,
                    q,
                ],
            )
    left, right = holes[-1]
    lace(a, [left, roof(left[2], 0.0, 1, foot, 0.223), right])
    centre = roof(-3.011, 0.0, 1, foot, 0.369)
    for k, sign in enumerate((-1, 1)):
        origin = centre + X * sign * 0.18
        p = holes[0, k]
        lace(a, [p, p * 0.704 + origin * 0.296 + Y * 0.071, origin])
        lace(
            a,
            [
                origin,
                origin + sign * X * 1.251 + Z * 0.487 + Y * 0.303,
                origin + sign * X * 2.091 - Z * 0.069 + Y * 0.501,
                origin + sign * X * 1.811 - Z * 0.988 + Y * 0.396,
                origin + sign * 0.736 * X - 0.379 * Z + 0.032 * Y,
                centre - 0.056 * Z,
            ],
        )
        u = centre + sign * X * 1.72 + Z * 2.169 + Y * 0.084
        end = u + sign * X * 0.67 + Z * 0.532 - 0.59 * Y
        lace(a, [centre, centre + sign * X * 1.131 + Z * 0.829 + 0.422 * Y, u, end])
        a.bar(cut(1), end, end + unit(end - u) * 0.414, 0.12, 10)
    a.ball(cut(3), centre, (0.466, 0.214, 0.274), 19, 11)


def trainer(a, foot):
    sole(a, foot)
    uppers(a, foot)
    lacing(a, foot)


def missing(a):
    # The sock's twin is nowhere to be found. A broad seam follows
    # the toe. Compress the lower half where the folds rest on the rug.
    navy = stock(
        "Padded / Rugby stripes",
        "../bedroom/playground",
        3,
        0.927,
        0.0,
        colour=0x223C58,
        bump=0.362,
    )
    fibre = stock(
        "Padded / School sock",
        "../bedroom/playground",
        3,
        0.937,
        0.0,
        colour=0xF9E7C3,
        bump=0.235,
    )
    t = np.linspace(0, 1, 69)
    # Centreline, half width, uncompressed vertical radius.
    guide = PchipInterpolator(
        [0.0, 0.04, 0.156, 0.37, 0.548, 0.675, 0.83, 0.957, 1.0],
        [
            [31.0, -4.07, 1.13, 0.53],
            [31.0, -3.746, 2.053, 1.067],
            [30.59, -2.36, 2.73, 1.266],
            [29.21, -0.239, 2.183, 1.295],
            [29.026, 1.992, 2.72, 1.489],
            [30.4, 3.591, 2.31, 1.181],
            [32.692, 4.02, 2.291, 1.126],
            [34.821, 4.179, 2.373, 1.032],
            [35.525, 4.221, 2.361, 1.119],
        ],
    )
    x, z, w, h = guide(t).T
    c = np.stack([x - 4.86, h + 0.019, z + 2.12], axis=1)
    right = unit(np.cross(Y, np.gradient(c, axis=0)))
    s = np.linspace(0, 2 * np.pi, 34)
    u, v = np.meshgrid(t, s, indexing="ij")
    flutes = (
        0.081 * np.sin(107 * u + 2.01 * np.cos(v))
        + 0.069 * np.sin(71 * u + np.sin(2 * v))
    ) * np.sin(pi * u)
    p = (
        c[:, None]
        + (w[:, None] * (1.0 + flutes) * np.cos(v))[..., None] * right[:, None]
        + (h[:, None] * (1.0 + flutes) * np.sin(v))[..., None] * Y
    )
    p[..., 1] = np.maximum(0.011, p[..., 1] - 0.062)
    uv = np.stack([u * 1.728, v * 1.48 / (2 * pi)], axis=-1)
    for i, j, m in (
        (0, 9, navy),
        (9, 52, fibre),
        (52, 56, navy),
        (56, 59, fibre),
        (59, 62, navy),
        (62, 68, fibre),
    ):
        a.grid(m, p[i : j + 1], uv[i : j + 1], crease=1.42)
    for k in (0, -1):
        turn = c[k] + (p[k] - c[k]) * 0.81
        thread(a, p[k], 0.114, fibre)
        a.grid(fibre, np.stack([p[k], turn]), flip=k == 0)
        a.grid(inside, np.stack([turn, c[k] + 0.002 * (turn - c[k])]), flip=k == 0)


def pair(a):
    missing(a)
    part(a, trainer, (32.69, 0.0, -35.774), rot_y(pi - 0.295) * 1.046, 1)
    part(a, trainer, (37.51, 0.0, 16.843), rot_y(0.324), -1)
