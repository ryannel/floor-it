"""Scoops. A delivery body with a street counter, bronze bell and wafer cone."""

from rival_press import *


# Two independent inboard rear hinges. A separate aperture for each light,
# cut in its own metal half of the back doors.
def rear(a, model):
    for s in (-1, 1):
        p = (s * 0.4465, 0.987, 1.2475)
        b = a.leaf(
            "back_" + side_key(s), "Rear " + side_key(s), p, Y * s, np.deg2rad(86)
        )
        q = np.array(
            [[[s * x, y, 1.252] for x in (0.006, 0.443)] for y in (0.373, 0.891, 1.008)]
        )
        if s < 0:
            q = q[:, ::-1]
        skin(b, vanilla, q[:2])
        skin(b, strawberry, q[1:])
        jamb(b, vanilla, q, Z)
        bottom = q[-1]
        top = bottom + Y * 0.481
        front_glass(
            b, strawberry, [bottom[0], bottom[1], top[1], top[0]], Z, 0.044, 0.036, 0.03
        )
        block(b, chrome, [s * 0.119, 0.817, 1.279], (0.155, 0.024, 0.054), 0.013)
        button(b, gunlight, [s * 0.063, 0.792, 1.254], Z, 0.016, 0.026, 8)
        block(b.inside, caramel, [s * 0.21, 0.713, 1.217], (0.259, 0.033, 0.03))
        for y in (0.514, 1.376):
            inset_hinge(a, b, (y - p[1]) * s, -s * X * 0.009, radius=0.002)
        # Fold the jamb around the opening. The centre has no fixed mullion.
        q = np.array(
            [
                [
                    [s * x, y, z]
                    for x, z in [
                        (0.452, 1.219),
                        (0.452, 1.254),
                        (0.532, 1.254),
                        (0.598, 1.233),
                        (0.644, 1.172),
                        (0.65, 1.098),
                    ]
                ]
                for y in (0.318, 0.891, 0.932, 1.496)
            ]
        )
        q[-1, 2:, 0] -= s * np.arange(4) * 0.018
        q[-1, 1:, 2] -= np.linspace(0.0, 0.069, 5)
        skin(a, vanilla, q[:2], s < 0)
        skin(a, strawberry, q[1:], s < 0)
        c = np.array([model.stop[0] * s, model.stop[1], 1.247])
        stud(a, vanilla, c - Z * 0.068, Z, 0.091, 0.068, 11)
        lamp(a, c, Z, 0.074, scarlet, 10)
    block(a, vanilla, (0, 0.316, 1.189), (1.091, 0.092, 0.125), 0.023)
    a.box(soot,[0,.373,1.196],[.893,.048,.036])
    block(a, strawberry, (0, 1.537, 1.199), (0.984, 0.059, 0.127))
    a.box(rim_black, (0, 0.348, 1.122), (0.69, 0.024, 0.185))
    for z in (-1.303, 1.302):
        pressed_bumper(a, 1.384, 0.288, z, 0.152)
        for s in (-1, 1):
            stud(
                a,
                gunlight,
                (s * 0.491, 0.287, z + 0.066 * sign(z)),
                Z * sign(z),
                0.016,
                0.009,
                7,
            )
            block(
                a,
                chrome,
                (s * 0.269, 0.29, z + 0.053 * sign(z)),
                (0.055, 0.144, 0.069),
                0.02,
            )


