"""A small ginger cat who thinks the cars are for her.

Sculpt the cranium, nose bridge, cheeks and chin as one surface. Pose the
sleeping cheek against the floor paw. Only the near arm moves at race time.
"""

from dataclasses import replace
from functools import lru_cache

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from thrum_pipeline.asset.fabrication.nap import grid_roots, nap

import tabby
from shop import Assembly, X, Y, Z, line, part, rot_x, rot_y, rot_z, sw, unit

PEACH = sw("Paw pads", 0xD78674, 0.531)
NOSE = sw("Rose leather", 0xDE7663, 0.488)
NOSTRIL = sw("Rose shadow", 0x6B3426, 0.724)
LIDS = sw("Sleep", 0x3B2119, 0.83)
LIP = sw("Mouth", 0x814537, 0.91)
WHISKER = sw("Guard hair", 0xFFEACD, 0.61, light=0.132)
CRIMSON = sw("Poppy collar", 0xB42116, 0.63)
CLOVER = sw("Bell slit", 0x482519, 0.48)
BRASS = sw("Cat bell", 0xE2A34A, 0.237, 0.816)


def front(x, y, back=False):
    """Local anchor for the lids, nose leather, lip and individual follicles."""
    lat = np.clip(y / 5.31, -1.0, 1.0)
    width = 6.73 * (1 - 0.071 * lat + 0.047 * tabby.bell((y + 1.72) / 1.74))
    z = 5.72 * np.sqrt(np.maximum(0, 1 - lat**2 - (x / width) ** 2))
    chin = 1.821 * tabby.fade((-y - 1.66) / 3.65)
    a = np.abs(x)
    bridge = 0.933 * tabby.bell(x / 0.932) * tabby.bell((y + 1.324) / 1.636)
    muzzle = tabby.bell((a - 1.073) / 1.847) * tabby.bell((y + 2.63) / 1.229)
    brow = tabby.bell((a - 2.68) / 1.78) * tabby.bell((y - 1.19) / 0.706)
    lid = tabby.bell((a - 2.61) / 1.821) * tabby.bell((y - tabby.eyes(x)) / 0.596)
    socket = tabby.bell((a - 2.49) / 1.57) * tabby.bell((y - 0.06) / 1.29)
    crease = tabby.bell(x / 0.135) * tabby.bell((y + 2.71) / 0.66)
    zygoma = tabby.bell((a - 3.83) / 1.88) * tabby.bell((y + 1.97) / 1.71)
    sculpt = (
        bridge
        + 1.343 * muzzle
        + 0.315 * brow
        - 0.132 * lid
        - 0.447 * socket
        - 0.146 * crease
        + 0.378 * zygoma
    )
    return chin + np.where(back, -z, z + sculpt * tabby.fade(z / 3.16))


@lru_cache(maxsize=None)
def tips(mat):
    return replace(mat, name="Fibres / " + mat.name, normal=None)


def fringe(a, material, points, uv, count, length, seed, *, face=False):
    p, normal, at = grid_roots(points, uv, count, seed=seed)
    rng = np.random.default_rng(seed)
    x, y, z = p.T
    if face:
        # Keep the features clean. The longer hairs begin under the cheekbones
        # and catch the side light on the outline of the face.
        length = length * (
            0.43
            + 0.84 * tabby.fade((np.abs(x) - 2.37) / 2.62)
            + 0.19 * tabby.fade((-y - 1.87) / 2.89)
        )
        comb = np.c_[x, 0.817 * y - 0.71, -3.27 + 0.17 * y]
    else:
        comb = np.tile(-Y * 0.56 - Z * 0.81, (len(p), 1))
    comb += 0.267 * rng.normal(size=p.shape)
    length = length * rng.uniform(0.61, 1.38, len(p))
    nap(
        a,
        tips(material),
        p - normal * (length[:, None] * 0.153),
        normal,
        comb,
        length,
        rng.uniform(0.018, 0.037, len(p)),
        lift=0.73,
        curl=0.074,
        uv=at,
        swatch=(0.0016, 0.0044),
        seed=seed,
        steps=2,
    )


