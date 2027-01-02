"""The wooden houses on the play mat. A corner shop and a sleeping cat."""

from functools import lru_cache

import numpy as np
from beech import board, finish
from play import (
    X,
    Y,
    Z,
    cut,
    cyl,
    decal,
    label,
    rot_x,
    rot_z,
    rounded,
    sw,
    timber,
)
from shop import scatter

# Brush two thin coats over the same beech as the alphabet blocks. The
# bottom edge gets scrubbed past the rug every time the town is put away.
BLUE, RED, YELLOW, GREEN, LEAF, PUTTY = range(6)
COLOURS = (0x25618F, 0xC93D21, 0xEAA82B, 0x14796B, 0x90AA43, 0xF5D99C)
SASH = sw("Buttercream", 0xFFE7BD, 0.531, light=0.069)
GILT = sw("Brass key", 0xF6AF32, 0.31, 0.55)
NAIL = sw("Window trim", 0x462B27, 0.54)
GLASS = (
    sw("Kitchen window", 0xEFA238, 0.37, light=0.31),
    sw("Upstairs window", 0x497491, 0.34, light=0.114),
)
SHADOW = sw("Sleeping mouser", 0x38212A, 0.7)


@lru_cache(None)
def paint(colour):
    n = 192
    grain = board(0, n)
    speckle = scatter(n, 113 + colour, (9, 53, 142, 175))
    y, x = (np.indices((n, n)) + 0.5) / n
    edge = np.minimum.reduce((x, 1 - x, y, 1 - y))
    dry = 0.01 * speckle + 0.009 * np.cos(x * 29)
    coat = np.clip((edge - dry) * 55, 0.0, 0.947)
    coat *= 1 - np.clip((speckle - 2.45) * 2.5, 0.0, 0.81)
    return finish(f"Dipped beech {colour}", grain, COLOURS[colour], coat)


def sash(a, p, right, pane, cat=False):
    """The same push-fit window insert fits all four sides of a block."""
    front = np.cross(right, Y)
    axes = np.stack((right, Y, front))

    def bar(colour, u, v, d, w, h, t):
        a.box(colour, p + right * u + Y * v + front * d, (w, h, t), axes)

    bar(NAIL, 0, 0, 0.033, 1.781, 1.949, 0.094)
    bar(GLASS[pane], 0, 0, 0.091, 1.512, 1.644, 0.045)
    for i in [-1, 1]:
        bar(SASH, 0.81 * i, 0, 0.13, 0.142, 1.869, 0.113)
        bar(SASH, 0, 0.873 * i, 0.14, 1.869, 0.157, 0.168)
    bar(SASH, 0, 0.308, 0.132, 1.603, 0.116, 0.058)
    bar(SASH, 0, 0.528 if cat else 0, 0.13, 0.113, 0.603 if cat else 1.769, 0.064)
    bar(SASH, 0, -0.927, 0.164, 2.018, 0.147, 0.367)
    if cat:
        # A silhouette, just above the sill. The real one is still asleep
        # under the bed on the other side of the room.
        base = p + front * 0.137 - Y * 0.644
        a.ball(SHADOW, base + 0.122 * right, (0.418, 0.252, 0.407), 12, 6)
        c = base - 0.323 * right + 0.14 * Y + front * 0.039
        cyl(a, SHADOW, c, 0.282, 0.124, front, 16)
        for k in (-1, 1):
            cut(
                a,
                SHADOW,
                c + front * 0.06,
                [(0.007, 0.145), (0.224 * k, 0.104), (0.262 * k, 0.421)],
                right,
                Y,
            )


def shopfront(a, p, axis, name):
    # Stripes wrap over the front of a scalloped awning.
    right, up, front = axis
    pitch = rot_x(0.456) @ axis
    for j in range(-4, 5):
        stripe = paint(RED) if j % 2 == 0 else SASH
        at = p + right * (j * 0.52) + pitch[2] * 0.493
        a.box(stripe, at, (0.52, 0.133, 1.032), pitch)
        cyl(a, stripe, at + pitch[2] * 0.476, 0.26, 0.136, front, 16)
    at = p + up * 0.665
    rounded(a, paint(RED), at, (3.623, 0.948, 0.221), 0.089, axis, q=1)
    decal(a, label(name, 0xFFEBCD), at + front * 0.117, right * 2.642, up * 0.61)


def house(a, n):
    body = (BLUE, YELLOW, PUTTY, GREEN, LEAF)[n % 5]
    roof = paint((RED, BLUE, RED, RED, BLUE)[n % 5])
    h = 4.2 + n % 3
    rounded(a, paint(body), Y * h * 0.5, (5.32, h, 4.817), 0.174, q=2)
    for sign in (-1, 1):
        right, front = X * sign, Z * sign
        axes = np.stack((right, Y, front))
        rounded(
            a,
            roof,
            right * 1.521 + Y * (h + 0.717),
            (3.567, 0.66, 5.336),
            0.101,
            rot_z(-0.462 * sign),
            q=1,
        )
        cut(
            a,
            timber,
            Y * h + front * 2.4,
            [(-2.51, -0.08), (2.51, -0.08), (0.0, 1.4)],
            right,
            Y,
        )
        # A brass peg holds the gable on.
        cyl(a, GILT, Y * (h + 0.476) + front * 2.433, 0.212, 0.103, front, 10)
        door = front * 2.43 - right * 1.122 + Y * 1.43
        rounded(a, SASH, door, (1.771, 2.86, 0.187), 0.065, axes, q=1)
        rounded(
            a,
            paint(RED if n % 2 else GREEN),
            door + front * 0.12 - 0.072 * Y,
            (1.432, 2.633, 0.115),
            0.042,
            axes,
            q=1,
        )
        a.box(NAIL, door + Y * 0.39 + 0.186 * front, (0.815, 0.162, 0.091), axes)
        a.ball(GILT, door + right * 0.476 + front * 0.24, (0.127,) * 3, 10, 6)
        sash(a, front * 2.409 + right * 1.082 + Y * 2.142, right, n % 2, n == 4)
        sash(a, right * 2.66 + Y * 2.228, -front, (n + 1) % 2)
        if n in (2, 5):
            shopfront(
                a, front * 2.436 + Y * 3.975, axes, "POST" if n == 2 else "SWEETS"
            )
        elif h > 5.0:
            sash(a, front * 2.409 + Y * (h - 0.861), right, 1)
    stack = np.array([1.62, h + 0.69, 0.617])
    rounded(a, paint(RED), stack, (0.761, 3.14, 0.86), 0.067, q=1)
    rounded(a, roof, stack + Y * 1.507, (1.002, 0.358, 1.105), 0.046, q=1)
