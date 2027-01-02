"""What if the pencil case won the race?

Two soft half shells. The zip opens at the snout, with its tapes, teeth
and lining following the two lips. Paper and zip are detailed well below
bumper level. Only the stuffed base needs to take a glancing blow.
"""

from functools import lru_cache

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator

from atelier import stock
from footwear import thread, stitch
from shop import HOME, Finish, X, Y, Z, cyl, sw, part, unit, rot_y, pi, rounded


@lru_cache(None)
def weave(i):
    name, dye = [
        ("Padded / Sharkskin", 0x286B9F),
        ("Padded / Little blue", 0x76C5CF),
        ("Padded / Cream belly", 0xF5E9CB),
        ("Red flannel", 0xBD3C35),
        ("Dark lining", 0x512033),
    ][i]
    return stock(name, "../bedroom/playground", 0, 0.815, 0.0, colour=dye, bump=0.242)


dark = sw("Machine embroidery", 0x192138, 0.738)
white = sw("Ivory felt", 0xFDF0D1, 0.742)
black = sw("Button", 0x111823, 0.232)
mustard = sw("Satin edging", 0xE2A11D, 0.584)
metal = sw("Worn brass", 0xBB7944, 0.355, 0.65)


def interp(a, n):
    p = np.array(a)
    k = np.r_[0.0, np.linalg.norm(np.diff(p, axis=0), axis=1).cumsum()]
    return CubicSpline(k, p)(np.linspace(0.0, k[-1], n))


# Measured from the tail, front towards +X. Width, height either side of
# the zip and the lip positions in the rest pose, with a soft flat foot.
profile = PchipInterpolator(
    [
        -9.79,
        -9.6,
        -9.17,
        -8.51,
        -7.2,
        -4.8,
        -1.7,
        1.3,
        3.8,
        5.98,
        7.23,
        8.42,
        9.12,
        9.46,
        9.57,
    ],
    [
        [0.23, 0.235, 0.191, 2.64, 2.64],
        [0.94, 0.951, 0.896, 2.53, 2.53],
        [1.73, 1.67, 1.48, 2.45, 2.45],
        [2.208, 2.22, 1.94, 2.43, 2.43],
        [2.561, 2.686, 2.36, 2.24, 2.24],
        [3.15, 3.094, 2.418, 2.18, 2.18],
        [3.472, 3.394, 2.416, 2.092, 2.092],
        [3.548, 3.557, 2.327, 2.059, 2.059],
        [3.592, 3.436, 2.153, 2.229, 2.009],
        [3.471, 2.944, 1.979, 2.781, 1.91],
        [3.148, 2.387, 1.624, 3.319, 1.758],
        [2.441, 1.867, 1.343, 3.617, 1.582],
        [1.617, 1.081, 0.978, 3.754, 1.504],
        [0.906, 0.611, 0.617, 3.821, 1.492],
        [0.16, 0.168, 0.129, 3.828, 1.472],
    ],
)


def hull(x, angle, up, inset=0.0):
    """Angle runs from the visible zip across the back to the far seam."""
    x, t = np.broadcast_arrays(x, angle)
    w, a, b, u, v = np.moveaxis(profile(x), -1, 0)
    ripples = 0.04 * np.sin(x * 1.6 + t * 3.1) + 0.026 * np.cos(
        x * 3.613 - t + np.cos(t * 6.0)
    )
    ripples *= np.clip((9.4 - abs(x)) * 0.56, 0.0, 1.0)
    z = (w + 0.121 * np.sin(t) + ripples - inset) * np.cos(t) + 0.112 * np.sin(x * 0.71)
    wave = 0.135 * np.cos(x * 0.951) * np.cos(t) + 0.106 * np.sin(x * 1.243 + 0.1)
    if up:
        y = u + wave + (a + ripples - inset) * np.sin(t)
    else:
        y = v + wave - (b + ripples - inset) * np.sin(t)
        y = np.maximum(y, 0.048 + inset)
    return np.stack((x, y, z), axis=-1)