def taffy(a):
    # A waffle cone in a saddle. Helices follow the taper, so both diagonals
    # stand proud at the rim and meet at the point.
    toe = np.array([0, 1.777, -0.174])
    axis = unit(0.398 * Y + Z)
    tangent = np.cross(axis, X)
    turn(
        a,
        mustard,
        toe,
        [(0, 0.0), (0.022, 0.061), (0.431, 0.204), (0.473, 0.211), (0.49, 0.0)],
        axis,
        16,
    )
    for s in (-1, 1):
        for i in range(8):
            t = np.linspace(0.029, 0.431, 6)
            az = i * tau / 8 + s * (2.61 * t)
            q = (
                toe
                + t[:, None] * axis
                + (0.054 + t[:, None] * 0.334)
                * (np.sin(az)[:, None] * X + np.cos(az)[:, None] * tangent)
            )
            tube(a, carton, q, 0.009, 4)
    turn(
        a,
        carton,
        toe,
        [(0.42, 0.2), (0.427, 0.226), (0.456, 0.23), (0.471, 0.209)],
        axis,
        16,
    )
    # The curled twist is one continuous surface, from the wafer rim
    # to the peak. Split the material cells along its two spiral valleys.
    foot = toe + 0.446 * axis
    tip = unit(Y * 0.715 + Z * 0.699)
    lat = np.cross(tip, X)
    t = np.linspace(0, 1, 39)
    f = PchipInterpolator(
        [0, 0.058, 0.19, 0.32, 0.56, 0.67, 0.79, 0.911, 0.982, 1],
        [0.199, 0.263, 0.276, 0.259, 0.211, 0.174, 0.104, 0.05, 0.021, 0.002],
    )
    theta = np.linspace(0, tau, 22 + 1)
    q = []
    for u in t:
        centre = foot + tip * (0.565 * u) - Z * (0.224 * u**4.26) + Y * (0.013 * u)
        a0 = theta + 4.98 + 7.86 * u
        d = f(u) * (0.98 - 0.118 * np.cos(2.0 * theta) - 0.032 * np.cos(4.0 * theta))
        q.append(
            centre
            + d[:, None] * (np.cos(a0)[:, None] * X + np.sin(a0)[:, None] * lat)
            + Y * 0.067 * u**7
        )
    mask = np.tile((np.arange(22) < 11)[None], (len(t) - 1, 1))
    cream = sw("Clotted cream", 0xFFE6BC, 0.267, 0.145)
    pink = sw("Raspberry", 0xF6676B, 0.202, 0.16)
    a.grid(cream, q, cells=mask)
    a.grid(pink, q, cells=~mask)
    fan(a, cream, q[0][::-1], foot, -tip)
    fan(a, pink, q[-1], q[-1].mean(axis=0), tip)
    for z in (-0.169, 0.554):
        for s in (-1, 1):
            block(a, iron, (s * 0.289, 1.717, z), (0.078, 0.062, 0.141), 0.019)
            stud(a, chrome, (s * 0.289, 1.742, z), Y, 0.024, 0.016, 9)
        tube(
            a,
            gold,
            [
                [-0.287, 1.755, z],
                [-0.194, 1.781, z],
                [0, 1.754 if z < 0 else 1.91, z],
                [0.194, 1.781, z],
                [0.287, 1.755, z],
            ],
            0.023,
            7,
        )


