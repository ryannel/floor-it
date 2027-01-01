"""Chomp, a tin tyrannosaur pulling double duty as a monster truck."""

from rival_press import *
from dataclasses import replace
from io import BytesIO


def scales():
    # A two-colour screen print over the worn die-cast swatch. Leave metal
    # bright in the chips, even where the spots cross a panel corner.
    col = np.array(Image.open(BytesIO(dino.diffuse)).convert("RGB")).astype(float)
    rows, cols = col.shape[:2]
    gen = np.random.default_rng(692)
    y, x = (np.indices((rows, cols)) + 0.5) / np.array([rows, cols])[:, None, None]
    distance = np.zeros_like(x) + 10.0
    for i in range(6):
        for j in range(5):
            p = (x - (i + gen.uniform(0.16, 0.88)) / 6 + 0.5) % 1 - 0.5
            q = (y - (j + gen.uniform(0.19, 0.81)) / 5 + 0.5) % 1 - 0.5
            f = gen.uniform(0.31, 1.0)
            distance = np.minimum(
                distance, (p / 0.071) ** 2 + (q / 0.062) ** 2 + (1.0 - f)
            )
    shape = (
        distance + 0.19 * np.sin(x * 31 * pi * 2 + y * 6.0) + 0.22 * np.cos(y * 53 * pi)
    )
    opacity = np.clip((1.0 - shape) * 10.0, 0.0, 1.0) * np.clip(
        (col[:, :, 1] - col[:, :, 2]) / 58.0, 0.0, 1.0
    )
    pattern = col * (1.0 - opacity[:, :, None] * [0.784, 0.497, 0.113])
    return replace(dino, diffuse=encode(np.clip(pattern, 0, 255).astype(np.uint8)))


hide = scales()
tooth = sw("Fossil ivory", 0xFFE0A6, 0.264, 0.14)
gum = sw("Gum line", 0x54211A, 0.434, 0.158)
spine = worn("Pumpkin", "shop", 0, 0xF74A04, 0.271)
honey = sw("Topaz", 0xFFAB0D, 0.229, 0.257, 0.131)


def horn(a, c, axis, length, width, mat=tooth):
    turn(
        a,
        mat,
        c,
        [
            (0, width),
            (0.32 * length, 0.928 * width),
            (0.762 * length, 0.589 * width),
            (length, 0.096 * width),
            (1.01 * length, 0.0),
        ],
        unit(axis),
        8,
    )


def jaw(a):
    pivot = [0.0, 1.13, -0.769]
    j = a.leaf("jaw", "Dinosaur jaw", pivot, -X, np.deg2rad(10.0))
    # Mandible. The moving half ends before the kingpin. Stagger the
    # lower fangs relative to the upper to allow a complete bite.
    loft(
        j,
        hide,
        [
            (-1.492, 0.084, 0.945, 0.998),
            (-1.441, 0.253, 0.872, 1.053),
            (-1.337, 0.334, 0.877, 1.058),
            (-1.212, 0.359, 0.92, 1.061),
            (-1.05, 0.378, 1.0, 1.089),
            (-0.903, 0.381, 1.03, 1.137),
            (-0.784, 0.33, 1.046, 1.207),
            (-0.735, 0.223, 1.076, 1.196),
        ],
        power=2.8,
        sides=20,
        repeat=(0.966, 0.634),
    )
    loft(
        j,
        gum,
        [
            (-1.442, 0.159, 1.02, 1.061),
            (-1.319, 0.277, 1.012, 1.081),
            (-1.043, 0.324, 1.039, 1.106),
            (-0.821, 0.27, 1.082, 1.157),
        ],
        sides=14,
    )
    oval(j, ruby, [0.0, 1.081, -1.192], (0.141, 0.026, 0.148))
    for x in (-0.196, -0.066, 0.066, 0.196):
        horn(
            j,
            (x, 1.027, -1.389 + abs(x) * 0.318),
            Y + X * x * 0.26 - Z * 0.104,
            0.122,
            0.058,
        )
    for s in (-1, 1):
        for t in range(3):
            horn(
                j,
                [s * (0.248 + 0.032 * t), 1.028 + t * 0.031, -1.216 + 0.126 * t],
                Y + X * 0.161 * s - Z * 0.066,
                0.104,
                0.0495,
            )
        stud(j, gold, [s * 0.328, 1.124, -0.792], s * X, 0.041, 0.039, 8)


