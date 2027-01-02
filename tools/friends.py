"""Sewn toys and the much larger creature that thinks they're hers."""

from play import *

from coat import coat as fuzzy, stripe, sock, orange_fur
from bear import teddy, thread

pawpad = sw("Toe beans", 0xF49785, 0.614)


def ear(a, t):
    # Round the point and curve the ear back away from the crown.
    b = rot_z(t * -0.535)
    o = np.array([t * 4.522, 4.7, -1.1])
    for m, sh, d in [(orange_fur, 1.0, 0.0), (pawpad, 0.72, 0.989)]:
        p = Assembly("ear")
        loft(
            p,
            m,
            [
                (-1.3, 2.41, -1.547, 0.917),
                (0.0, 2.778, -1.474, 1.348),
                (2.0, 1.723, -0.852, 1.249),
                (4.076, 0.618, -0.332, 0.622),
                (4.497, 0.238, -0.078, 0.279),
            ],
            power=2.0,
            sides=25,
        )
        a.join(p, o + Z * d, rot_x(-pi * 0.5) @ b * sh)


def tabby(a):
    # Fur on the bridge of the nose is short. Use the actual ellipsoid for
    # every lid and marking so even an oblique view has a readable face.
    cranium = np.array([8.2, 6.778, 6.49])

    def face(x, y, puff=0.1):
        z = cranium[2] * np.sqrt(
            np.clip(1.0 - (x / cranium[0]) ** 2 - (y / cranium[1]) ** 2, 0.001, 1.0)
        )
        return np.stack((x, y, z + puff), axis=-1)

    def mark(m, x, y, width, depth):
        # Taper the ends into the coat and gently vary the edge.
        u, v = np.meshgrid(np.linspace(-1.0, 1.0, 6), np.linspace(0.0, 1.0, 22))
        fx = x(v)
        fy = y(v)
        tx, ty = np.gradient(fx, axis=0), np.gradient(fy, axis=0)
        # Let each handmade stripe narrow towards the scalp and cheeks.
        vlen = np.hypot(tx, ty) + 1.0e-7
        rim = 1.0 - (fx / cranium[0]) ** 2 - (fy / cranium[1]) ** 2
        span = np.maximum(0.008, np.minimum(width(v), 1.98 * rim))
        inv = span * u / vlen
        minimum_height = np.minimum(span * 0.27, 0.079)
        xyz = face(fx + ty * inv, fy - tx * inv, depth + minimum_height * (1.0 - u * u))
        a.grid(m, xyz, normal=unit(xyz / (cranium**2)))

    fuzzy(a, orange_fur, (0, 0, 0), cranium, 12486, 0.131, seed=8)
    mark(
        sock,
        lambda v: v * 0.0,
        lambda v: 3.26 - 6.21 * v,
        lambda v: 0.05 + 2.86 * v**1.25,
        0.075,
    )
    for t in (-1, 1):
        ear(a, t)
        chin = np.array([t * 1.711, -2.628, 5.483])
        chin_size = (2.891, 2.184, 2.643)
        fuzzy(a, sock, chin, chin_size, 1823, 0.105)

        # Closed eyes with a warm pale rim underneath the lashes.
        def lid(v):
            return t * (1.68 + 3.99 * v)

        def curve(v):
            return 0.98 - 0.693 * np.sin(v * pi) + 0.32 * v

        mark(
            sock,
            lid,
            lambda v: curve(v) - 0.31,
            lambda v: 0.025 + 0.356 * np.sin(v * pi),
            0.099,
        )
        v = np.linspace(0.0, 1.0, 22)
        line(
            a,
            thread,
            face(lid(v), curve(v), 0.259),
            0.089 + 0.167 * np.sin(v * pi)[:, None, None] ** 0.53,
            8,
        )
        for i in range(5):
            x = 2.819 + 0.273 * (i % 2)
            y = -3.535 + i * 0.48
            z = chin[2] + chin_size[2] * sqrt(
                1.0
                - ((x - abs(chin[0])) / chin_size[0]) ** 2
                - ((y - chin[1]) / chin_size[1]) ** 2
            )
            a.ball(chesnut, (t * x, y, z), (0.105, 0.092, 0.098), 8, 5)
            v = np.linspace(0.0, 1.0, 15)
            whisker = np.stack(
                (
                    t * (x + (4.36 + 0.44 * sin(1.37 * i)) * v),
                    y + 0.35 * np.sin(v * pi) + (i - 2.27) * 0.653 * v,
                    z + 2.48 * v - 1.024 * v * v,
                ),
                axis=-1,
            )
            line(a, cream, whisker, 0.074 * (1.0 - 0.854 * v[:, None, None]), 5)
        for j in range(3):
            y = (j - 1) * 1.307 - 1.806
            mark(
                stripe,
                lambda v: t * (5.17 + 1.5 * v),
                lambda v: y - 0.36 * v + 0.176 * np.sin(4.86 * v),
                lambda v: 0.063 + 0.274 * v**0.57,
                0.097,
            )
        for i in range(3):
            mark(
                stripe,
                lambda v: (
                    t * (0.992 + 1.472 * i + v * 0.204 + 0.124 * np.sin(8.17 * v))
                ),
                lambda v: (1.981 + 0.196 * i) + v * (4.37 - 0.582 * i),
                lambda v: 0.041 + 0.383 * np.sin(1.834 * v) ** 0.717,
                0.108,
            )
    # A rounded triangle, with the smaller lower edge meeting a curved mouth.
    fuzzy(a, sock, (0.0, -1.918, 6.328), (1.552, 1.935, 1.417), 498, 0.116)
    a.ball(pawpad, (0.0, -1.394, 7.867), (1.078, 0.567, 0.536))
    for t in (-1, 1):
        a.ball(chesnut, (t * 0.596, -1.463, 8.29), (0.173, 0.118, 0.053), 9, 6)
        line(
            a,
            thread,
            [
                (0.0, -1.797, 8.089),
                (0.0, -2.685, 7.921),
                (t * 0.461, -3.122, 7.963),
                (t * 0.949, -3.18, 7.985),
                (t * 1.512, -3.058, 8.139),
            ],
            0.085,
            7,
        )


