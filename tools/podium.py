"""First prize. A yoghurt pot in chocolate foil, on two picture books.

The podium sits between the finish post and the tossed trainer. All three
numbers can be read from either side. Its back is a useful landmark for a
stray car on the way back through the room.
"""

from functools import lru_cache

import numpy as np
from beech import block
from shop import (
    Finish,
    X,
    Y,
    Z,
    cyl,
    enamel,
    line,
    part,
    pi,
    relief,
    rgb,
    rot_y,
    scatter,
    sw,
)
from storybooks import book


@lru_cache(None)
def wrapper():
    # The creases in foil break a broad reflection into hundreds of little
    # planes. An occasional split on a ridge shows the silver reverse.
    n = 384
    folds = scatter(n, 54, (16, 36, 73))
    press = scatter(n, 123, (31, 47, 91))
    fleck = scatter(n, 171, (144, 270, 382))
    y, x = np.indices((n, n)) * (2 * pi / n)
    bent = np.sin(x * 13 + folds * 1.53) + 0.71 * np.sin(y * 6 + press)
    pleat = np.abs(press) + np.abs(folds + bent * 0.47) * 0.81
    height = 0.18 * fleck + 0.28 * bent - pleat
    worn = np.clip(2.47 - 6.44 * pleat + 0.94 * fleck, 0, 1)
    gold = np.array(rgb(0xF9B639), np.float32)
    base = gold + (np.array(rgb(0xEAD9C1)) - gold) * worn[..., None]
    light = np.clip(0.984 + 0.023 * fleck + 0.045 * folds, 0.724, 1.23)
    return Finish(
        "Chocolate foil",
        roughness=0.311,
        metal=0.707,
        normal=relief(height, 0.447),
        diffuse=base * light[..., None],
    )


def pot(a):
    gold = wrapper()
    lid = enamel("Pop top", 0x185489, 0.096, 0.334, 192, 0.29)
    rim = sw("Pot lip", 0xF4DEC0, 0.494)
    # Screw top with its rolled lip and grip ridges, stem and crimped foot.
    cyl(a, lid, Y * 0.217, 1.189, 0.423, Y, 44)
    for t in np.arange(60) * (2 * pi / 60):
        p = 1.179 * (np.sin(t) * X + np.cos(t) * Z)
        cyl(a, lid, p + Y * 0.199, 0.038, 0.319, Y, 6)
    a.revolve(
        lid,
        (0, 0, 0),
        [(0.357, 1.194), (0.413, 1.208), (0.47, 1.149), (0.47, 0.53)],
        Y,
        44,
    )
    a.revolve(
        gold,
        (0, 0, 0),
        [
            (0.458, 1.082),
            (0.539, 1.107),
            (0.619, 1.064),
            (0.754, 0.528),
            (0.889, 0.342),
            (1.317, 0.318),
            (1.399, 0.369),
            (1.471, 0.648),
            (1.657, 0.691),
        ],
        Y,
        41,
    )

    # A thin pot with a flared lip. Use the same soft dent through the
    # returns and the lining so there is no gap around the mouth.
    def foil(m, profile):
        t = np.linspace(0, 2 * pi, 65)[None, :]
        h, r = np.asarray(profile).T[:, :, None]
        wrinkle = 0.026 * np.sin(3 * t + h) + 0.019 * np.cos(7 * t - 0.412 * h)
        wrinkle += 0.013 * np.sin(23 * t + 1.5 * h) + 0.011 * np.cos(39 * t - h)
        rr = r * (1.0 + wrinkle * 0.591)
        ph = h + 0.019 * r * np.sin(4 * t + 0.448 * h)
        points = np.stack((rr * np.sin(t) + 0.029 * (h - 2), ph, rr * np.cos(t)), -1)
        a.grid(m, points, crease=1.38)

    foil(
        gold,
        [
            (1.521, 0.101),
            (1.521, 0.789),
            (1.59, 0.86),
            (1.87, 1.05),
            (2.18, 1.19),
            (2.46, 1.277),
            (2.92, 1.345),
            (3.24, 1.415),
            (3.421, 1.456),
            (3.446, 1.577),
            (3.518, 1.616),
            (3.578, 1.561),
            (3.588, 1.452),
            (3.503, 1.373),
            (3.308, 1.353),
            (3.053, 1.289),
        ],
    )
    foil(
        rim,
        [
            (3.061, 1.29),
            (2.458, 1.223),
            (2.18, 1.121),
            (1.865, 0.95),
            (1.633, 0.795),
            (1.628, 0.04),
        ],
    )
    cyl(a, rim, (0.0, 1.596, 0.0), 0.152, 0.073, Y, 16)
    for hand, colour in [(-1, 0xC81916), (1, 0x235CA5)]:
        loop = np.array(
            [
                (1.296, 3.126),
                (1.652, 3.309),
                (1.904, 3.348),
                (2.067, 3.221),
                (2.086, 2.973),
                (1.997, 2.661),
                (1.663, 2.206),
                (1.281, 1.937),
                (0.936, 1.863),
            ]
        )
        # A bent cord of twisted wrapper with a strand of gift ribbon on
        # each handle. Run the ends into the wall of the cup.
        line(a, gold, loop[:, 0:1] * hand * X + loop[:, 1:2] * Y + 0.075 * Z, 0.116, 11)
        thread = sw("Satin " + str(hand), colour, 0.431, 0.111)
        t = np.linspace(0.0, 1.0, 19)[:, None]
        for j in (0, 1):
            u = np.array([0.0, 1.0])[None, :]
            x = (
                hand * (1.834 + (0.148 if j else 0.613) * t + 0.156 * np.sin(6 * t))
                + (u - 0.5) * 0.178
            )
            y = 3.424 - t * (1.801 if j else 1.466) + 0.094 * t * t * (u - 0.5)
            z = (
                0.14
                + 0.128 * np.sin(t * 7.3 + 0.411)
                + 0.14 * (u - 0.5) * np.sin(9 * t + j)
            )
            cord = np.stack((x, y, z), -1)
            for flip in [False, True]:
                a.grid(thread, cord, flip=flip)
        a.ball(thread, (1.844 * hand, 3.303, 0.148), (0.141, 0.15, 0.168), 13, 7)


def dais(a):
    # The book spines face the approaching cars. A little gap and varying
    # skew make the hand placement visible without tipping any of the feet.
    book(a, (-2.379, 0.629, 0.018), (9.728, 1.258, 5.095), 6, -0.009)
    book(a, (-0.027, 1.951, 0.061), (4.706, 1.386, 5.041), 2, 0.041)
    for number, x, floor, yaw, colour in [
        ("2", -4.791, 1.258, 0.021, 0),
        ("1", 0.0, 2.644, -0.008, 1),
        ("3", 4.809, 0.0, 0.036, 3),
    ]:
        block(
            a,
            (x, floor + 2.333, -0.086 if number == "3" else 0.0),
            4.666,
            yaw,
            colour,
            number,
        )
    part(a, pot, (-0.090, 7.304, 0.091), rot_y(-0.121))


def winners(a):
    part(a, dais, (23.847, 0.0, 13.412), rot_y(-0.234))