def snout(a, model):
    loft(
        a,
        hide,
        [
            (-1.561, 0.079, 1.347, 1.415),
            (-1.518, 0.221, 1.31, 1.528),
            (-1.434, 0.324, 1.291, 1.583),
            (-1.337, 0.402, 1.288, 1.624),
            (-1.172, 0.444, 1.314, 1.662),
            (-0.932, 0.483, 1.353, 1.67),
            (-0.784, 0.476, 1.311, 1.646),
            (-0.639, 0.456, 1.267, 1.616),
            (-0.537, 0.403, 1.324, 1.587),
        ],
        power=2.67,
        sides=23,
        repeat=(1.661, 0.813),
    )
    loft(
        a,
        gum,
        [
            (-1.495, 0.146, 1.309, 1.374),
            (-1.281, 0.352, 1.295, 1.349),
            (-0.934, 0.414, 1.33, 1.378),
            (-0.733, 0.322, 1.277, 1.386),
        ],
        sides=14,
    )
    for i, x in enumerate(np.linspace(-0.274, 0.274, 5)):
        horn(
            a,
            [x, 1.323, -1.477 + abs(x) * 0.36],
            -Y - Z * 0.067 + X * x * 0.163,
            0.146 if i % 2 else 0.158,
            0.062,
        )
    for s in (-1, 1):
        for j in range(4):
            horn(
                a,
                [s * (0.352 + 0.008 * j), 1.35 + 0.003 * j, -1.286 + j * 0.124],
                -Y - X * 0.095 * s - Z * 0.126,
                0.124 - 0.008 * j,
                0.055,
            )
        # Recessed nostrils with a rolled upper lip.
        p = np.array([s * 0.141, 1.511, -1.529])
        v = unit(np.array([s * 0.246, 0.536, -1]))
        turn(
            a,
            hide,
            p,
            [(-0.021, 0.067), (0.012, 0.067), (0.026, 0.054), (0.016, 0.039)],
            v,
            9,
        )
        stud(a, base, p, v, 0.046, 0.017, 9)
        # The round amber headlamps are the eyes. Retain the fluted
        # transparent centre on the circuit, with a topaz bezel.
        eye = np.array([model.head[0] * s, *model.head[1:]])
        angle = unit([s * 0.741, 0.071, -0.751])
        turn(
            a, hide, eye, [(-0.167, 0.137), (-0.056, 0.162), (0.005, 0.129)], angle, 14
        )
        turn(
            a, brass, eye, [(-0.022, 0.127), (0.012, 0.118), (0.022, 0.103)], angle, 14
        )
        turn(a, honey, eye, [(0.018, 0.113), (0.037, 0.099), (0.058, 0.071)], angle, 14)
        turn(a, clear, eye, [(0.051, 0.077), (0.082, 0.043), (0.088, 0.0)], angle, 14)
    jaw(a)


def claws(a, s):
    t = np.array(
        [
            [0.33, 1.275, -0.168],
            [0.599, 1.237, -0.201],
            [0.683, 1.202, -0.243],
            [0.668, 1.311, -0.382],
            [0.601, 1.353, -0.494],
        ]
    )
    t[:, 0] *= s
    tube(a, dino, t, 0.077, 9)
    for j in (-1, 1):
        p = t[-1] + Y * j * 0.052 + X * s * j * 0.008
        oval(a, dino, p, (0.082, 0.074, 0.096), rot_x(-j * 0.436), 9, 4)
        horn(a, p - 0.058 * Z, [s * 0.219, -0.431, -1], 0.13, 0.052)


