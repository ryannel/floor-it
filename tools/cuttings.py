"""On the sill the long cutting has begun to make a run for the floor.

The kitchen crock was too nice to throw away. The children have added
thumbprint flowers. The little plant on the desk is a cutting from it.
"""

from functools import lru_cache

import numpy as np
from PIL import Image

from play import HOME, X, Y, Z, relief, sw, part
from shop import unit

SHEET = HOME / "art/bedroom/windowsill.png"
STEM = sw("Pothos stem", 0x6B8024, 0.552)
NODE = sw("Pothos joint", 0x999F40, 0.436)
CORK = sw("Spent sheath", 0x885235, 0.854)
GRIT = sw("Compost chips", 0x593828, 0.912)
PEARL = sw("Perlite", 0xE2D6AF, 0.893)
LAPIS = sw("Fingerprints", 0x31648A, 0.289)
OCHRE = sw("Daisy heart", 0xFFB338, 0.355)
DUCK = sw("Duck egg glaze", 0x497980, 0.241)
MILK = sw("White slip", 0xF9E8C0, 0.326)


@lru_cache(maxsize=1)
def samples():
    # Keep one physical impression of the leaf and the grain of the pot.
    # Only small relief survives under the smooth clear glaze.
    with Image.open(SHEET) as im:
        light = np.asarray(im.convert("RGB"), float).mean(axis=-1)
    div = light - 0.25 * sum(
        np.roll(light, k, axis) for k in (-2, 2) for axis in (0, 1)
    )
    gain = np.ones_like(div)
    h, w = np.array(div.shape) // 2
    gain[:h, :w] = 0.43
    gain[:h, w:] = 0.178
    return dict(diffuse=SHEET.read_bytes(), normal=relief(div * gain * 0.016, 0.731))


@lru_cache(None)
def glaze(p):
    name = (
        "Heartleaf",
        "Cream stoneware",
        "Flowerpot",
        "Potting soil",
        "Young leaf",
        "Deep leaves",
    )[p]
    colour = (0xCAFFAD, 0xF8F3DE, 0xF4DEC1, 0xE3C9C0, 0xFFFFC5, 0x92D38E)[p]
    rough = (0.414, 0.256, 0.736, 0.941, 0.389, 0.476)[p]
    glow = (0.031, 0.0, 0.0, 0.0, 0.068, 0.011)[p]
    return sw(name, colour, rough, light=glow, two_sided=p in (0, 4, 5), **samples())


