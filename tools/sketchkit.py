"""Where homework was abandoned. A long red pencil still held in the sharpener."""

import numpy as np
from atelier import stock
from shop import X, Y, Z, pi, rounded, sw, part, rot_y, rot_z, cyl, line
from stationery import colour


def sharpener(a):
    # Local +Z points into the pencil. A rounded throat with the point
    # inside it. Let daylight through the gap under the steel cutter.
    die = stock("Alloy", "shop", 3, 0.354, 0.741, colour=0x9CC2BA, bump=0.105)
    zinc = stock("Fluted alloy", "shop", 3, 0.456, 0.655, colour=0x789F99, bump=0.087)
    edge = sw("Shavings", 0xDEC29A, 0.781)
    dark = sw("Sharpener throat", 0x363232, 0.52, 0.15)
    blade = sw("Unpainted blade", 0xC4C8C5, 0.312, 0.754)
    for sign in (-1, 1):
        p = sign * X * 1.871
        rounded(a, die, p + Y * 0.714, (1.242, 3.892, 6.177), 0.238, q=4)
        rounded(a, zinc, p + 2.42 * Y, (1.422, 0.617, 6.62), 0.207, q=3)
        for t in range(13):
            c = p + X * sign * 0.635 + Y * 0.594 + Z * (t - 6) * 0.372
            rounded(a, die, c, (0.215, 2.573, 0.178), 0.084, q=2)
    a.revolve(
        zinc,
        (0, 0, 2.86),
        [
            (0.0, 1.424),
            (0.0, 1.749),
            (0.348, 1.749),
            (0.48, 1.637),
            (0.48, 1.39),
            (-0.78, 1.161),
            (-4.3, 0.157),
        ],
        Z,
        34,
    )
    rounded(a, zinc, Y * -0.858, (4.809, 0.748, 6.013), 0.243, q=3)
    rounded(a, die, (0, 1.569, -1.902), (3.001, 2.07, 2.272), 0.11)
    rounded(a, dark, (0, 1.69, 0.955), (2.81, 0.404, 3.93), 0.116)
    rounded(a, blade, X * 0.289 + Y * 2.661, (2.81, 0.267, 5.75), 0.084, rot_z(-0.088))
    rounded(a, zinc, (-1.527, 2.435, 0), (0.521, 0.482, 5.878), 0.136)
    c = np.array([0.611, 2.811, -0.495])
    cyl(a, die, c, 0.618, 0.31, Y, 26)
    for q in (0.0, pi * 0.5):
        rounded(a, dark, c + Y * 0.153, (0.885, 0.056, 0.149), 0.023, rot_y(0.288 + q))
    # A couple of curled shavings on the blade end.
    for j in range(2):
        t = np.linspace(0, 5.04 + j * 0.3, 37)
        x = -1.372 - 0.438 * j
        c = X * x + Y * (3.28 + 0.151 * j) - Z * (1.091 - j * 0.929)
        p = c + np.stack(
            [(0.681 + j * 0.151) * np.sin(t), 0.67 * np.cos(t), -0.263 * t], axis=-1
        )
        low = p - 0.307 * Z
        s = p + 0.318 * Z
        a.grid(edge, np.stack([low, s]))
        a.grid(edge, np.stack([low, s]) + 0.021 * Y, flip=True)
        line(a, sw("Tip paint", 0xBC2E1F, 0.45), s, 0.029, 5)


def forgotten(a):
    b = rot_y(pi * 0.5 - 0.108)
    # The eraser points towards the depot. Shadows show the tips of
    # the loose, rolling pencils beside the one in the sharpener.
    scale = 1.742
    length = 24.38
    p = np.array([65.683, 1.233, 33.428])
    a.join(colour(3, length), p, b * scale)
    part(a, sharpener, p - b[2] * (length * 0.5 + 1.768) * scale, b)
