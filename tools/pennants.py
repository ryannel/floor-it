"""Left over from a birthday. Each length of string has two real tie points."""

from dataclasses import replace
from functools import lru_cache

import numpy as np
from play import Y, rounded, line, sw, tape, rot_y, rot_z, textile
from shop import unit

PAPERS = (0xDA4632, 0xF9BC32, 0x24818D, 0xFAE0A7, 0xE07134, 0x738E43, 0x4267A7)
CORD = sw("Baker's twine", 0xDEC69A, 0.832)


@lru_cache(None)
def paper(colour):
    return replace(
        textile("Waxed tissue", colour),
        two_sided=True,
        glow=tuple(
            0.053 * (t / 255.0) ** 2.2
            for t in ((colour >> 16) & 255, (colour >> 8) & 255, colour & 255)
        ),
    )


def hang(a, start, end, count, drop, length, seed):
    rng = np.random.default_rng(seed)
    q = end - start
    across = unit(q)
    face = unit(np.cross(q, Y))
    spacing = np.linalg.norm(q) / count
    radius = min(0.084, spacing * 0.024)

    def cord(t):
        return start + t[..., None] * q - Y * drop * (4.0 * t * (1.0 - t))[..., None]

    line(a, CORD, cord(np.linspace(0.0, 1.0, count * 7 + 1)), radius, 7)
    for k in range(count):
        c = (k + 0.5) / count
        width = rng.uniform(0.346, 0.444) / count
        long = length * rng.uniform(0.844, 1.044)
        crease = rng.uniform(-0.185, 0.222) * long
        flutter = rng.uniform(-0.089, 0.076) * long
        turn = rng.uniform(-0.059, 0.08)
        u, t = np.meshgrid(
            np.linspace(-1.0, 1.0, 9),
            [0.0, 0.021, 0.044, 0.18, 0.381, 0.654, 0.81, 0.961, 0.996],
        )
        root = cord(c + width * u * (1.0 - t))
        curl = radius * 0.89 + t * (
            crease + flutter * np.cos(4.0 * u + 0.947) * (1.0 - t)
        )
        shift = t * t * (0.093 * np.sin(k + 1.6) + turn * t)
        p = (
            root
            + (shift * long)[..., None] * across
            - Y * (long * t)[..., None]
            + face * curl[..., None]
        )
        mat = paper(PAPERS[(k * 3 + seed) % len(PAPERS)])
        uv = np.stack([0.5 + u * 0.48 * (1.0 - t), 0.017 + t * 0.96], -1)
        a.grid(mat, p, uv, flip=True)
        # A folded flap wraps right over the string. The reverse side can
        # be seen when we come back underneath on the second lap.
        b = cord(c + width * u[0])
        arc = np.linspace(0.0, np.pi, 8)
        fold = np.vstack(
            (
                np.stack((np.cos(arc), np.sin(arc)), -1) * radius * 1.126,
                [[-radius * 1.198, -long * 0.096]],
            )
        )
        pts = b[None] + face * fold[:, None, 0, None] + Y * fold[:, None, 1, None]
        a.grid(mat, pts)


def across_room(a):
    from sleepover import DESK

    # The window catch faces into the room (+X), the desktop lip faces
    # towards the bed (+Z). Tape both ends before hanging the pennants.
    p = np.array([-76.567, 35.42, -101.5])
    q = DESK + [-34.064, 35.267, 14.549]
    rounded(a, tape, p, (0.775, 3.737, 0.121), 0.048, rot_y(np.pi * 0.5))
    rounded(a, tape, q, (3.881, 1.179, 0.092), 0.036, rot_z(0.074))
    hang(a, p, q, 18, 3.33, 4.728, 2)