def tail(a):
    loft(
        a,
        hide,
        [
            (-0.036, 0.382, 0.997, 1.549),
            (0.098, 0.493, 1.04, 1.607),
            (0.28, 0.531, 1.134, 1.596),
            (0.487, 0.557, 1.181, 1.536),
            (0.647, 0.505, 1.169, 1.466),
            (0.856, 0.392, 1.103, 1.376),
            (1.004, 0.289, 1.116, 1.348),
            (1.172, 0.229, 1.159, 1.364),
            (1.341, 0.158, 1.235, 1.415),
            (1.482, 0.108, 1.369, 1.517),
            (1.55, 0.064, 1.459, 1.539),
            (1.577, 0.028, 1.498, 1.528),
        ],
        sides=21,
        repeat=(1.696, 1.106),
    )
    for i, (z, y, h) in enumerate(
        [
            (0.164, 1.576, 0.358),
            (0.49, 1.486, 0.331),
            (0.791, 1.347, 0.263),
            (1.042, 1.309, 0.191),
            (1.239, 1.339, 0.156),
            (1.416, 1.426, 0.125),
        ]
    ):
        # A soft triangular spine with swept tip and a mould line.
        r = 0.733 * h
        ribs = []
        for t, x, w in [
            (-0.077, 0.0, 0.76),
            (0.11, 0.048, 0.813),
            (0.39, 0.159, 0.601),
            (0.727, 0.516, 0.507),
            (0.927, 0.736, 0.289),
            (1.0, 0.839, 0.081),
        ]:
            ribs.append(
                ring(
                    [0, y + h * t, z + x * r],
                    X,
                    -Z,
                    w * r,
                    1.886 * w * r,
                    r * w * 0.48,
                    2,
                )
            )
        skin(a, spine, ribs)
        fan(a, spine, ribs[-1], np.mean(ribs[-1][:-1], axis=0), Y)
        tube(a, clementine, np.asarray(ribs)[:, 3], 0.005, 4)
    for s in (-1, 1):
        # Rear eyebrows keep the two brake lamps clear of the swept tail.
        p = np.array([s * 0.207, 1.111, 1.041])
        stud(a, gun, p - Z * 0.117, Z, 0.083, 0.113, 10)
        lamp(a, p, Z, 0.072, scarlet, 10)
        # Arch over each long-travel rear wheel.
        theta = np.linspace(0.037, pi - 0.041, 19)
        section = []
        for x, r in [
            (0.317, 0.573),
            (0.443, 0.673),
            (0.549, 0.688),
            (0.604, 0.657),
            (0.609, 0.551),
            (0.372, 0.543),
        ]:
            section.append(
                np.c_[
                    np.full(len(theta), s * x),
                    0.533 + r * np.sin(theta) ** 0.706,
                    0.559 - 0.502 * np.cos(theta),
                ]
            )
        q = np.array(section)
        hi = q[:, :, 1]
        q[:, :, 1] = 0.988 + 0.512 * (hi - 0.533) + 0.148 * (hi - 0.533) ** 2
        # Round the rolled edge at the arch feet, as on pressed tin.
        skin(a, dino, q[:3], s < 0)
        skin(a, hide, q[2:5], s < 0)
        q[5, :, 1] -= 0.024
        skin(a, base, q[4:], s < 0)
        centre = q[5].copy()
        centre[:, 0] = s * 0.28
        centre[:, 1] = 0.974
        skin(a, hide, [centre, q[5]], s > 0)
        for ii in [0, -1]:
            end = q[:, ii]
            fan(
                a,
                dino,
                end[:: 1 if (s == 1) == (ii == 0) else -1],
                end.mean(axis=0),
                Z * (-1 if ii == 0 else 1),
            )
        block(a, slate, (0.248 * s, 1.017, 0.541), (0.116, 0.206, 0.868), 0.048)
        stud(a, gun, [s * 0.207, 1.124, 0.907], Z, 0.094, 0.084, 11)
    return a