def sales(a):
    # A striped, scalloped awning over the serving hatch on the pavement side.
    for j in range(7):
        c = vanilla if j % 2 == 0 else strawberry
        z = -0.078 + 0.16 * j
        p = rot_z(0.326)
        block(a, c, (-0.749, 1.497, z), (0.355, 0.037, 0.161), 0.013, p)
        q = np.array(
            [
                [-0.916, 1.449 - 0.076 * sin(v), z + 0.08 * cos(v)]
                for v in np.linspace(0, pi, 9)
            ]
        )
        for s in (-1, 1):
            fan(a, c, q[::s] + X * 0.011 * s, [-0.916 + s * 0.011, 1.433, z], s * X)
        skin(a, c, [q + X * 0.011, q - X * 0.011])
    for z in (-0.123, 0.915):
        tube(a, brass, [(-0.61, 1.273, z), (-0.847, 1.455, z)], 0.011, 6)
    block(a, walnut, (-0.581, 0.937, 0.397), (0.363, 0.043, 1.147), 0.023)
    a.box(mustard, (-0.757, 0.938, 0.399), (0.019, 0.046, 1.154))
    # A pivot in the bell crown. Steering and kerbs can ring it.
    pivot = (-0.774, 1.294, -0.142)
    tube(
        a,
        gold,
        [
            (-0.593, 1.291, -0.202),
            (-0.642, 1.357, -0.201),
            (-0.741, 1.341, -0.152),
            np.asarray(pivot) + Y * 0.023,
        ],
        0.016,
        6,
    )
    b = a.leaf("bell", "Service bell", pivot + Y * 0.008, -X, 0.42)
    stud(b, brass, pivot, Y, 0.014, 0.0015, 8)
    inset_hinge(a, b, 0, -Y * 0.011, Y * 0.022, radius=0.003, half=0.005, live=True)
    turn(
        b,
        gold,
        pivot,
        [
            (0., 0.012),
            (-0.008, 0.021),
            (-0.014, 0.028),
            (0.009, 0.049),
            (0.058, 0.059),
            (0.127, 0.079),
            (0.146, 0.109),
            (0.161, 0.108),
            (0.164, 0.084),
            (0.084, 0.045),
            (0.021, 0.012),
        ],
        -Y,
        15,
    )
    stud(b, brass, pivot, -Y, 0.014, 0.169, 8)
    oval(b, gold, np.array(pivot) - Y * 0.167, (0.037, 0.036, 0.037), n=9, t=5)
    # Pots inside the hatch. Chrome tap and polished brass till.
    block(a, porcelain, (-0.414, 0.81, 0.352), (0.307, 0.228, 0.956))
    for j, m in enumerate([strawberry, vanilla, caramel]):
        t = (-0.407, 0.932, 0.13 + 0.213 * j)
        stud(a, chrome, t, Y, 0.096, 0.014, 10)
        stud(a, m, np.array(t) + Y * 0.014, Y, 0.078, 0.01, 10)
    # The shelves sit on the back of the refrigerator. Its feet stand
    # on the raised liner over the rear wheels and the centre floor.
    block(a, caramel, (0.457, 0.969, 0.473), (0.15, 0.52, 1.129), 0.036)
    block(a, walnut, (0.451, 0.529, 0.157), (0.137, 0.384, 0.342), 0.021)
    block(a, iron, (0.449, 0.671, 0.784), (0.105, 0.087, 0.244), 0.014)
    for z in (0.054, 0.786):
        a.box(iron, (0.553, 1.134, z), (0.154, 0.039, 0.05))
    for i, c in enumerate([gold, chrome, mustard, vanilla, strawberry]):
        p = (0.424, 1.18, 0.13 + i * 0.164)
        turn(
            a,
            c,
            p,
            [(0.01, 0.066), (0.122, 0.064), (0.164, 0.038), (0.19, 0.035), (0.19, 0)],
            Y,
            9,
        )
    block(a, walnut, (0.37, 1.173, 0.451), (0.279, 0.044, 1.086))
    # Chocolate, raspberry ripple, strawberry.
    for side in (-1, 1):
        angle = rot_x(0.23)
        n = X * side
        ex = angle[2] * -side
        up = angle[1]
        for j, c in enumerate([strawberry, vanilla, saddle]):
            ctr = np.array([side * 0.652, 0.65 + j * 0.076, -0.023 + j * 0.331])
            badge(a, saddle, ctr - 0.194 * up, ex, up, 0.073, 0.189, 0.031, 0.009)
            badge(
                a,
                mustard,
                ctr - 0.194 * up + n * 0.009,
                ex,
                up,
                0.048,
                0.161,
                0.023,
                0.006,
            )
            badge(
                a,
                ruby if j == 0 else join,
                ctr,
                ex,
                up,
                0.226,
                0.336 - j * 0.026,
                0.094,
                0.009,
                3,
            )
            badge(
                a, c, ctr + n * 0.009, ex, up, 0.199, 0.313 - j * 0.026, 0.086, 0.009, 3
            )
            if j == 1:
                for s, m in [(-1, turquoise), (1, strawberry)]:
                    badge(
                        a,
                        m,
                        ctr + n * 0.019 + up * s * 0.083,
                        ex,
                        up,
                        0.184,
                        0.104,
                        0.052,
                        0.006,
                        3,
                    )
            if j == 2:
                for t in range(6):
                    stud(
                        a,
                        twine,
                        ctr
                        + ex * (0.034 * (-1) ** t)
                        + up * (0.039 * t - 0.097)
                        + n * 0.018,
                        n,
                        0.01,
                        0.004,
                        5,
                    )
            if j == 0:
                for i in (-1, 1):
                    block(
                        a,
                        ruby,
                        ctr + ex * 0.036 * i + n * 0.019,
                        (0.007, 0.15, 0.008),
                        0.003,
                        angle,
                    )


