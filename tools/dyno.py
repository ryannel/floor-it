"""A rolling road for close inspection of the same cars that race."""

from atelier import *
from cardstock import crayon, dressing, plush, star
from rooms import hoop
from foundry import ink, leather, gun, chrome, scarlet
from deliver import pack
from beech import block
from house import pencil, base, paper, paintbox
from storybooks import book
from random import Random

steel = sw("Chassis", 0x33404B, 0.251, 0.782)
brass = sw("Cap screw", 0xD39942, 0.267, 0.74)
chalk = sw("Workshop ink", 0xEFD6A1, 0.54)
rim = sw("Polished rim", 0xBCB7A5, 0.267, 0.731)
bamboo = stock("Birch ply", "home", 1, 0.53, 0.0, gain=(1.376, 1.569, 1.679), bump=0.11)
wash = sw("Cutting mat", 0x22585A, 0.686)


def cap(a, c, rot):
    cyl(a, chrome, c, 0.065, 0.025, Y, 14)
    rounded(a, gun, c + Y * 0.014, (0.081, 0.007, 0.017), 0.006, rot_y(rot), q=1)
    rounded(a, gun, c + Y * 0.014, (0.017, 0.007, 0.081), 0.006, rot_y(rot), q=1)


def cradle():
    a = Assembly("Roller cradles")
    rounded(a, steel, (0.0, -0.358, 0.0), (0.866, 0.152, 0.758), 0.056, q=2)
    for i in [-1, 1]:
        rounded(a, gun, (i * 0.376, -0.207, 0.0), (0.089, 0.313, 0.726), 0.044)
        for k in [-1, 1]:
            cyl(a, brass, (i * 0.428, 0.0, 0.179 * k), 0.079, 0.042, X, 12)
            cyl(a, rim, (i * 0.46, 0.0, 0.179 * k), 0.04, 0.063, X, 12)
        for j in [-1, 1]:
            cyl(a, chrome, (0.235 * i, -0.467, 0.187 * j), 0.051, 0.419, Y, 11)
            cyl(a, brass, (0.235 * i, -0.554, 0.187 * j), 0.074, 0.243, Y, 12)
    return a


def roller():
    a = Assembly("Grip drum")
    a.revolve(
        gun,
        Y * 0.0,
        [
            (-0.359, 0.0001),
            (-0.359, 0.116),
            (-0.338, 0.141),
            (0.338, 0.141),
            (0.359, 0.116),
            (0.359, 0.0001),
        ],
        X,
        24,
    )
    for x in (-0.287, 0.286):
        cyl(a, chrome, (x, 0.0, 0.0), 0.145, 0.046, X, 19)
    for j in range(10):
        b = rot_x(tau * j / 10.0)
        rounded(
            a,
            butter if j in [2, 3] else ink,
            b[1] * 0.134,
            (0.531, 0.019, 0.058),
            0.009,
            b,
            q=1,
        )
    return a