def kitten(a):
    # Local +X is the unoccupied floor to the right of the route.
    fuzzy(
        a,
        orange_fur,
        (18.14, 7.39, -18.68),
        (8.64, 8.03, 20.665),
        11065,
        0.208,
        rot_y(-0.069),
    )
    part(a, tabby, (12.433, 5.76, -4.73), rot_z(0.119) @ rot_y(-0.39) * 0.927)
    fuzzy(a, orange_fur, (17.71, 2.56, 6.976), (6.036, 2.595, 2.8), 2984, 0.173)
    fuzzy(a, sock, (14.371, 2.369, 7.698), (3.516, 2.454, 2.81), 1814, 0.177)
    # Collar and brass name tag.
    a.revolve(
        red,
        (18.81, 6.498, -8.56),
        [(-1.0, 7.0), (-0.756, 7.714), (0.774, 7.714), (1.0, 7.0)],
        X,
        36,
    )
    cyl(a, bright, (19.15, 3.8, -1.638), 1.437, 0.42, -X, 24)


def paw():
    a = Assembly("Pounce")
    fuzzy(a, orange_fur, (-3.113, 0.671, 0.0), (7.118, 1.85, 1.924), 3706, 0.167)
    for shift in (-5.191, -3.537, -2.431):
        a.revolve(
            stripe,
            (shift, 0.617, 0.0),
            [(-0.389, 1.73), (0.0, 1.932), (0.39, 1.73)],
            X,
            23,
        )
    # The curled digits lie across the approach sightline. Pink toe pads
    # turn towards the cars while the paw is raised.
    fuzzy(a, sock, (-9.092, 0.116, 0.0), (2.856, 1.756, 2.052), 2866, 0.131)
    for i, (x, z) in enumerate(
        [(-11.47, 0.677), (-10.607, 1.816), (-9.241, 2.16), (-7.922, 1.779)]
    ):
        size = 1.0 - 0.083 * abs(i - 1.29)
        fuzzy(
            a,
            sock,
            (x, -0.215, z),
            np.array([0.994, 1.391, 0.989]) * size,
            1058,
            0.123,
            rot_y(0.22 * i),
            seed=11 + i,
        )
        a.ball(
            pawpad,
            (x - 0.032, -0.76, z + 0.792 * size),
            np.array([0.549, 0.537, 0.243]) * size,
            16,
            10,
        )
    a.ball(pawpad, (-9.17, -1.507, 0.635), (1.457, 0.47, 1.186))
    return a


if __name__ == "__main__":
    save(paw(), "moving", "paw")
    a = Assembly("Snoozing kitten")
    w = WAYS[0]
    part(a, kitten, w.point(w.cat, 4.0), w.frame(w.cat, 4.0))
    save(a, "places", "marmalade")
    a = Assembly("Teddy")
    part(a, teddy, (19.087, 0.0, -46.41), rot_y(-0.449) * 0.85)
    save(a, "places", "teddy")