def wings(a, s, model):
    d = model.d
    q = arch(a, vanilla, s, d, d.f, 0.65, 0.346, 0.016)
    rear = arch(a, vanilla, s, d, d.b, 0.65, 0.357, 0.016)
    # The forward door goes over the front wheel. The raised bead of the
    # wheel arch belongs to the wing. A continuous lower cut follows that bead.
    bottom = np.vstack((q[9:17], [s * 0.65, 0.318, -0.325], [s * 0.65, 0.318, -0.284]))
    upright = np.stack([q[9], [s * 0.65, 0.891, d.f], [s * 0.632, 1.008, d.f]])
    top = np.array(
        [[s * 0.65, 0.891, z] for z in np.linspace(d.f, -0.284, len(bottom))]
    )
    waist = top.copy()
    waist[:, 0] = s * 0.632
    waist[:, 1] = 1.008
    hole = np.array([bottom, top, waist])
    # Stop the metal to the rear of the tyre from crossing the first hinge.
    line = rear[1:-1]
    fill_strake(a, vanilla, s, line, 0.891)
    rocker(a, vanilla, s, -0.284, line[0, 2], 0.65, 0.251, 0.891)
    # Belly and quarter panels above the front wheel.
    first = q[1:10]
    v = fill_strake(a, vanilla, s, first, 0.842)
    line = np.c_[s * 0.65 * np.ones(len(v)), np.linspace(0.842, 0.891, len(v)), v[:, 2]]
    line[0, 1] = 0.846
    skin(a, strawberry, [v, line], s > 0)
    end = line.copy()
    end[:, 0] *= 0.632 / 0.65
    end[:, 1] = 1.008
    end[:, 2] = np.linspace(-0.989, d.f, len(line))
    skin(a, strawberry, [line, end], s > 0)
    # The chassis step and the entry reveal around the closure.
    a.box(strawberry, (s * 0.57, 0.273, 0.047), (0.149, 0.067, 0.78))
    reveal = np.vstack((hole[1:, 0][::-1], hole[0], hole[1:, -1]))
    skin(a, soot, [reveal - s * X * 0.033, reveal])
    # The moving door seats on the inner flange, including the curved
    # portion above the arch. The window closes against three rubber stops.
    seal = reveal - s * X * 0.039
    margin = seal.copy()
    margin[2:-2, 1] += 0.034
    margin[:, 2] += np.clip((-0.516 - margin[:, 2]) * 0.28, -0.024, 0.024)
    skin(a, soot, [seal + s * X * 0.007, seal, margin])
    # Lip follows the radius of the lower door. The flat return at the
    # end of the sill would leave a triangular opening at the turn.
    path = bottom - s*.051*X
    skin(a, soot, [path - .009*Y, path + .042*Y + .038*Z])
    a.box(soot, (s * 0.527, 1.493, -0.479), (0.035, 0.046, 0.423))
    for start, end in [(-0.716, -0.663), (-0.286, -0.294)]:
        a.bar(soot, (s * 0.59, 0.978, start), (s * 0.527, 1.504, end), 0.021, 6)
    pivot = [s * 0.644, 0.79, d.f + 0.005]
    part = a.leaf(side_key(s), "Cab " + side_key(s), pivot, Y * s, np.deg2rad(63))
    # Offset the hem *up*, including the swept lower corner.
    low = bottom + Y * 0.012
    e = np.array([low, top, waist])
    e[:, 0, 2] += 0.01
    e[:, -1, 2] -= 0.01
    e[0, :, 2] += 0.012 * np.sin(np.linspace(0, pi, len(low)))
    e[0, :, 1] += np.linspace(0, 0.01, len(low))
    if s > 0:
        e = e[:, ::-1]
    skin(part, vanilla, e[:2])
    skin(part, strawberry, e[1:])
    jamb(part, strawberry, e, s * X, 0.018)
    # Upper window carried by the same frame and moving leaf.
    cap = np.array([[s * 0.574, 1.489, -0.653], [s * 0.574, 1.489, -0.293]])
    pane_side(part, strawberry, s, e[-1, :: s * -1], cap, 0.023, 0.032, 0.02)
    handles(part, s, [s * 0.647, 0.954, -0.39])
    arm = part.inside
    block(arm, caramel, (s * 0.601, 0.809, -0.487), (0.052, 0.031, 0.194))
    for t in (-0.068, 0.068):
        inset_hinge(a, part, t, Z * 0.009)
    # Fixed quarter light, distinct from the opening door.
    short = np.array([[s * 0.632, 1.008, -0.989], upright[-1]])
    high = np.array([[s * 0.574, 1.512, -0.808], [s * 0.574, 1.503, -0.673]])
    pane_side(a, strawberry, s, short, high, 0.021, 0.029)

    # Fixed panel above the ice cream signs, with the serving window on the left.
    def plank(z0, z1):
        p = np.array(
            [
                [[s * x, y, z] for z in (z0, z1)]
                for x, y in [(0.65, 0.891), (0.632, 1.008), (0.574, 1.514)]
            ]
        )
        skin(a, strawberry, p, s > 0)
        skin(a, caramel, p - X * s * 0.036, s < 0)

    # Inner door cards extend to the turned-under sill, behind the
    # painted panels and serving counter.
    a.box(caramel, (s*0.609, 0.595, 0.068), (0.029, 0.654, 0.692))
    a.box(caramel, (s*0.605, 0.804, 0.773), (0.035, 0.227, 0.732))

    if s < 0:
        plank(-0.284, -0.146)
        plank(0.942, 1.131)
        for z in (-0.146, 0.942):
            tube(a, gold, [(s * 0.64, 0.922, z), (s * 0.576, 1.486, z)], 0.021, 5)
    else:
        plank(-0.284, 1.132)
        # Embossed fold in the blind side, with a row of little scoops.
        for j, c in enumerate([strawberry, vanilla, caramel]):
            p = np.array([0.618, 1.23, 0.135 + j * 0.244])
            button(a, c, p, X, 0.103, 0.071, 12)
        outline(
            a,
            vanilla,
            [0.609, 1.226, 0.387],
            -Z,
            unit(Y - X * 0.112),
            0.956,
            0.385,
            0.066,
            0.013,
        )