def playroom(a):
    # The bench is on the floor, just under the bedroom window. A wood block
    # here is about an inch tall. Keep the centre of the glazing unobstructed
    # so a moving strip of sunshine reaches the wheels.
    from room import plaster, trim, cord, bulb, shelf, leaf
    from house import cream, chart, tape

    wall = 11.06
    rng = Random(81)
    floor = -0.953
    for side in range(4):
        b = Assembly("Room bay")
        if side == 1:
            for d in (-1, 1):
                b.box(plaster, (8.58 * d, 5.0, 0.0), (5.0, 12.0, 0.28), scale=3.0)
                rounded(
                    b, trim, (6.15 * d, 5.75, 0.159), (0.34, 10.15, 0.473), 0.045, q=1
                )
                rounded(
                    b, trim, (3.89 * d, 5.75, 0.102), (0.135, 10.11, 0.266), 0.026, q=1
                )
            b.box(plaster, (0.0, -0.109, 0.0), (12.212, 1.724, 0.28), scale=3.0)
            b.box(trim, (0.0, 0.751, 0.44), (13.149, 0.186, 1.214))
            b.box(trim, (0.0, 8.78, 0.107), (12.48, 0.235, 0.38))
            # Loose clusters of foliage and the porch rail seen through the sash.
            from garden import border

            for j, (x, y, height, radius) in enumerate(
                [
                    (-9.1, -6.0, 12.6, 4.6),
                    (-4.3, -4.97, 8.52, 4.61),
                    (0.573, -5.669, 9.43, 4.273),
                    (6.13, -6.76, 12.41, 4.54),
                    (10.13, -4.87, 10.36, 3.8),
                ]
            ):
                border(
                    b,
                    (x, y, -rng.uniform(6.52, 8.7)),
                    "alder",
                    height,
                    radius,
                    0.79 * j,
                    j,
                )
            b.box(leaf, (0.0, -2.77, -11.7), (32.0, 6.1, 2.1))
            b.box(trim, (0.0, 1.4, -3.39), (19.0, 0.22, 0.21))
            for x in range(-9, 10, 2):
                b.box(trim, (x, -0.168, -3.39), (0.19, 3.126, 0.21))
        else:
            b.box(plaster, (0.0, 5.0, 0.0), (22.18, 12.0, 0.28), scale=3.0)
        for height, thick, depth in [
            (-0.583, 0.751, 0.272),
            (-0.183, 0.126, 0.315),
            (-0.862, 0.147, 0.38),
        ]:
            rounded(b, trim, (0.0, height, 0.176), (22.137, thick, depth), 0.037, q=1)
        if side != 1:
            # One gently sagging thread of warm lights, fixed with tape.
            t = np.linspace(0.0, 1.0, 21)
            c = np.stack(
                [
                    -10.42 + 20.84 * t,
                    3.86 + side * 0.053 - 4.0 * t * (1.0 - t) * 2.12,
                    0.34 + 0.423 * np.sin(t * pi),
                ],
                axis=-1,
            )
            line(b, cord, c, 0.018, 5)
            for i, p in enumerate(c):
                if i == 0 or i == len(c) - 1:
                    b.box(tape, p + Z * 0.038, (0.31, 0.71, 0.038), rot_z(0.452))
                    continue
                b.bar(cord, p, p - Y * 0.092, 0.039, 6)
                b.ball(bulb, p - Y * 0.182, (0.103, 0.122, 0.103), 8, 5)
                if i % 4 == 1:
                    b.bar(cream, p, p - Y * 0.646, 0.012, 4)
                    part(
                        b,
                        star,
                        p - Y * 0.739,
                        rot_x(pi * 0.5),
                        (0.0, 0.0, 0.0),
                        0.303,
                        0.513 * i,
                        chart,
                    )
        if side in (0, 2):
            # A row of storybooks low down in a cubby on the opposite wall.
            part(
                b,
                shelf,
                ((-6.19 if side == 0 else 5.86), floor, 1.71),
                np.eye(3) * 0.249,
                26.0,
                18.0,
                1,
                10.5,
                73 + side,
            )
        a.join(b, -rot_y(side * pi * 0.5)[2] * wall, rot_y(side * pi * 0.5))

    # Blocks in independent groups so the camera never passes through a wall
    # of letters. Rest each base on either bare floor or the carpet backing.
    def word(s, x, z, y, w, angle, col):
        step = rot_y(angle)[0] * (w * 1.117)
        for k, letter in enumerate(s):
            centre = X * x + Z * z + Y * (y + 0.5 * w) + step * (k - (len(s) - 1) * 0.5)
            block(a, centre, w, angle + rng.uniform(-0.079, 0.077), col + k, letter)

    # A two-book podium brings the lettering just over the dashboard.
    for j in (0, 1):
        book(
            a,
            np.array([1.13, floor + 0.338 + j * 0.676, -7.78]),
            (5.899, 0.676, 3.173),
            j * 3 + 4,
            -0.127 + 0.12 * j,
        )
    for args in [
        ("GO!", 1.103, -7.53, floor + 1.352, 1.399, -0.041, 1),
        ("A", 7.58, -5.56, floor, 2.117, -0.938, 2),
        ("B", 7.58, -5.56, floor + 2.117, 1.877, -0.723, 4),
        ("PIT", 7.76, 0.04, floor, 1.39, -1.621, 3),
        ("V8", -2.312, 7.53, floor, 1.853, pi - 0.124, 0),
        ("R", -7.93, 5.85, floor, 2.327, 2.893, 4),
        ("S", -7.93, 5.85, floor + 2.327, 2.032, 2.746, 2),
        ("Z", -8.28, -2.655, floor, 1.621, 0.949, 3),
        ("A", -6.994, -6.596, floor + 0.399, 1.924, 0.713, 5),
        ("B", -6.994, -6.596, floor + 2.323, 1.84, 0.546, 0),
    ]:
        word(*args)
    for i in range(3):
        book(
            a,
            np.array([7.98, floor + 0.239 + i * 0.478, 5.004]),
            (4.315, 0.478, 3.977),
            i * 2 + 1,
            -0.078 + 0.138 * i,
        )
    word("1", 7.52, 5.126, floor + 1.434, 2.0, -0.242, 0)