def shells(a):
    xs = np.interp(
        np.linspace(0, 1, 91),
        [0.0, 0.16, 0.71, 0.88, 1.0],
        [-9.79, -8.63, 6.795, 8.936, 9.57],
    )
    for up in (True, False):
        x, t = np.meshgrid(xs, np.linspace(0.0, pi, 31), indexing="ij")
        p = hull(x, t, up)
        uv = np.stack([x * 0.102, t * 0.329], axis=-1)
        if up:
            a.grid(weave(0), p, uv, flip=up, crease=1.09)
        else:
            for i, j in [(0, 4), (4, 26), (26, 30)]:
                a.grid(
                    weave(2 if i == 4 else 1),
                    p[:, i : j + 1],
                    uv[:, i : j + 1],
                    flip=up,
                    crease=1.31,
                )
        lip = np.concatenate((p[:, 0], p[-1, 1:], p[-2::-1, -1], p[0, -2::-1]))
        inside = lip.copy()
        inside[:, 0] *= 0.982
        inside[:, 2] *= 0.922
        inside[:, 1] += -0.041 if up else 0.038
        a.grid(weave(3), np.stack([lip, inside]), flip=up, crease=0.73)
        a.grid(
            weave(4),
            np.stack(
                [
                    inside,
                    np.repeat([[0.0, 2.15 if up else 1.49, 0.0]], len(lip), axis=0)
                    * 0.999
                    + inside * 0.001,
                ]
            ),
            flip=up,
            crease=1.25,
        )
        for k in (0, -1):
            end = p[k]
            seam = np.linspace(end[0], end[-1], len(end))
            a.grid(
                weave(0 if up else 1),
                np.stack([end[1:-1], seam[1:-1]]),
                flip=(k == -1) == up,
            )
        for t in (0.157, pi - 0.157):
            thread(a, hull(xs, t, up), 0.047, weave(1 if up else 2))
        stitch(a, hull(xs, 0.227, up))
        edge(a, lip, up)


def edge(a, lip, up):
    sense = 1 if up else -1
    thread(a, lip + Y * sense * 0.037, 0.091, weave(3))
    # Edge length, rather than a fixed count of teeth per station, keeps
    # the pitch of the two brass chains steady round the open end.
    s = np.r_[0.0, np.linalg.norm(np.diff(lip, axis=0), axis=-1).cumsum()]
    u = np.arange(0.101 if up else 0.213, s[-1], 0.227)
    p = np.stack([np.interp(u, s, column) for column in lip.T], axis=-1)
    t = unit(np.gradient(p, axis=0))
    f = unit(np.cross(t, Y))
    for pos, dx, dz in zip(p, t, f):
        a.box(
            metal,
            pos + dz * 0.089 + Y * sense * 0.035,
            (0.092, 0.157, 0.147),
            np.stack([dx, np.cross(dz, dx), dz]),
        )
    if not up:
        return
    # Light felt teeth pressed into a red ribbon on the inside. Do not
    # close the whole mouth. You can actually see the pens inside it.
    for j in np.flatnonzero((p[:, 0] > 5.601) & (np.arange(len(u)) % 4 == 0)):
        pt = p[j] - f[j] * 0.247
        along = t[j] * 0.354
        q = np.stack([pt - along + 0.046 * Y, pt + along + 0.046 * Y, pt - 0.632 * Y])
        for sign in (-1, 1):
            o = q + f[j] * 0.036 * sign
            a.mesh(
                white,
                o,
                np.tile(f[j] * sign, (3, 1)),
                [[0, 0], [1, 0], [0.5, 1]],
                [[0, 2, 1] if sign > 0 else [0, 1, 2]],
            )
        a.grid(white, np.stack([q - 0.036 * f[j], q + 0.036 * f[j]]), flip=True)
    p = hull(3.12, 0.0, True)
    rounded(a, metal, p + Z * 0.102, (0.751, 0.482, 0.321), 0.139, q=3)
    rounded(a, metal, p + Z * 0.348, (0.443, 0.247, 0.302), 0.07)
    pull = p + Z * 0.462
    along = unit(X * -0.476 - Y * 0.883 + Z * 0.081)
    across = unit(np.cross(Z, along))
    rings = []
    for d, w in [
        (0.05, 0.18),
        (0.37, 0.198),
        (0.83, 0.233),
        (1.132, 0.277),
        (1.24, 0.196),
        (1.256, -0.106),
        (1.211, -0.246),
        (0.626, -0.238),
        (0.13, -0.183),
        (-0.018, -0.13),
        (-0.05, 0.023),
        (0.05, 0.18),
    ]:
        rings.append(pull + along * d + across * w)
    thread(a, np.array(rings), 0.065, metal)
    cyl(a, mustard, pull + along * 0.877, 0.241, 0.077, Z, 14)


def pad(a, loops, thickness, facing):
    # A folded felt fin has the same outline on both faces, a thin
    # outer welt and a row of topstitching.
    p = np.array(loops)
    c = np.mean(p, axis=0)
    p = np.vstack([p, p[0]])
    t = np.linspace(0.0, 1.0, 33)
    rim = CubicSpline(np.linspace(0.0, 1.0, len(p)), p, bc_type="periodic")(t)
    thread(a, rim, 0.072, weave(1))
    for s in (-1, 1):
        steps = np.array([0.001, 0.31, 0.52, 0.79, 0.92, 1.0])[:, None, None]
        q = (
            c
            + (rim[None] - c) * steps
            + s * facing * thickness * np.sqrt(1.0 - steps**2)
        )
        n = np.cross(q[-1, 1] - q[-1, 0], q[-1, 0] - q[-2, 0])
        a.grid(
            weave(0),
            q,
            np.stack([q[:, :, 0] * 0.137, (q[:, :, 1] + q[:, :, 2]) * 0.128], axis=-1),
            flip=n.dot(facing) * s < 0,
        )
        stitch(a, q[-2])