def swatch(section, u, v):
    # Substantial gutter on every side. The crops are tight on the
    # midrib so even a turned-over leaf has the vein on its fold.
    return 0.017 + np.stack(
        np.broadcast_arrays(
            0.466 * u + 0.5 * (section % 2), 0.466 * v + 0.5 * (section // 2)
        ),
        -1,
    )


def radial(angle):
    return np.sin(angle)[..., None] * X + np.cos(angle)[..., None] * Z


def roundware(a, finish, profile, tile, *, ruled=False):
    # Rows walk up the outside and back down the inside of a thrown rim.
    # Put the join on the back of the pot and follow the tool marks.
    y, r = np.asarray(profile).T
    t = np.linspace(0.0, 1.0, 65)
    a0 = t * 2.0 * np.pi - np.pi + 0.18
    bow = 0.006 * np.sin(a0 * 3.0 - 0.43) + 0.004 * np.cos(5.0 * a0)
    ring = radial(a0) * (1.0 + bow[:, None])
    v = np.r_[0.0, np.cumsum(np.hypot(np.diff(y), np.diff(r)))]
    pos = y[:, None, None] * Y + r[:, None, None] * ring
    if ruled:
        pos += 0.004 * Y * np.sin(2 * a0[None, :, None] + y[:, None, None] * 6.72)
    a.grid(finish, pos, swatch(tile, t[None, :], 1.0 - v[:, None] / v[-1]))


def pot(a, clay):
    mat = glaze(clay)
    # Unglazed foot, saucer, rolled edge and the damp tide inside the lip.
    roundware(
        a,
        glaze(2),
        [
            (0.023, 0.008),
            (0.023, 0.488),
            (0.0, 0.54),
            (0.0, 0.694),
            (0.012, 0.735),
            (0.114, 0.871),
            (0.156, 0.868),
            (0.161, 0.826),
            (0.134, 0.798),
            (0.064, 0.738),
            (0.064, 0.004),
        ],
        2,
    )
    roundware(
        a,
        mat,
        [
            (0.066, 0.612),
            (0.075, 0.666),
            (0.124, 0.689),
            (0.203, 0.705),
            (0.581, 0.779),
            (0.932, 0.846),
            (1.157, 0.899),
            (1.172, 0.928),
            (1.188, 0.964),
            (1.225, 0.98),
            (1.419, 1.003),
            (1.465, 0.992),
            (1.479, 0.974),
            (1.479, 0.937),
            (1.448, 0.916),
            (1.24, 0.864),
            (1.207, 0.839),
        ],
        clay,
    )
    if clay == 2:
        roundware(a, MILK, [(1.266, 0.99), (1.294, 0.993)], clay, ruled=True)
        roundware(a, MILK, [(1.344, 0.999), (1.409, 1.006)], clay, ruled=True)
    else:
        roundware(a, DUCK, [(0.336, 0.736), (0.437, 0.755)], 1, ruled=True)
        roundware(a, DUCK, [(1.376, 1.003), (1.405, 1.006)], 1, ruled=True)
        # A child dipping a finger in paint. Project each impression onto
        # the curve of the crock rather than floating a flower in front.
        for i in range(7):
            base = i * 2 * np.pi / 7 + 0.13
            y0 = 0.801 + 0.036 * np.sin(i * 3.48)
            for k in range(6):
                is_dot = k == 5
                q = k * 1.257 + base * 0.471
                x, y = np.meshgrid(
                    np.linspace(0.0, np.pi * 2, 15), np.linspace(0.013, 1.0, 6)
                )
                dx = np.cos(x) * y * (0.078 if is_dot else 0.061)
                dy = np.sin(x) * y * (0.072 if is_dot else 0.113)
                if not is_dot:
                    dy += 0.139 + 0.012 * np.sin(1.58 * i + 2.7 * k)
                angle = base + (dx * np.cos(q) - dy * np.sin(q)) * 1.23
                height = y0 + dx * np.sin(q) + dy * np.cos(q)
                r = 0.669 + 0.194 * height + (0.011 if is_dot else 0.008)
                pos = (
                    radial(angle)
                    * (
                        (
                            1.0
                            + 0.006 * np.sin(angle * 3.0 - 0.43)
                            + 0.004 * np.cos(5.0 * angle)
                        )
                        * r
                    )[..., None]
                    + height[..., None] * Y
                )
                a.grid(OCHRE if is_dot else LAPIS, pos, flip=True)


def earth(a, rng):
    # A shallow heap with a few bright pieces of perlite.
    t = np.linspace(0, 2.0 * np.pi, 41)[None, :]
    radius = np.linspace(0.887, 0.006, 12)[:, None]
    x, z = radius * np.sin(t), radius * np.cos(t)
    h = (
        1.373
        - 0.075 * radius**2
        + 0.016 * np.sin(12 * x) * np.sin(15.7 * z)
        + 0.011 * np.sin(17 * x + 9 * z)
    )
    a.grid(
        glaze(3),
        x[..., None] * X + z[..., None] * Z + h[..., None] * Y,
        swatch(3, 0.5 + 0.54 * x, 0.5 + 0.54 * z),
    )
    for j in range(69):
        r = 0.842 * np.sqrt(rng.random())
        v = r * radial(rng.uniform(-3.14, 3.14))
        size = rng.uniform(0.016, 0.052) * (1.0 if j % 7 else 0.581)
        c = v + Y * (1.365 - 0.075 * r * r)
        a.ball(GRIT if j % 7 else PEARL, c, size * rng.uniform(0.71, 1.08, 3), 6, 4)


def leaf(a, rng, place, direction, span, *, drape=False, young=False, angle=0.0):
    # Growing point, petiole and lamina with a real, curled tip and a dip
    # either side of the midrib. Length and angle vary along each runner.
    high = rng.uniform(0.088, 0.411) if drape else rng.uniform(0.26, 0.712)
    d = unit(direction)
    base = place + (d * 0.245 + Y * high) * span
    arc = np.linspace(0, 1, 7)[:, None]
    stalk = place + (base - place) * arc + Y * arc * (1.0 - arc) * 0.315 * span
    a.hose(STEM, stalk, 0.016, 6)
    rise = rng.uniform(-0.305, 0.167) if drape else rng.uniform(-0.03, 0.582)
    beside = unit(np.cross(d, Y))
    advance = unit(d + rise * Y)
    beside = beside * np.cos(angle) + np.cross(beside, advance) * np.sin(angle)
    normal = unit(np.cross(beside, advance))
    u, t = np.meshgrid(
        np.linspace(-1.0, 1.0, 11),
        [
            0.0,
            0.04,
            0.119,
            0.216,
            0.32,
            0.443,
            0.565,
            0.682,
            0.791,
            0.858,
            0.931,
            0.966,
            0.998,
        ],
    )
    tip = (0.33 - 0.198 * t) * np.sin(np.pi * t) ** 0.54
    width = rng.uniform(0.94, 1.276) * (0.008 + tip)
    x = u * width
    width_left = np.clip(1.0 - t, 0.0, 1.0)
    lobes = u * u * 0.152 * np.exp(-(((t - 0.155) / 0.224) ** 2))
    s = t - lobes + 0.042 * u * np.sin(t * np.pi)
    # Downward curling blade with a convex centre and a crinkled side.
    fold = (
        0.656 * x * x
        - 0.047 * abs(x)
        + 0.013 * np.sin(29.0 * t + 0.72 * u) * u * u * width_left
    )
    curl = rng.uniform(0.357, 0.59) if drape else rng.uniform(0.137, 0.523)
    sag = 0.119 * t - curl * t * t - 0.195 * t**6
    points = base + span * (
        s[..., None] * advance
        + (x + 0.067 * t * t)[..., None] * beside
        + fold[..., None] * normal
        + sag[..., None] * Y
    )
    tile = 4 if young else (0 if rng.random() < 0.573 else 5)
    tint = rng.uniform(0.612, 0.97)
    uv = swatch(0, 0.5 + x * 1.254, 0.934 - tint * t * 0.937)
    a.grid(glaze(tile), points, uv)


def spray(a, rng, yaw, reach, rise, *, young=False):
    d = radial(yaw)
    # A bent stem growing clear of the rim, then reaching for the window.
    base = 0.38 * d + 1.289 * Y
    t = np.linspace(0, 1, 10)[:, None]
    stem = base + d * reach * t**1.58 + Y * rise * (1.283 * t - 0.283 * t * t)
    a.hose(STEM, stem, 0.024, 7)
    for k, j in enumerate([5, 9]):
        point = stem[j]
        a.ball(NODE, point, (0.035, 0.059, 0.038), 7, 5)
        direction = radial(yaw + (0.337 if k else -1.273))
        leaf(
            a,
            rng,
            point,
            direction,
            rng.uniform(0.7, 1.16) * (0.88 if not k else 1.0),
            angle=rng.uniform(-0.65, 0.656),
            young=young and bool(k),
        )


def trailer(a, rng, side, length):
    # Keep both the bend and the leaves away from the sill. The new
    # growth on the trailing end turns out towards the light.
    start = 1.301 * Y + 0.31 * X + Z * side * 0.17
    t = np.linspace(0, 1, 14)[:, None]
    arch = (
        start + X * 1.362 * t + Z * side * 0.726 * t + Y * (1.711 * t - 1.397 * t * t)
    )
    count = int(length / 0.36) * 3 + 1
    t = np.linspace(0, 1, count)[:, None]
    tail = (
        arch[-1]
        + X * (0.256 * np.sin(4.76 * t) + 0.743 * t - 0.43 * t * t)
        + Z * side * (t * 0.672 + 0.176 * np.sin(8.86 * t))
        - Y * (length * t)
    )
    a.hose(STEM, np.vstack([arch[:-1], tail]), 0.029, 7)
    for j in range(0, count, 3):
        at = tail[j]
        end = j >= count - 4
        yaw = side * (-1.019 if (j // 3) % 2 else 1.243) + rng.uniform(-0.23, 0.23)
        length = rng.uniform(0.714, 1.031) * (0.732 if end else 1.0)
        a.ball(NODE, at, (0.045, 0.055, 0.045), 6, 5)
        a.bar(CORK, at, at + X * 0.028 - Y * 0.114 + Z * side * 0.045, 0.015, 5)
        leaf(
            a,
            rng,
            at,
            radial(np.pi * 0.5 + yaw),
            length,
            angle=-yaw * 0.66,
            drape=True,
            young=end,
        )


def grow(a, seed, on_sill):
    rng = np.random.default_rng(seed)
    pot(a, 1 if on_sill or seed == 83 else 2)
    earth(a, rng)
    for j in range(14 if not on_sill else 11):
        yaw = j * 2.399 + 0.166
        d = radial(yaw)
        if on_sill and d[0] < -0.32:
            # The glass stops new growth on one side of the crock.
            yaw = -0.056 if d[2] > 0 else 3.236
        rise = rng.uniform(0.614, 2.38)
        reach = rng.uniform(0.31, 1.213)
        if seed == 83 and j % 4 == 0:
            rise += 0.822
        spray(a, rng, yaw, reach, rise, young=(j % 3 == 0))
    if on_sill:
        trailer(a, rng, -1, 3.682)
        trailer(a, rng, 1, 2.572)


def cuttings(a):
    from sleepover import DESK

    for pos, r, seed, shelf in [
        ((-70.864, 14.599, -76.47), 3.976, 119, True),
        (DESK + [-21.196, 36.325, 1.064], 3.28, 85, False),
        ((228.0, 0.0, 86.314), 6.42, 83, False),
    ]:
        part(a, grow, pos, np.eye(3) * r, seed, shelf)