def closed(a, mat, p, uv, normal=None):
    """Connect consecutive rings without degenerates at either pole."""
    rows, cols = p.shape[:2]
    base = np.arange(rows * cols, dtype=np.uint32).reshape(rows, cols)[:-1, :-1, None]
    left = base[1:] + np.array([0, 1, cols + 1], np.uint32)
    right = base[:-1] + np.array([0, cols + 1, cols], np.uint32)
    if normal is None:
        normal = unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)))
        normal[0] = unit(normal[1].mean(axis=0))
        normal[-1] = unit(normal[-2].mean(axis=0))
        normal[:, 0] = normal[:, -1] = unit(normal[:, 0] + normal[:, -1])
    a.mesh(mat, p, normal, uv, np.vstack((left, right)))


def whisker(a, points, radius, mat=WHISKER):
    # Fine roots turn smoothly to a point. Every hair has a round cross-section.
    t = np.linspace(0, 1, 13)
    spine = CubicSpline(np.linspace(0, 1, len(points)), points, axis=0)(t)
    axis = unit(np.gradient(spine, axis=0))
    u = unit(np.cross(axis, Z))
    v = np.cross(u, axis)
    theta = np.linspace(0, 2 * np.pi, 6)[None, :, None]
    normals = u[:, None] * np.cos(theta) + v[:, None] * np.sin(theta)
    p = spine[:, None] + normals * (radius * (1 - 0.923 * t[:, None, None]))
    a.grid(mat, p, normal=normals)


def expression(a):
    # A single deep seam, the outer corners higher than the inner tear ducts.
    for sign in (-1, 1):
        t = np.linspace(0.0, 1.0, 47)
        x = sign * (1.164 + 2.98 * t)
        y = tabby.eyes(x) - 0.251 * np.exp(-t * 11)
        pts = np.stack((x, y, front(x, y) + 0.015), -1)
        for k, colour in [(1.0, LIP), (0.53, LIDS)]:
            v = np.linspace(-1.0, 1.0, 6)[:, None]
            width = k * (0.111 - 0.037 * t) * (0.14 + np.sin(t * np.pi) ** 0.49)
            he = y + v * width
            relief = 0.046 * (1 - v**2) + 0.013 * (1.0 - k)
            strip = np.stack(
                (np.broadcast_to(x, he.shape), he, front(x, he) + relief), -1
            )
            a.grid(colour, strip, flip=sign < 0)
        a.ball(LIDS, pts[1], (0.071, 0.098, 0.056), 11, 7)
        # Muzzle curls up just at the far end of each jowl.
        s = 1.39 * sign * t
        h = -3.01 - 0.178 * np.sin(t * np.pi) - 0.09 * t
        line(a, LIP, np.stack((s, h, front(s, h) + 0.013), -1), 0.033, 5)
        for i in range(7):
            x0 = sign * (1.22 + 0.347 * (i % 3))
            y0 = -2.91 + 0.141 * i
            root = np.array([x0, y0, front(x0, y0) - 0.024])
            a.ball(LIP, root, (0.036, 0.036, 0.047), 8, 5)
            direction = sign * X * (4.72 + 0.681 * (i % 4)) + Y * (i - 3.14) * 0.64
            whisker(
                a,
                [
                    root,
                    root + 0.247 * direction + Z * 0.537 + Y * 0.144,
                    root + 0.61 * direction + Z * 0.424 + Y * 0.218,
                    root + direction - Z * (0.731 + i * 0.156) - Y * 0.562,
                ],
                0.031,
            )
        for i in range(3):
            x0 = sign * (1.74 + i * 0.296)
            root = np.array([x0, 1.86, front(x0, 1.86) - 0.06])
            whisker(
                a,
                [
                    root,
                    root + Y * 1.19 + Z * 0.17 + sign * X * 0.632,
                    root
                    + Y * (2.32 + 0.339 * i)
                    - Z * 0.369
                    + sign * X * (1.58 + 0.41 * i),
                ],
                0.022,
            )
    y = np.linspace(-3.075, -2.19, 17)
    x = np.zeros_like(y)
    line(a, LIP, np.stack((x, y, front(x, y) + 0.027), -1), 0.046, 6)
    # Pinch the bottom of the nose to form the central cleft.
    s, t = np.meshgrid(
        np.linspace(-np.pi, np.pi, 43), np.linspace(-np.pi / 2, np.pi / 2, 22)
    )
    x = np.sin(s) * np.cos(t) * (0.732 + 0.413 * np.sin(t))
    y = -1.881 + 0.515 * np.sin(t) + 0.092 * np.cos(t) * np.cos(2.42 * x)
    z = 6.589 + 0.458 * np.cos(s) * np.cos(t) - 0.177 * x**2
    z += 0.134 * np.exp(-((x / 0.23) ** 2)) * (0.35 - np.sin(t))
    closed(a, NOSE, np.stack((x, y, z), -1), np.stack((s, t), -1))
    for sign in (-1, 1):
        a.ball(NOSTRIL, (sign * 0.487, -1.949, 6.914), (0.118, 0.081, 0.088), 15, 8)