def cab(a, model):
    # Short stamped cab over the motor. Climb in from the top as on
    # a tin friction toy. The four lower panes stay with their pillars.
    press(
        a,
        hide,
        [
            (-0.728, 1.368, 0.37, 0.135, 0.124),
            (-0.694, 1.319, 0.426, 0.25, 0.135),
            (-0.631, 1.306, 0.454, 0.286, 0.101),
            (-0.477, 1.281, 0.482, 0.321, 0.101),
            (-0.202, 1.282, 0.489, 0.31, 0.123),
            (0.009, 1.309, 0.449, 0.274, 0.087),
            (0.061, 1.326, 0.391, 0.229, 0.072),
        ],
        n=3,
    )
    # A recessed driver's seat, dials and Bakelite wheel.
    seat(a, [0.0, 1.596, -0.182], 0.369, 0.231, 0.209, leather, mustard, False)
    gauges(a, model, 0.637, 0.155, -0.008)

    def base(u):
        return np.array([u * 0.403, 1.589, -0.624])

    def roof(u):
        return np.array([u * 0.336, 1.882, -0.492])

    front_seal(a, dino, base, roof, True)
    front_glass(
        a,
        hide,
        [
            [-0.399, 1.564, -0.031],
            [0.399, 1.564, -0.031],
            [0.334, 1.882, -0.102],
            [-0.334, 1.882, -0.102],
        ],
        Z,
        0.032,
        0.039,
    )
    for s in (-1, 1):
        panel = np.array(
            [
                [[s * 0.444, 1.563, -0.594], [s * 0.431, 1.564, -0.047]],
                [[s * 0.362, 1.881, -0.468], [s * 0.357, 1.881, -0.123]],
            ]
        )
        pane_side(a, dino, s, *panel, 0.025, 0.024)
        skin(a, dino, [[base(s), panel[0, 0]], [roof(s), panel[1, 0]]], s > 0)
        skin(
            a,
            dino,
            [
                [panel[0, 1], [s * 0.399, 1.564, -0.031]],
                [panel[1, 1], [s * 0.334, 1.882, -0.102]],
            ],
            s > 0,
        )
        tube(
            a,
            dino,
            [
                [s * 0.445, 1.561, -0.627],
                [s * 0.442, 1.571, -0.323],
                [s * 0.42, 1.565, 0.007],
            ],
            0.034,
            6,
        )
    lid = a.leaf("hatch", "Cab roof", [0.0, 1.896, -0.531], -X, np.deg2rad(66.0))
    cap(
        lid,
        hide,
        [
            (1.894, -0.296, 0.381, 0.22, 0.053),
            (1.916, -0.296, 0.388, 0.224, 0.069),
            (1.954, -0.296, 0.357, 0.199, 0.078),
            (1.969, -0.296, 0.321, 0.157, 0.081),
        ],
        n=2,
    )
    outline(a, rim_black, [0, 1.884, -0.296], X, -Z, 0.712, 0.393, 0.043, 0.009)
    for s in (-1, 1):
        pin(a, [s * 0.173, 1.896, -0.531], X, 0.008, 0.101)


def chomp(model):
    a = die(model)
    subframe(a, model, 0.178, 0.081)
    for s in (-1, 1):
        block(a, base, (s * 0.201, 0.798, -0.082), (0.12, 0.217, 1.787), 0.044)
        block(a, iron, (s * 0.225, 0.913, 0.004), (0.136, 0.117, 1.644))
        for z in [model.d.f, model.d.b]:
            block(a, gun, (s * 0.176, 0.917, z + 0.154), (0.151, 0.171, 0.171))
            stud(a, chrome, [s * 0.262, 0.805, z * 0.411], s * X, 0.041, 0.016, 8)
    for z in [model.d.f, model.d.b]:
        oval(a, gun, [0, 0.467, z], (0.164, 0.169, 0.151), n=10, t=5)
        block(a, slate, (0, 0.748, z), (0.273, 0.392, 0.261))
    a.bar(gun, (0, 0.456, model.d.f), (0, 0.456, model.d.b), 0.057, 8)
    for z, side in [(model.d.f, -1), (model.d.b, 1)]:
        c = np.array([0.0, 0.528, z + side * 0.126])
        badge(a, iron, c, X * side, Y, 0.206, 0.191, 0.047, 0.021)
        badge(a, gun, c + Z * side * 0.021, X * side, Y, 0.145, 0.132, 0.029, 0.009)
        for s in (-1, 1):
            for d0 in (-1, 1):
                stud(
                    a,
                    brass,
                    c + [s * 0.077, d0 * 0.069, side * 0.022],
                    side * Z,
                    0.011,
                    0.008,
                    6,
                )
            a.bar(
                iron,
                (s * 0.143, 0.582, z),
                (s * 0.261, 0.668, z - side * 0.346),
                0.051,
                7,
            )
            a.bar(slate, (s * 0.2, 0.489, z), (s * 0.243, 0.734, z), 0.037, 7)
            stud(a, gunlight, [s * 0.207, 0.489, z], s * X, 0.038, 0.019, 7)
    snout(a, model)
    cab(a, model)
    for s in (-1, 1):
        claws(a, s)
    return tail(a)
