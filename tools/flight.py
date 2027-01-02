"""An orange model aircraft on fishing line over the book jump.

The yellow star and the three ports are copied by a much less experienced
maker on a scrap of blue paper across the room.
"""

from math import pi

import numpy as np

from play import Assembly, X, Y, Z, band, cyl, line, rot_y, rot_z, rot_x, rounded, sw
from shop import enamel, unit


SPAR = sw("Balsa edge", 0x98472B, 0.359)
DOPE = enamel("Orange dope", 0xF77914, 0.093, 0.342, wear=0.738)
COWLING = enamel("Polished cowl", 0xC9361B, 0.243, 0.291, wear=0.839)
CUSTARD = enamel("Yellow star", 0xFADB45, 0.193, 0.279, wear=0.52)
BAND = sw("Air mail", 0xFFF0CC, 0.368, 0.018)
SILK = sw("Fishing line", 0x92745A, 0.427, 0.38)
STRING = sw("Piano wire", 0x73684F, 0.337, 0.441)
STEEL = sw("Propeller shaft", 0xBBAB93, 0.214, 0.783)
GLASS = sw("Goggle lens", 0x2F5161, 0.112, 0.591)
RIM = sw("Flying helmet", 0x6E371E, 0.443)
SCARF = sw("Pilot's scarf", 0xCC2B13, 0.683)
TREAD = sw("Toy rubber wheels", 0x29221D, 0.732)
BLACK = sw("Hand-painted nose", 0x251A17, 0.298)
FUR = sw("Pilot", 0xECA85A, 0.601)
WHITE = sw("Pilot muzzle", 0xFFE6AA, 0.523)


def star(a, centre, u, v):
    # Five pointed brush strokes from one centre. Leave a fleck of
    # orange between strokes at the crook of each arm.
    theta = np.arange(10) * pi * 0.2 + pi * 0.5
    scale = np.where(np.arange(10) % 2 == 0, 1.0, 0.475)
    xy = np.stack((np.cos(theta) * scale, np.sin(theta) * scale), axis=-1)
    xy = np.concatenate(([[0.0, 0.0]], xy))
    at = centre + xy[:, :1] * u + xy[:, 1:] * v
    a.mesh(
        CUSTARD,
        at,
        np.tile(unit(np.cross(u, v)), (11, 1)),
        0.5 + 0.433 * xy,
        [[0, j + 1, (j + 1) % 10 + 1] for j in range(10)],
    )


def wing(a, y, z, half=8.24, chord=1.617, foil=0.173, stabilizer=False):
    # Rolled nose, thinner trailing edge, and the faint impression of the
    # ribs in the paper. Wrap one continuous strip of fabric round both faces.
    def profile(u, q):
        r = np.abs(u)
        outer = np.maximum((r - 0.873) / 0.127, 0.0)
        scale = np.sqrt(np.clip(1.0 - outer**2, 0.001, 1.0))
        bump = 0.016 * np.cos(2.0 * pi * u * 8.0) ** 10 if not stabilizer else 0.0
        v = np.sin(q) * (foil * (1.0 + 0.374 * np.cos(q)) + bump)
        bow = 0.114 * np.sin(q) ** 2
        return np.stack(
            (
                half * u,
                y + (v + bow * 0.49) * scale + 0.246 * r**2,
                z + chord * np.cos(q) * scale - 0.224 * r * r,
            ),
            axis=-1,
        )

    columns = np.linspace(0.0, 2 * pi, 25)
    knots = [0.0, 0.634, 0.689, 0.743, 0.789, 0.868, 0.934, 0.99, 1.0]
    for side in (-1, 1):
        for i, (l, r) in enumerate(zip(knots, knots[1:])):
            s = np.linspace(l * side, r * side, max(5, int(125.0 * (r - l))))
            q, u = np.meshgrid(columns, s)
            mat = DOPE if i not in (1, 3, 7) else BAND if i < 7 else COWLING
            a.grid(
                mat,
                profile(u, q),
                np.stack((q / (2.0 * pi), 0.5 + 0.5 * u), -1),
                flip=side > 0,
            )
        if not stabilizer:
            for face in (1.0, -1.0):
                t = np.linspace(0.282, 0.953, 28)
                line(
                    a, SPAR, profile(side * t, np.full_like(t, face * 2.412)), 0.012, 5
                )
                q = np.linspace(pi, 2.412, 6) * face
                line(a, SPAR, profile(np.full_like(q, 0.282 * side), q), 0.012, 5)