def grin(a):
    for side in (-1, 1):
        angle = 0.613 if side > 0 else pi - 0.613
        dx = hull(5.89, angle, True) - hull(5.69, angle, True)
        dy = hull(5.79, angle + 0.1, True) - hull(5.79, angle - 0.1, True)
        outward = unit(np.cross(dx, dy))
        eye = hull(5.79, angle, True) + outward * 0.046
        cyl(a, dark, eye, 0.846, 0.143, outward, 26)
        cyl(a, white, eye + outward * 0.063, 0.748, 0.153, outward, 28)
        centre = eye + unit(dx) * 0.191 + outward * 0.156
        cyl(a, black, centre, 0.429, 0.113, outward, 24)
        cyl(
            a,
            white,
            centre + outward * 0.079 + unit(dy) * (0.11 * side) - unit(dx) * 0.101,
            0.092,
            0.032,
            outward,
            11,
        )
        for k in range(3):
            t = np.linspace(0.287, 0.757, 13)
            rip = hull(
                0.42 + 0.511 * k + 0.163 * np.sin(t * 6.14),
                t if side > 0 else pi - t,
                True,
            )
            thread(a, rip, 0.073, dark, 7)
        pad(
            a,
            [
                (-0.541, 2.616, 3.019 * side),
                (-1.6, 2.422, 4.632 * side),
                (-3.59, 1.311, 5.384 * side),
                (-4.42, 0.755, 5.42 * side),
                (-4.105, 0.98, 4.4 * side),
                (-3.55, 1.1, 2.624 * side),
                (-2.163, 1.588, 2.383 * side),
            ],
            0.349,
            unit(np.array([-0.422, 1.0, 0.092 * side])),
        )
    pad(
        a,
        [
            (-5.76, 4.71, 0.0),
            (-5.0, 6.41, 0.0),
            (-5.27, 8.39, 0.0),
            (-5.634, 9.176, 0.0),
            (-4.74, 9.01, 0.0),
            (-2.28, 7.63, 0.0),
            (-0.97, 5.959, 0.0),
            (-0.947, 5.017, 0.0),
            (-3.446, 4.72, 0.0),
        ],
        0.66,
        Z,
    )
    for sign in (-1.0, 1.0):
        x = -0.93 * sign
        pad(
            a,
            [
                (-8.957, 2.723, 0.0),
                (-10.692, 2.917 + sign * 1.384, 0.0),
                (-11.621 + x * 0.265, 2.895 + sign * 2.19, 0.0),
                (-12.358 + x * 0.215, 2.829 + sign * 2.378, 0.0),
                (-11.903, 2.724 + sign * 1.469, 0.0),
                (-11.202, 2.738, 0.0),
                (-10.39, 2.343, 0.0),
            ],
            0.378,
            Z,
        )
    for k, color in enumerate([0xEDA126, 0xC84A28, 0x257475]):
        centre = X * 8.796 + Z * (k - 1) * 0.774 + Y * (2.033 if k != 1 else 2.163)
        axis = unit(X + Y * [0.061, 0.012, -0.127][k] + Z * (k - 1) * 0.071)
        length = [1.57, 2.428, 0.878][k]
        cyl(
            a,
            sw("Crayon", color, 0.652),
            centre + axis * (length * 0.5 - 1.715),
            0.326,
            length + 3.43,
            axis,
            10,
        )
        end = centre + axis * length
        cyl(a, dark, end - axis * 0.217, 0.338, 0.043, axis, 10)
        a.revolve(
            sw("Wax", color, 0.388),
            end,
            [
                (0.0, 0.326),
                (0.171, 0.274),
                (0.582, 0.167),
                (0.666, 0.112),
                (0.694, 0.012),
            ],
            axis,
            10,
        )


def case(a):
    shells(a)
    grin(a)


def doodle(a):
    paper = Finish(
        "Jet powered",
        roughness=0.864,
        diffuse=(HOME / "art/bedroom/sharkday.png").read_bytes(),
    )
    u, v = np.meshgrid(np.linspace(0.0, 1.0, 31), np.linspace(0.0, 1.0, 24))
    # A corner left up, a rolled edge from the sketchbook, and a slight
    # crease. The bit held down by the case is flat.
    y = (
        0.033
        + (0.079 + 0.077 * np.cos(u * 11.0)) * v**15
        + 0.102 * (1.0 - u) ** 14 * v**3
        + 0.041 * (np.sin(28.0 * u) * v) ** 2
    )
    p = np.stack([(u - 0.5) * 17.976, y, (v - 0.5) * 11.984], axis=-1)
    a.grid(paper, p, np.stack([u, v], axis=-1), flip=True)
    for e in [p[:, 0], p[:, -1], p[0], p[-1]]:
        a.grid(white, np.stack([e, e - 0.019 * Y]))


def draw(a):
    part(a, doodle, (-24.765, 0.0, -15.652), rot_y(-0.491))
    part(a, case, (-21.175, 0.0, -22.961), rot_y(-0.644))
