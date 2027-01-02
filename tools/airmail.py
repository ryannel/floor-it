"""A postal service for the moon. A mailing tube, crayon, tape and two offcuts."""

from functools import lru_cache

import cv2
import numpy as np
from PIL import Image

from atelier import box_paper, indigo, stock
from shop import (
    HOME,
    Finish,
    X,
    Y,
    Z,
    relief,
    rot_x,
    rot_y,
    sw,
    part,
    rounded,
    line,
    pi,
)

radius = 4.65
hub = Y * (radius + 0.045)
edge = sw("Pulp edge", 0xD4A875, 0.92)
flute = sw("Folded card", 0x986039, 0.97)
core = sw("Dark roll", 0x432513, 0.98)
tomato = stock("Poster paint", "home", 0, 0.87, 0.0, colour=0xCE3521, bump=0.16)
cream = stock("Off-white card", "home", 0, 0.93, 0.0, colour=0xF5D99F)
sun = stock("Yellow paper", "home", 3, 0.76, 0.0, colour=0xFFBD32)
foil = stock("Kitchen foil", "shop", 3, 0.495, 0.76, colour=0xDADBE0, bump=0.31)


@lru_cache(None)
def letter(i):
    # Three actual drawings on torn paper. The texture stops a few
    # fibres shy of the crease that separates the sheets in the scan.
    with Image.open(HOME / "art/bedroom/cardcrew.png") as im:
        w, h = im.size
        p, q = ((0.014, 0.348), (0.363, 0.66), (0.673, 0.994))[i]
        raw = np.array(
            im.convert("RGB").crop((8, int(p * h), w - 8, int(q * h))), np.float32
        )
    value = raw.mean(axis=2)
    burr = value - cv2.GaussianBlur(value, (0, 0), 2.45)
    return Finish(
        ("Roll call", "Moon mail", "A green friend")[i],
        diffuse=raw,
        normal=relief(burr * 0.012, 0.47),
        roughness=0.87,
    )


def skin(a, mat, x, r, t, *, uv=None, inside=False):
    # Project each hand drawn strip in arc length along the tube. Slightly
    # uneven paper, with lifted corners on the overlapping pasted edges.
    x, t = np.meshgrid(x, t)
    r = np.broadcast_to(r, x.shape)
    p = hub + np.stack([x, np.sin(t) * r, np.cos(t) * r], axis=-1)
    if uv is None:
        uv = np.stack([(x - x.min()) * 0.13, -t * 0.77], axis=-1)
    a.grid(mat, p, uv, flip=inside)
    return p


def scrap(a, i, c, width, height, t, reverse=False):
    u, v = np.meshgrid(np.linspace(0, 1, 44), np.linspace(0, 1, 24))
    raw = np.stack((u, v if reverse else 1 - v), axis=-1)
    if reverse:
        raw[:, :, 0] = 1 - u
    x = c + (u - 0.5) * width + 0.076 * np.sin(v * 3 + i * 2) + 0.052 * v
    theta = t + (v - 0.5) * height / radius - 0.012 * np.sin(5.3 * u + i) - 0.021 * u
    r = (
        radius
        + 0.045
        + 0.036 * np.sin(13 * u + 1.9 * v) ** 6
        + 0.073 * (2 * u - 1) ** 18 * (2 * v - 1) ** 4
    )
    p = hub + np.stack([x, np.sin(theta) * r, np.cos(theta) * r], axis=-1)
    a.grid(letter(i), p, raw)
    # A thin broken edge. Let the cut catch light even when the ink is in shade.
    for rim in (p[0], p[:, -1], p[-1, ::-1], p[::-1, 0]):
        inside = rim.copy()
        inside[:, 1:] = hub[1:] + (inside[:, 1:] - hub[1:]) * 0.964
        a.grid(edge, np.stack([inside, rim]))


