"""A much-handled spectator. Y up. Facing the start line along local +Z."""

from coat import *

thread = sw("Teddy thread", 0x502618, 0.77)
silk = sw("A strand of dark floss", 0x462116, 0.51)
peanut = sw("Warm stitches", 0x764220, 0.69)
ecru = sw("Blanket stitch", 0xE2B983, 0.75)
glass = sw("Glass bead", 0x241914, 0.126, 0.31)
rim = sw("Amber edge", 0x633417, 0.221, 0.28)
gleam = sw("Sash in a button eye", 0xFFF9E8, 0.091, 0.03, light=0.8)
end = sw("Knotted wool", 0xAB1711, 0.94)


def sew(a, m, path, r, spacing=0.11):
    for i in range(len(path) - 1):
        a.bar(m, path[i], path[i + 1] * (1.0 - spacing) + path[i] * spacing, r, 7)


def pad(a, t):
    # A blanket stitch goes right around the flattened suede.
    centre = np.array([t * 6.456, 4.118 + 0.137 * t, 10.48 + 0.38 * t])
    size = np.array([3.38, 3.636, 1.719])
    b = rot_y(-t * 0.179)
    coat(a, suede, centre, size, 678, 0.106, b, step_seed(t), smooth=True)

    def surface(x, y, offset):
        z = size[2] * np.sqrt(1.0 - (x / size[0]) ** 2 - (y / size[1]) ** 2)
        return np.stack((x, y, z + offset), axis=-1) @ b + centre

    arc = np.linspace(0, tau, 71)
    u = 2.713 * np.cos(arc)
    v = 2.945 * np.sin(arc)
    line(a, peanut, surface(1.025 * u, 1.025 * v, 0.004), 0.044, 6)
    sew(a, ecru, surface(u, v, 0.039), 0.037, 0.27)
    for i in range(0, 70, 2):
        a.bar(
            ecru,
            surface(u[i] * 1.026, v[i] * 1.026, 0.018),
            surface(u[i] * 0.942, v[i] * 0.942, 0.016),
            0.029,
            6,
        )
    if t < 0:
        return
    # A parent's repair, slightly wonky at the point. Follow the actual pad
    # through the stitch holes. There is no flat decal suspended in front.
    p = np.linspace(0.0, tau, 67)[:-1] + 0.016
    x = 0.088 * np.sin(p) * (5.85 + 10.15 * np.sin(p) ** 2)
    y = (
        0.092 * (13 * np.cos(p) - 5 * np.cos(2 * p) - 2 * np.cos(3 * p) - np.cos(4 * p))
        + 0.19
        + 0.22 * x
    )
    v = np.linspace(0.067, 1.0, 9)[:, None]
    x = np.r_[x, x[0]]
    y = np.r_[y, y[0]]

    def front(r):
        return surface(x * r, y * r, 0.087 - 0.054 * r**3)

    q = front(v)
    # From the notch clockwise towards the tip. Use outward-facing normals.
    a.grid(
        scarf_patch, q, np.stack((0.5 + x * v * 0.225, 0.5 - y * v * 0.225), axis=-1)
    )
    top = front(0.067)
    point = np.vstack((surface(0.0, 0.0, 0.087), top))
    ids = np.arange(1, len(point) - 1)
    a.mesh(
        scarf_patch,
        point,
        np.broadcast_to(Z @ b, point.shape),
        np.vstack(
            (
                [0.5, 0.5],
                np.stack((0.5 + 0.067 * x * 0.225, 0.5 - 0.067 * y * 0.225), -1),
            )
        ),
        np.c_[ids * 0, ids + 1, ids],
    )
    line(a, end, q[-1], 0.047, 6)
    for i in range(0, len(p), 2):
        a.bar(ecru, front(1.05)[i], front(0.894)[i + 1], 0.046 if i % 7 else 0.055, 6)


def step_seed(t):
    return 17 if t > 0 else 21