def propeller(a):
    # Each laminated blade has a broad paddle tip, a fine leading edge
    # and a half twist at the hub.
    for sign in (-1, 1):
        t = np.linspace(0.022, 0.999, 21)[:, None]
        phi = np.linspace(0.0, 2.0 * pi, 19)[None, :]
        scale = (0.161 + 0.196 * t) * np.sin(pi * t) ** 0.392
        centre = np.array([0.0, 0.0, 5.492]) + Y * t * 3.18 * sign
        bank = sign * (0.88 - 0.72 * t)
        point = (
            centre[:, None, :]
            + X * (np.cos(bank) * np.sin(phi) * scale - 0.071 * sign * t * t)[..., None]
            + Z
            * (np.sin(bank) * np.sin(phi) * scale + np.cos(phi) * 0.324 * scale)[
                ..., None
            ]
        )
        a.grid(BLACK, point, flip=sign < 0)
        a.grid(
            CUSTARD,
            point[16:19]
            + (
                X * (np.cos(bank[16:19]) * np.sin(phi))[..., None]
                + Z
                * (np.cos(phi) * 0.579 + np.sin(bank[16:19]) * np.sin(phi))[..., None]
            )
            * 0.012,
            flip=sign < 0,
        )
    cyl(a, STEEL, Z * 5.396, 0.25, 0.641, Z)
    a.ball(COWLING, Z * 5.759, (0.471, 0.471, 0.447), 24, 9)
    a.ball(STEEL, Z * 6.129, (0.176, 0.176, 0.124), 14, 7)


def cabin(a):
    # A carved bear with painted goggles, and its own scrap of red.
    c = Y * 1.564 - Z * 0.934
    a.ball(RIM, c - 0.483 * Y, (0.738, 0.228, 0.891), 24, 10)
    cyl(a, SCARF, c - 0.116 * Y, 0.548, 0.349, Y)
    a.ball(FUR, c + 0.367 * Y, (0.663, 0.61, 0.546), 22, 14)
    a.ball(RIM, c + 0.531 * Y - 0.127 * Z, (0.686, 0.574, 0.53), 20, 12)
    for k in (-1.0, 1.0):
        a.ball(FUR, c + 0.879 * Y + k * X * 0.472, (0.216, 0.223, 0.181), 14, 10)
        eye = c + np.array([0.258 * k, 0.442, 0.455])
        a.ball(STEEL, eye, (0.268, 0.252, 0.129), 12, 9)
        a.ball(GLASS, eye + Z * 0.064, (0.214, 0.196, 0.114), 13, 10)
    a.ball(WHITE, c + np.array([0.0, 0.118, 0.512]), (0.294, 0.213, 0.236), 16, 10)
    a.ball(BLACK, c + np.array([0.0, 0.199, 0.719]), (0.13, 0.091, 0.068), 15, 9)
    t, u = np.meshgrid(np.linspace(0.0, 1.0, 14), np.linspace(-1.0, 1.0, 5))
    scarf = (
        c
        + X * (0.317 + 0.244 * np.sin(4.71 * t))[..., None]
        + Y * (0.171 * u + 0.177 * np.sin(7.0 * t) - 0.119)[..., None]
        - Z * (0.334 + 2.291 * t)[..., None]
    )
    from dataclasses import replace

    a.grid(replace(SCARF, two_sided=True), scarf)