def wing(a, variant):
    # Trapezoidal fins cut with scissors. The skins have some thickness.
    r = radius - 0.127
    high = (9.08, 8.05, 8.36)[variant]
    u, v = np.meshgrid(np.linspace(0.0, 1.0, 44), np.linspace(0.0, 1.0, 9))
    x = (15.0 + 12.9 * v) * (1 - u) + (29.86 + 4.42 * v) * u
    y = r + (high - r) * v + 0.035 * np.sin(x * 3.1)
    z = 0.052 * np.sin(1.71 * y + 0.54 * x) + 0.025 * v
    p = np.stack([x, y, z], axis=-1)
    for side in (-1, 1):
        a.grid(
            tomato,
            p + side * Z * 0.116,
            np.stack([u * 1.52, 1 - v], axis=-1),
            flip=side < 0,
        )
        # One strip of tape on the root, another near the tip.
        for start, end, m in ((0, 3, indigo), (6, 7, sun)):
            a.grid(m, p[start : end + 1] + side * Z * 0.131, flip=side < 0)
    for rim in (p[0], p[:, -1], p[-1, ::-1], p[::-1, 0]):
        a.grid(flute, np.stack([rim + Z * 0.116, rim - Z * 0.116]))
        for side in (-1, 1):
            line(a, edge, rim + Z * (0.105 * side), 0.021, 5)
        # The exposed corrugation, cut across the box lid.
        weave = np.arange(len(rim))
        line(a, edge, rim + Z * ((weave % 2 - 0.5) * 0.198)[:, None], 0.0145, 4)


def fuse(a):
    # The fire is a child's concertina of yellow and red paper. A roll of
    # crepe has slipped out from under the bell and still holds the folds.
    from shop import cyl

    rod = np.array([38.43, 0.816, -3.64])
    cyl(a, flute, rod, 0.798, 14.33, X, 33)
    band = stock("Padded / Crepe", "home", 3, 0.903, 0.0, colour=0xE9761F, bump=0.262)
    a.revolve(
        band,
        rod,
        [(-7.23, 0.772), (-7.16, 0.816), (7.13, 0.825), (7.24, 0.776)],
        X,
        33,
        repeat=(2.7, 4.76),
    )
    for sign in (-1, 1):
        p = rod + sign * 7.203 * X
        cyl(a, edge, p, 0.646, 0.13, X, 23)
        cyl(a, core, p + sign * 0.087 * X, 0.509, 0.105, X, 23)
    # The roll is beside the nozzle. Fluted paper fans from inside
    # the lip and unravels over the roll, in three crooked plumes.
    u, v = np.meshgrid(np.linspace(0, 1, 39), np.linspace(-1, 1, 9))
    for i, mat in enumerate((tomato, sun, band, sun, tomato)):
        tip = (11.821, 9.78, 12.192, 7.88, 10.32)[i]
        x = 32.94 + u * (tip - 2.67 * np.abs(v - 0.148 * np.cos(xi := i * 1.72)))
        z = (
            (i - 2) * (0.916 + 0.642 * u)
            + v * (0.621 + 0.554 * u)
            + 0.247 * np.sin(u * 6.0 + xi)
            - 0.326 * u
        )
        up = np.exp(-(((u - 0.031) / 0.204) ** 2))
        y = 0.403 + 0.465 * (1.0 + np.cos(21.18 * u + i)) + 0.303 * (1.0 - np.abs(v))
        lift = np.sqrt(np.maximum(0.0, 0.845**2 - (z - rod[2]) ** 2)) + rod[1]
        y = np.maximum(
            y, lift + 0.086 * (i - 1) + 0.141 * np.sin(23.74 * u) + 0.045 * v
        )
        y += (3.161 + i * 0.582 + 0.391 * np.cos(1.34 * xi) - y) * up
        p = np.stack([x, y, z], axis=-1)
        uv = np.stack([1.13 * u, 0.5 * v], axis=-1)
        a.grid(mat, p, uv, flip=True, crease=1.36)
        a.grid(mat, p - 0.021 * Y, uv, crease=1.36)
    # Foil tape holds the paper on the roll.
    a.revolve(foil, rod, [(-5.43, 0.828), (-4.98, 0.831)], X, 35)