def ears(a, sign):
    # A folded, tapered pinna. Roll the peach velvet out from the bowl and
    # continue the gold rim behind the ear, giving it a warm, thin silhouette.
    s, t = np.meshgrid(np.linspace(-1, 1, 35), np.linspace(0, 1, 36))
    width = 2.73 * (1.0 - t**1.47) ** 0.618 + 0.023
    x = 3.217 + 2.439 * t + width * s + 0.229 * np.sin(t * np.pi)
    y = 1.721 + 6.06 * t - s * (1 - t) * 0.76 - 0.136 * s**2
    depth = np.cos(t * np.pi / 2)
    z = 0.715 + (2.107 * s**2 - 0.387 * s) * depth - 0.936 * t
    z += 0.561 * np.exp(-(((np.abs(s) - 0.877) / 0.171) ** 2)) * depth
    p = np.stack((x * sign, y, z), -1)
    uv = np.stack((0.002 + 0.996 * (s + 1) * 0.5, 0.998 - t * 0.996), -1)
    a.grid(tabby.ear(), p, uv, flip=sign < 0)
    behind = p - (0.06 + (2.307 - s**2) * depth)[..., None] * Z
    back_uv = np.stack((0.273 + 0.053 * s, 0.431 - 0.244 * t), -1)
    a.grid(tabby.mask(), behind, back_uv, flip=sign > 0)
    for i, flip in [(0, sign < 0), (-1, sign > 0)]:
        a.grid(
            tabby.ear(),
            [p[:, i], behind[:, i]],
            [uv[:, i], uv[:, i] + (0.018 if not i else -0.018) * X[:2]],
            flip=flip,
        )
    a.grid(
        tabby.ear(), [p[-1], behind[-1]], [uv[-1], uv[-1] + [0, 0.061]], flip=sign < 0
    )
    rng = np.random.default_rng(99)
    for i in range(34):
        right = i % 3 == 2
        k = rng.integers(10, 31)
        root = p[k, -4 if right else 3]
        reach = sign * (1 - 2 * int(right)) * rng.uniform(0.29, 1.02) * width[k, 0]
        whisker(
            a,
            [
                root - Z * 0.067,
                root + X * reach * 0.478 + Z * 0.034 + Y * 0.052,
                root + X * reach + Y * rng.uniform(-0.49, 0.71) - Z * 0.29,
            ],
            0.023,
        )


def head(a):
    s, t = np.meshgrid(
        np.linspace(-np.pi, np.pi, 177), np.linspace(-np.pi / 2, np.pi / 2, 96)
    )
    x, y = tabby.cheeks(s, t)
    z = front(x, y, np.cos(s) < 0)
    p = np.stack((x, y, z), -1)
    uv = np.stack((0.5 + s / (2 * np.pi), 0.5 - t / np.pi), -1)
    closed(a, tabby.mask(), p, uv)
    fringe(a, tabby.mask(), p, uv, 6718, 0.184, 11, face=True)
    for sign in (-1, 1):
        ears(a, sign)
    expression(a)