def face(a):
    coat(a, honey, [0.0, 0.0, 0.0], (8.145, 7.535, 6.937), 13200, 0.284, seed=11)
    for t in (1, -1):
        # The left ear was used as a handle.
        ear = [t * 6.043, 4.516 + 0.37 * t, -0.34]
        b = rot_y(-t * 0.163) @ rot_z(t * 0.341)
        coat(a, honey, ear, (3.422, 3.56, 2.156), 1637, 0.29, b, step_seed(t))
        centre = np.array(ear) + 1.469 * b[2]
        coat(a, ear_pad, centre, (2.25, 2.379, 0.966), 390, 0.102, b, 36, smooth=True)
        arc = np.linspace(0.0, tau, 44)
        seam = np.c_[
            2.128 * np.cos(arc), 2.235 * np.sin(arc), 0.316 + 0.012 * np.sin(arc)
        ]
        sew(a, peanut, seam @ b + centre, 0.046, 0.16)
    # Give the muzzle a separate, shorter pile. The dark floss is pressed
    # into the cloth across its whole length, including the ends of the smile.
    snout = np.array([0.0, -1.51, 5.935])
    size = (3.964, 2.997, 2.602)
    coat(a, belly, snout, size, 3061, 0.167, smooth=True)

    def mouth(x, y):
        return snout + np.stack(
            [
                x,
                y,
                size[2] * np.sqrt(1.0 - (x / size[0]) ** 2 - (y / size[1]) ** 2)
                + 0.066,
            ],
            -1,
        )

    for t in (1, -1):
        eye = np.array([t * 3.49, 0.803, 6.245])
        b = rot_y(-t * 0.322)
        # Recessed rim and the pieced reflection of a white sash in each bead.
        a.ball(peanut, eye - 0.224 * b[2], (0.782, 0.743, 0.546), 32, 18)
        a.ball(rim, eye, (0.691, 0.709, 0.649), 32, 18)
        a.ball(glass, eye + 0.09 * b[2], (0.665, 0.683, 0.662), 36, 23)
        for dx in [-0.065, 0.063]:
            q = eye + np.array([-0.243 + dx, 0.215, 0.64 + dx * 0.33]) @ b
            a.ball(gleam, q, (0.052, 0.128, 0.045), 12, 8)
        a.ball(
            gleam, eye + np.array([0.274, -0.32, 0.594]) @ b, (0.045, 0.04, 0.03), 10, 6
        )
        u = np.linspace(0.0, 1.0, 18)
        x = 2.037 * u * t
        y = -0.614 - 0.593 * np.sin(u * pi * 0.925) + 0.334 * u * u + 0.035 * t * u
        line(a, thread, mouth(x, y), 0.092, 8)
        a.ball(thread, mouth(x[-1], y[-1]), (0.134, 0.116, 0.093), 14, 8)
    y = np.linspace(0.44, -0.632, 11)
    line(a, thread, mouth(y * 0.0, y), 0.115, 8)
    # Satin stitch wrapping a soft triangular nose.
    s = np.linspace(-pi / 2, pi / 2, 32)
    nose = np.array([0.0, -0.819, 8.209])
    for i, u in enumerate(np.linspace(-0.98, 0.98, 53)):
        extent = np.sqrt(1.0 - u * u)
        y = 0.96 * extent * np.sin(s)
        x = (1.433 + 0.523 * y) * u
        z = 0.781 * extent * np.cos(s) + 0.05
        q = np.stack((x, y, z), -1) + nose
        line(a, thread if i % 5 else silk, q, 0.063, 7)
    a.ball(thread, nose, (1.169, 0.883, 0.741), 32, 22)