def front(a, model):
    # No separate bonnet. This is a cab-over, with an engine hatch under
    # the passenger seat, a split windscreen and two amber pilot lamps.
    def base(u):
        return np.array([0.532 * u, 1.008, -1.074 + 0.014 * abs(u)])

    def roof(u):
        return np.array([0.494 * u, 1.512, -0.827 + 0.016 * abs(u)])

    front_seal(a, strawberry, base, roof, True)
    spans = []
    for y, width, z, side in [
        (0.257, 0.495, -1.284, -1.115),
        (0.412, 0.498, -1.274, -1.115),
        (0.692, 0.493, -1.228, -1.115),
        (0.846, 0.497, -1.177, -1.115),
        (0.917, 0.513, -1.132, -1.046),
        (1.008, 0.532, -1.074, -0.989),
    ]:
        points = [
            [0, y, z],
            [width, y, z + 0.014],
            [width + 0.067, y, z + 0.029],
            [width + 0.101, y, (side + z) * 0.5],
            [0.65 if y < 0.89 else 0.632, y, side],
        ]
        spans.append(points)
    for s in (-1, 1):
        nose = np.array(spans) * np.array([s, 1, 1])
        mask = np.zeros((len(nose) - 1, len(nose[0]) - 1), bool)
        mask[:3, -1] = True
        a.grid(strawberry, nose, paint_uv(nose), cells=~mask, flip=s == 1)
        a.grid(vanilla, nose, paint_uv(nose), cells=mask, flip=s == 1)
        low = nose[-1, 1:]
        high = np.array(
            [
                roof(s),
                [0.542 * s, 1.512, -0.804],
                [0.561 * s, 1.512, -0.799],
                [s * 0.574, 1.512, -0.808],
            ]
        )
        skin(a, strawberry, [low, high], s > 0)
        p = np.array([model.head[0] * s, *model.head[1:]])
        turn(a, strawberry, p, [(-0.095, 0.139), (-0.012, 0.126), (0.0, 0.109)], -Z, 13)
        lamp(a, p, -Z, 0.106, n=14)
        lamp(a, (s * 0.464, 0.439, -1.277), -Z, 0.056, amber, 9)
    grille(a, (0, 0.597, -1.277), 0.493, 0.394, 5)
    pinstripe(
        a,
        [(0, 0.803, -1.198), (0, 0.918, -1.135), (0, 1.011, -1.078), (0, 1.51, -0.831)],
        vanilla,
        0.018,
    )
    badge(
        a, chrome, [0, 0.86, -1.181], -X, unit(Y + 0.52 * Z), 0.043, 0.08, 0.019, 0.012
    )