def limb(a, path, kind, fibres, seed, *, floor=0.005, rows=61, sides=42):
    """Sweep sections from shoulder towards toes with the seam underneath."""
    knots = np.array(path)
    distance = np.r_[
        0, np.cumsum(np.linalg.norm(np.diff(knots[:, :3], axis=0), axis=-1))
    ]
    distance /= distance[-1]
    t = np.linspace(0, 1, rows)
    # Closely spaced end sections give the toes and haunch a rounded cap.
    t = 0.5 - 0.5 * np.cos(t * np.pi)
    curve = CubicSpline(distance, knots[:, :3])
    root = curve(t)
    span = PchipInterpolator(distance, knots[:, 3:])(t)
    axis = unit(curve(t, 1))
    across = unit(np.cross(Y, axis))
    up = unit(np.cross(axis, across))
    s = np.linspace(-np.pi, np.pi, sides + 1)[None, :, None]
    horizontal = np.sin(s) * span[:, None, :1]
    vertical = np.cos(s) * span[:, None, 1:]
    p = root[:, None] - horizontal * across[:, None] + vertical * up[:, None]
    if floor is not None:
        p[..., 1] = floor + np.logaddexp(0.0, (p[..., 1] - floor) * 4.3) / 4.3
    uv = np.stack(np.meshgrid(np.linspace(0, 1, sides + 1), t), -1)
    mat = tabby.tiger(kind)
    closed(a, mat, p, uv)
    fringe(a, mat, p, uv, fibres, 0.188, seed)


def toes(a, centre, scale, roll, seed, pads=False):
    """Separate toes nestled in the white mitten, thumb-side first."""
    axes = rot_x(roll)
    for i, z in enumerate((-1.43, -0.51, 0.474, 1.37)):
        r = (0.89, 1.0, 1.02, 0.877)[i] * scale
        pos = np.array([0.284 * z * z, 0.03 * z, z]) * scale @ axes + centre
        s, t = np.meshgrid(
            np.linspace(-np.pi, np.pi, 23), np.linspace(-np.pi / 2, np.pi / 2, 16)
        )
        v = np.stack((np.sin(s) * np.cos(t), np.sin(t), np.cos(s) * np.cos(t)), -1)
        p = pos + v * [r * 1.22, r * 1.11, r * 0.736] @ axes
        low = -1.768 if pads else 0.008
        p[..., 1] = low + np.logaddexp(0.0, (p[..., 1] - low) * 5.2) / 5.2
        uv = np.stack((s / (2 * np.pi) + 0.5, 0.5 - t / np.pi), -1)
        mat = tabby.tiger("toes")
        closed(a, mat, p, uv)
        fringe(a, mat, p, uv, 164, 0.127, seed + i)
        if pads:
            # Just a glimpse as the paw unrolls. The pads belong on
            # the underside and stop short of the contact plane.
            tip = pos + np.array([-0.718, -0.752, 0.02]) * r @ axes
            a.ball(PEACH, tip, (0.418 * r, 0.287 * r, 0.428 * r), 16, 9)


def paw():
    a = Assembly("Pounce")
    limb(
        a,
        [
            (3.925, 3.431, -5.313, 0.0, 0.0),
            (3.568, 2.891, -4.717, 1.732, 1.719),
            (2.501, 1.636, -2.141, 2.232, 2.245),
            (0.2, 0.791, -0.946, 2.021, 2.124),
            (-3.743, 0.366, -0.278, 1.736, 1.964),
            (-6.22, 0.241, 0.009, 1.628, 1.84),
            (-8.839, -0.047, 0.384, 2.283, 1.893),
            (-10.397, -0.161, 0.679, 2.048, 1.62),
            (-11.484, -0.293, 0.754, 0.0, 0.0),
        ],
        "socks",
        5324,
        321,
        floor=-1.771,
    )
    toes(a, np.array([-11.046, -0.451, 0.984]), 1.04, -0.253, 73, True)
    a.ball(PEACH, (-9.617, -1.367, 1.347), (0.969, 0.29, 0.937), 21, 12)
    return a