def muffler(a):
    # An irregular rolled top and bottom, a wider fold bunched under one ear.
    t, y = np.meshgrid(np.linspace(-pi, pi, 144), np.linspace(-pi, pi, 42))
    lift = 0.265 * np.sin(2 * t + 0.45) + 0.436 * np.sin(t)
    h = 13.677 + lift + 1.481 * np.sin(y)
    r = (
        6.993
        + 0.727 * np.cos(y)
        + 0.134 * np.cos(3.41 * np.sin(y) + 0.555 * np.sin(t * 3.0))
        + 0.16 * np.cos(3.0 * t)
    )
    q = np.stack((r * np.sin(t), h, 0.838 * r * np.cos(t)), axis=-1)
    a.grid(scarf, q, np.stack((t / tau * 10.0, -0.392 * y), axis=-1))
    knot = np.array([-4.357, 13.288, 5.247])
    coat(a, scarf, knot, (1.844, 1.517, 1.42), 326, 0.131, rot_z(0.4))
    rng = np.random.default_rng(726)
    for i in range(2):
        # Twisted wool tails settle over the curved belly. Closed section
        # and a turned hem give them a thickness when read from the side.
        t, h = np.meshgrid(np.linspace(-pi, pi, 49), np.linspace(0.0, 1.0, 45))
        u = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.45
        thick = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.61
        x = -4.401 + (-1.273 if i else 2.688) * h + u * 1.162 + 0.332 * np.sin(h * 3.2)
        y = (
            13.492
            - h * (5.835 - 0.874 * i)
            + u * (-0.227 if i else -0.322) * h
            + 0.137 * np.sin(u * 3.0) * h
        )
        z = (
            5.352
            + 0.432 * thick
            + 0.91 * np.sin(h * 2.236)
            + 1.348 * h
            - 0.118 * u**2
            + 0.181 * np.sin(u * 4.137 + h * 6.0)
            - 0.478 * i
        )
        points = np.stack((x, y, z), -1)
        uv = np.stack((t * 0.241, h * 1.29), -1)
        band = np.zeros((len(h) - 1, len(t[0]) - 1), bool)
        band[[33, 35, 36]] = True
        a.grid(stripe_yarn, points, uv, flip=True, cells=band)
        a.grid(scarf, points, uv, flip=True, cells=~band)
        for j in np.linspace(-1.0, 1.0, 14):
            # Two joined strings curl slightly apart toward each loose end.
            indx = np.argmin(abs(t[-1] - np.arcsin(j)))
            point = points[-1, indx].copy()
            point[2] -= 0.154
            delta = np.array(
                [
                    (-0.338 if i else 0.527) + rng.uniform(-0.13, 0.14),
                    -rng.uniform(0.636, 0.974),
                    rng.uniform(-0.24, 0.148),
                ]
            )
            for ang in [0.0, pi]:
                v = np.linspace(0.0, 1.0, 12)
                strand = (
                    point
                    + v[:, None] * delta
                    + np.c_[np.sin(v * 8.0 + ang), v * 0.0, np.cos(v * 8.0 + ang)]
                    * 0.051
                )
                line(a, scarf, strand, 0.053, 5)
        # Join the front and back edges at equal widths. A single fan has
        # inverted triangles at the concave dip in the hem.
        for row in [0, -1]:
            # The two faces meet at the side seams. Retain the yarn's
            # weave across the thickness instead of pinching it to a dot.
            ids = np.stack((np.arange(12, 37), np.arange(12, -13, -1) % 48))
            p = points[row, ids]
            uv = np.stack((u[row, ids] * 0.321, thick[row, ids] * 0.153), -1)
            a.grid(scarf, p, uv, np.broadcast_to(Y, p.shape), flip=bool(row))


def teddy(a):
    coat(a, honey, (0, 10.15, 0), (7.22, 8.961, 5.69), 4950, 0.37)
    coat(a, belly, (0, 9.33, 2.775), (5.2, 6.17, 3.51), 1750, 0.229)
    for t in (-1, 1):
        # Sit with the body weight on the heel. One arm rests a little
        # higher on the raised knee. The feet sink into the boards.
        coat(
            a,
            honey,
            (t * 7.277, 10.601 + 0.538 * t, 1.926),
            (2.646, 6.164, 2.889),
            3210,
            0.312,
            rot_x(-0.49 + 0.081 * t) @ rot_z(0.267 * t),
            step_seed(t),
        )
        coat(
            a,
            honey,
            (t * 5.775, 4.169, 5.764 + 0.393 * t),
            (4.085, 4.744, 6.127),
            3410,
            0.289,
            rot_x(0.146) @ rot_y(t * 0.217),
            step_seed(-t),
            press=True,
        )
        pad(a, t)
    part(a, face, (-0.35, 20.864, 0.47), rot_x(0.232) @ rot_z(-0.124) @ rot_y(-0.026))
    muffler(a)