def scoops(model):
    a = die(model)
    subframe(a, model)
    for s in (-1, 1):
        wings(a, s, model)
        seat(a, [s * 0.254, 0.756, -0.305], 0.423, 0.45, 0.309, caramel, mustard, False)
        a.box(base, (s * 0.25, 0.654, -0.425), (0.389, 0.091, 0.331))
        a.box(iron, (s * 0.25, 0.465, -0.293), (0.268, 0.299, 0.098))
    # The two axles pass under a narrow raised centre aisle. Broad floor
    # sections tie the steps to the wheel arches and both bumper returns.
    a.box(iron, (0, 0.301, 0.009), (0.234, 0.089, 2.434))
    for z, length, width in [(-1.156, 0.176, 1.21), (0.026, 0.80, 1.217), (1.171, 0.059, 1.158)]:
        a.box(iron, (0, 0.288, z), (width, 0.071, length))
    a.box(leather, (0, 0.35, 0.016), (0.235, 0.025, 2.346))
    a.box(leather, (0, 0.338, 0.03), (1.194, 0.033, 0.794))
    block(a, caramel, (0, 0.723, -0.799), (1.121, 0.031, 0.357), 0.014)
    chassis.backbone(a, model.d, .183, .175)
    chassis.sump(a,[0,.182,-.453],.216,.32,.034,fins=4)
    chassis.muffler(a,model.exhaust[0],[.082,.182,.332],width=.095)
    for s in (-1,1):
        a.box(chassis.zinc,[.319*s,.257,.027],[.187,.061,.771])
        chassis.bolt(a,s*.321,.225,.303,.028,s*.73)
        chassis.bolt(a,s*.321,.225,-.262,.028,s*.47)
    pedals(a, model, 0.738, -0.817, 0.81)
    # The dash is bolted to a folded firewall over the cab-over engine.
    block(a, leather, (0, 0.825, -0.933), (0.978, 0.251, 0.09), 0.038)
    gauges(a, model, 1.163, 0.226, 0.003)
    front(a, model)
    rear(a, model)
    cap(
        a,
        strawberry,
        [
            (1.505, 0.201, 0.585, 1.056, 0.086),
            (1.539, 0.201, 0.581, 1.044, 0.133),
            (1.612, 0.202, 0.566, 1.017, 0.189),
            (1.668, 0.201, 0.512, 0.964, 0.178),
            (1.702, 0.203, 0.439, 0.885, 0.177),
            (1.718, 0.196, 0.303, 0.727, 0.139),
        ],
        4,
    )
    outline(a, strawberry, [0, 1.535, 0.201], X, -Z, 1.161, 2.087, 0.133, 0.012, 3)
    taffy(a)
    sales(a)
    return a