def collar(a):
    # The dark edge recedes beneath the ruff. The two halves of the jingle
    # bell touch at a bright rolled lip and hang from the small wire eye.
    c = np.array([14.92, 6.169, -6.822])
    a.revolve(
        CRIMSON,
        c,
        [(-0.74, 5.238), (-0.637, 5.93), (0.635, 5.98), (0.741, 5.304)],
        unit(Z - X * 0.53 - Y * 0.13),
        54,
    )
    bell = np.array([8.338, 0.958, -3.259])
    ring = np.linspace(0, 2 * np.pi, 22)
    line(
        a,
        BRASS,
        bell
        + Y * 0.894
        + 0.312 * (np.outer(np.cos(ring), X) + np.outer(np.sin(ring), Y)),
        0.078,
        6,
    )
    # The short link lets the bell lie on the boards under her chin.
    d = bell + 0.74 * Y
    line(
        a,
        CRIMSON,
        [
            c + [-5.24, -2.08, -1.26],
            d + [-0.917, 1.24, -1.354],
            d,
            d + [1.71, 0.204, -1.427],
        ],
        0.411,
        10,
    )
    a.ball(BRASS, bell, (0.879, 0.88, 0.881), 28, 17)
    a.revolve(
        BRASS,
        bell,
        [(-0.083, 0.846), (-0.048, 0.941), (0.046, 0.941), (0.087, 0.846)],
        Y,
        36,
    )
    face = unit(-X * 0.841 + Z * 0.73)
    a.ball(CLOVER, bell + face * 0.835 - Y * 0.255, (0.145, 0.119, 0.138), 14, 8)
    angle = np.linspace(0.3, 1.7, 11)
    line(
        a,
        CLOVER,
        bell + 0.883 * (np.cos(angle[:, None]) * face - np.sin(angle[:, None]) * Y),
        0.051,
        5,
    )


def kitten(a):
    limb(
        a,
        [
            (19.57, 6.54, -38.19, 0.0, 0.0),
            (19.76, 6.79, -37.46, 3.299, 3.474),
            (19.11, 6.926, -33.29, 7.262, 7.074),
            (17.31, 7.191, -26.32, 8.106, 8.195),
            (16.71, 6.906, -17.11, 7.83, 7.422),
            (16.99, 6.362, -10.52, 7.829, 7.018),
            (15.82, 5.862, -6.931, 6.831, 6.109),
            (13.51, 5.851, -3.483, 0.0, 0.0),
        ],
        "haunch",
        7429,
        127,
        rows=82,
        sides=64,
    )
    limb(
        a,
        [
            (19.667, 5.214, -11.508, 0.0, 0.0),
            (21.16, 4.48, -7.517, 3.436, 3.683),
            (22.81, 3.252, -3.68, 3.321, 3.212),
            (22.61, 2.43, 2.01, 2.538, 2.735),
            (19.73, 1.87, 3.69, 2.581, 2.146),
            (15.11, 1.383, 1.826, 2.46, 1.602),
            (12.74, 1.227, 0.612, 2.36, 1.493),
            (11.324, 1.115, -0.092, 1.879, 1.146),
            (10.741, 1.093, -0.331, 1.268, 0.915),
            (10.368, 1.112, -0.501, 0.0, 0.0),
        ],
        "socks",
        2856,
        331,
    )
    toes(a, np.array([10.781, 0.938, 0.37]), 1.063, -0.147, 171)
    collar(a)
    part(a, head, (12.397, 7.342, -4.069), rot_z(-0.143) @ rot_x(0.132) @ rot_y(-0.516))