def stand():
    a = Assembly("The pit bench")
    # Tape on a pencil-box lid. Rear working face sits below the lowest spring stop.
    rounded(a, leather, (0.0, -0.853, 0.0), (3.772, 0.169, 4.291), 0.068)
    rounded(a, bamboo, (0.0, -0.661, 0.0), (3.926, 0.306, 4.446), 0.09, rep=0.441)
    rounded(a, steel, (0.0, -0.519, 0.0), (3.709, 0.074, 4.217), 0.041)
    for i in [-1, 1]:
        for j in [-1, 1]:
            rounded(
                a, ink, (i * 0.764, -0.471, j * 0.875), (1.386, 0.053, 1.319), 0.026
            )
            for x in (1.703, 0.088):
                cap(a, np.array([i * x, -0.476, j * 1.862]), 0.672 * i + 0.971 * j)
        for j in range(14):
            z = -1.506 + j * 0.231
            rounded(
                a,
                ink if j % 2 else butter,
                (1.701 * i, -0.479, z),
                (0.211, 0.018, 0.226),
                0.007,
                rot_y(-0.231 * i),
                q=1,
            )
            for dz in [-0.05, 0.05]:
                a.box(chalk, (i * 1.503, -0.479, z + dz), (0.052, 0.031, 0.018))
        rounded(a, rouge, (0.0, -0.459, i * 1.971), (2.866, 0.056, 0.112), 0.028)
        for x, m in zip([-0.438, 0.0, 0.438], [rouge, butter, turquoise]):
            cyl(a, chrome, (x, -0.416, i * 1.744), 0.113, 0.092, Y, 15)
            cyl(a, m, (x, -0.362, i * 1.744), 0.082, 0.041, Y, 15)
    for j in range(13):
        rounded(
            a, ink, (0.0, -0.471, (j - 6) * 0.103), (0.462, 0.027, 0.063), 0.008, q=1
        )
    # A hand-cut grid, scraps and playroom wood outside the work area.
    b = Assembly("Carpet")
    dressing(b)
    plush(b, False)
    a.join(b, Y * -0.817)
    rounded(a, wash, (0.0, -0.968, 0.0), (7.161, 0.126, 6.435), 0.066, rot_y(-0.082))
    q = rot_y(-0.082)
    for i in range(-13, 14):
        how = 0.024 if i % 5 == 0 else 0.009
        a.box(chalk, Y * -0.906 + q[0] * i * 0.251, (how, 0.015, 6.21), q)
        if abs(i) < 13:
            a.box(chalk, Y * -0.906 + q[2] * i * 0.251, (6.91, 0.014, how), q)
    for x, z, d in [(-3.13, 1.095, 0.523), (2.627, -2.548, 1.639)]:
        part(a, crayon, (x, -0.694, z), rot_y(d) * 1.13)
    for i, (x, z) in enumerate(
        [(4.0, -1.0), (-5.0, 3.84), (2.0, -4.9), (-0.7, 4.11), (-3.718, -2.553)]
    ):
        block(a, np.array([x, -0.403, z]), 1.049, 0.493 * i, i, "SPEED"[i])
    for i in [0, 1, 2]:
        book(
            a,
            np.array([-3.45, -0.791 + 0.271 * i, 3.664]),
            (3.8, 0.268, 3.176),
            i + 2,
            -0.63 + 0.235 * i,
        )
    playroom(a)
    return a


if __name__ == "__main__":
    for factory in (roller, cradle, stand):
        save(pack(factory()), "moving", factory.__name__)