def body(a):
    fuse(a)
    t = np.linspace(-pi / 2, 1.5 * pi, 65)
    skin(a, box_paper, np.linspace(-17.0, 29.98, 15), radius, t)
    skin(a, flute, [-17.0, 29.99], radius - 0.153, t, inside=True)
    for x in (-17.0, 29.97):
        a.revolve(
            edge,
            hub,
            [
                (x - 0.044, radius - 0.165),
                (x - 0.044, radius + 0.022),
                (x + 0.044, radius + 0.022),
                (x + 0.044, radius - 0.165),
            ],
            X,
            64,
        )
    # Blue edging and a stripe where the child rolled two sheets together.
    for p, w, m in (
        (-16.83, 1.49, indigo),
        (-15.27, 0.45, sun),
        (12.98, 0.51, tomato),
        (27.62, 1.77, indigo),
        (29.45, 0.42, sun),
    ):
        skin(a, m, [p, p + w], radius + 0.057, t)
    scrap(a, 0, -1.1, 24.78, 8.36, 0.213)
    scrap(a, 1, 20.17, 12.81, 4.27, 0.173)
    scrap(a, 2, -1.1, 24.72, 3.433, 1.69)
    # The return journey sees the back of the roll from the high lane.
    scrap(a, 1, -1.05, 24.79, 7.49, 3.05, True)

    # Nose folded from a circle. Uneven overlap and a little rumpled collar.
    def cap(x):
        return 0.125 + (x + 29.6) * 0.371

    x = np.array([-29.6, -29.33, -28.5, -25.72, -23.77, -22.17, -18.54, -17.07, -16.77])
    skin(a, tomato, x, cap(x), t)
    a.revolve(sun, hub, [(-29.73, 0.037), (-29.6, 0.165), (-28.13, 0.728)], X, 24)
    skin(a, cream, [-22.59, -21.5], cap(np.array([-22.59, -21.5])) + 0.042, t)
    skin(a, sun, [-21.45, -21.09], cap(np.array([-21.45, -21.09])) + 0.05, t)
    t0 = np.linspace(0.415, 0.49, 4)
    skin(a, tomato, x, cap(x) + 0.083, t0)
    for angle in (0.85, 2.1, 3.36, 5.0):
        skin(
            a,
            indigo,
            [-18.5, -17.13, -16.63, -15.73],
            [4.34, 4.867, 4.91, 4.76],
            np.linspace(angle, angle + 0.263, 7),
        )
    for k, t0 in enumerate((0.0, -2 * pi / 3, 2 * pi / 3)):
        part(a, wing, hub, rot_x(t0), k)
    # A crinkly foil lip around a deep dark tube.
    t = np.linspace(-pi / 2, 1.5 * pi, 99)
    x = np.array([29.17, 30.05, 30.66, 31.0, 32.7, 33.08])
    r = [4.25, 4.43, 3.45, 3.39, 4.19, 4.29]
    d = 0.054 * np.sin(t * 23)[:, None] + 0.063 * np.sin(t[:, None] * 11 + x * 4)
    skin(a, foil, x, np.array(r) + d, t)
    skin(a, core, x, np.array(r) - 0.175 + d, t, inside=True)
    a.revolve(core, hub, [(29.35, 4.474), (29.36, 0.012)], X, 55)
    a.revolve(
        foil,
        hub,
        [(32.89, 4.29), (33.15, 4.401), (33.28, 4.305), (33.19, 4.019), (32.85, 3.88)],
        X,
        60,
    )


def launch(a):
    # A shallow box under one end of the nose with two ribbons and a
    # hand-addressed envelope. The box leaves the railway just enough room.
    p = np.array([131.94, 0.0, -3.38])
    b = rot_y(0.11)
    rounded(a, box_paper, p + Y * 0.902, (10.056, 1.805, 7.99), 0.127, b, 3, 7.0)
    rounded(a, core, p + Y * 1.684, (10.09, 0.075, 8.05), 0.036, b)
    rounded(a, cream, p + Y * 1.929, (10.223, 0.419, 8.18), 0.085, b, 3, 6.8)
    for x in (-3.59, 3.22):
        c = p + b[0] * x
        for sign in (-1, 1):
            a.box(indigo, c + b[2] * 4.01 * sign + Y * 0.84, (0.724, 1.68, 0.038), b)
            a.box(indigo, c + b[2] * 4.086 * sign + Y * 1.925, (0.725, 0.431, 0.036), b)
        a.box(indigo, c + Y * 2.158, (0.725, 0.044, 8.19), b)
    part(a, body, (160.16, 0.0, -5.27), rot_y(0.086))