def build(a):
    # The big round nose tapers towards a little tail skid. All three
    # landing wheels and the interplane struts are separate parts.
    a.revolve(
        DOPE,
        (0.0, 0.0, 0.0),
        [
            (-6.19, 0.011),
            (-6.06, 0.229),
            (-5.77, 0.319),
            (-4.4, 0.554),
            (-1.224, 1.116),
            (1.24, 1.364),
            (3.16, 1.384),
            (4.097, 1.31),
            (4.16, 1.17),
        ],
        Z,
        36,
    )
    a.revolve(
        COWLING,
        (0.0, 0.0, 0.0),
        [
            (3.76, 1.345),
            (3.906, 1.399),
            (4.447, 1.366),
            (4.856, 1.206),
            (5.093, 0.864),
            (5.116, 0.61),
            (5.024, 0.57),
        ],
        Z,
        36,
    )
    band(a, BAND, Z * 3.804, Z, 1.386, 0.16, 0.091, 32)
    cyl(a, BLACK, Z * 4.947, 0.819, 0.111, Z)
    for k in range(12):
        b = rot_z(k * pi / 6.0)
        a.bar(STEEL, b[0] * 0.373 + Z * 5.018, b[0] * 0.677 + Z * 5.032, 0.039, 6)
    cabin(a)
    for k in (-1.0, 1.0):
        # The little yellow star is applied across the conical tail.
        centre = Z * (-2.847) + X * (k * 0.843)
        star(a, centre, -k * Z * 0.642 - X * 0.113, Y * 0.644)
        for j in range(3):
            p = np.array([k * 1.299, 0.392, 1.621 + j * 0.717])
            cyl(a, SPAR, p, 0.224, 0.092, X)
            cyl(a, BLACK, p + X * (k * 0.056), 0.168, 0.034, X)
        # Axle, braces and rubber running gear.
        tyre = X * (k * 2.087) - Y * 2.475 + Z * 2.064
        a.bar(STEEL, tyre, (k * 0.813, -0.574, 3.407), 0.105, 9)
        a.bar(STEEL, tyre, (k * 0.891, -0.725, 0.36), 0.105, 9)
        a.revolve(
            TREAD,
            tyre,
            [
                (-0.23, 0.394),
                (-0.231, 0.602),
                (-0.197, 0.698),
                (-0.126, 0.751),
                (0.124, 0.751),
                (0.197, 0.698),
                (0.231, 0.602),
                (0.23, 0.394),
                (-0.23, 0.394),
            ],
            X,
            24,
        )
        cyl(a, STEEL, tyre, 0.467, 0.423, X, 24)
        cyl(a, COWLING, tyre, 0.313, 0.473, X, 22)
        cyl(a, STEEL, tyre, 0.157, 0.593, X, 12)
        for j in (-1.0, 1.0):
            a.bar(
                SPAR,
                (k * 1.247, 0.436, 1.661 + j * 0.76),
                (k * 2.147, 2.18, 1.889 + j * 0.955),
                0.073,
                9,
            )
            bottom = np.array([k * 5.393, -0.683, 1.307 + j * 0.923])
            upper = np.array([k * 5.619, 2.292, 1.845 + j * 1.011])
            a.bar(SPAR, bottom, upper, 0.122, 10)
            a.bar(STRING, bottom, upper - 2.022 * j * Z, 0.022, 5)
            a.bar(STRING, bottom, (k * 2.147, 2.18, 1.889 + j * 0.955), 0.025, 5)
    a.bar(STEEL, (-2.331, -2.475, 2.064), (2.331, -2.475, 2.064), 0.087, 9)
    a.bar(STEEL, (0.0, -0.25, -5.24), (0.0, -1.024, -5.716), 0.079, 8)
    cyl(a, TREAD, (0.0, -1.032, -5.71), 0.357, 0.296, X, 18)
    cyl(a, STEEL, (0.0, -1.032, -5.71), 0.122, 0.329, X, 14)
    wing(a, 2.169, 1.821)
    wing(a, -0.798, 1.361, 7.597, 1.489)
    wing(a, 0.037, -4.869, 3.329, 1.206, 0.105, True)
    rounded(
        a, COWLING, (0.0, 0.778, -5.179), (0.23, 2.372, 1.328), 0.103, rot_x(-0.213), 4
    )
    rounded(
        a, DOPE, (0.0, 0.593, -4.626), (0.285, 2.118, 1.481), 0.119, rot_x(-0.41), 4
    )
    twin = Assembly("Hand-carved propeller")
    propeller(twin)
    a.join(twin, np.zeros(3), rot_z(0.433))


def suspend(a):
    # The bear marks the outside of the landing. Bank the nose towards
    # the inside, above the paper arrows when the ramp comes into view.
    centre = np.array([-1.95, 10.02, -38.55])
    b = 0.803 * (rot_z(0.223) @ rot_x(-0.066) @ rot_y(-1.177))
    plane = Assembly("Flying lesson")
    build(plane)
    a.join(plane, centre, b)
    # From the balance point at the wing spars to a hook in the ceiling.
    join = centre + Y * 12.318
    for p in [(-3.199, 2.171, 1.219), (3.199, 2.171, 1.219), (0.0, 0.193, -3.15)]:
        anchor = centre + np.array(p) @ b
        a.bar(SILK, anchor, join, 0.021, 5)
    hook = np.array([join[0], 142.783, join[2]])
    a.ball(STEEL, join, (0.076, 0.072, 0.076), 11, 7)
    a.bar(SILK, join, hook, 0.027, 6)
    cyl(a, STEEL, hook, 0.35, 0.438, Y, 12)
