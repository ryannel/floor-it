"""Pressings, opening panels, the cockpit and lighting fixtures."""

from coachwork import *
import chassis


def window(a, corners, m, *, frame=0.049, r=0.049, bow=0.02, bar=False, blank=False):
    # Four engineer's stations, CCW from bottom left. The dark seal forms the
    # actual lip of the opening. The window has its own material and topology.
    c = np.array(corners, dtype=float)
    u = unit(c[1] - c[0])
    n = unit(np.cross(u, c[3] - c[0]))
    w = (np.linalg.norm(c[0] - c[1]) + np.linalg.norm(c[2] - c[3])) * 0.5
    h = (np.linalg.norm(c[0] - c[3]) + np.linalg.norm(c[1] - c[2])) * 0.5

    def point(q, offset):
        x = (q[:, 0] / w + 0.5)[:, None]
        y = (q[:, 1] / h + 0.5)[:, None]
        roll = bow * (1 - (x * 2 - 1) ** 2)
        return (
            (1 - y) * ((1 - x) * c[0] + x * c[1])
            + y * ((1 - x) * c[3] + x * c[2])
            + n * (offset + roll)
        )

    def contour(inset, offset, radius):
        line = squircle(w - 2 * inset, h - 2 * inset, radius, steps=2)
        line = np.insert(
            line,
            [6, 6, 6, 12, 12, 12],
            [
                (w * 0.23, h * 0.5 - inset),
                (0.0, h * 0.5 - inset),
                (-w * 0.23, h * 0.5 - inset),
                (-w * 0.23, inset - h * 0.5),
                (0.0, inset - h * 0.5),
                (w * 0.23, inset - h * 0.5),
            ],
            axis=0,
        )
        return point(line, offset)

    outer = contour(-0.003, 0.0, 0.002)
    edge = contour(frame - 0.012, 0.012, r + 0.012)
    chrome_edge = contour(frame, 0.011, r + 0.004)
    inner = contour(frame + 0.012, -0.003, r)
    seal = contour(frame + 0.023, -0.01, max(0.008, r - 0.007))
    if blank:
        # A blank is formed from the door skin itself. Turn the radiused
        # lip inward, then span the centre with a slight pressed relief.
        land = contour(frame - 0.012, 0.001, r + 0.022)
        rim = contour(frame + 0.002, 0.006, r + 0.012)
        inside = contour(frame + 0.021, -0.012, r)
        floor = contour(frame + 0.042, -0.015, max(0.005, r - 0.009))
        surface = np.array([outer, land, rim, inside, floor])
        uv = np.stack([surface @ u, -surface @ Y], axis=-1) * 0.706
        a.grid(m, surface, uv)
        fan(a, m, floor, c.mean(axis=0) + n * (bow - 0.015), n)
        return floor
    a.grid(m, [outer, edge])
    a.grid(m if blank else gunlight, [edge, chrome_edge])
    a.grid(m if blank else ink, [chrome_edge, inner, seal])
    # Make the inside of the frame solid when seen through the opposite window.
    a.grid(m if blank else leather, [seal, outer - n * 0.023, outer])
    centre = c.mean(axis=0) + n * (bow + 0.012)
    ring2 = (seal * 0.48 + centre * 0.52) + n * 0.003
    a.grid(m if blank else pane, [seal, ring2])
    fan(a, m if blank else pane, ring2, centre, n)
    if bar:
        tube(
            a,
            gunlight,
            point(np.array([[w * 0.244, -h * 0.411], [w * 0.244, h * 0.423]]), 0.002),
            0.007,
            4,
        )
    return seal


def bucket(a, x, y, z, size=1.0, red=False):
    # Seat, curved bolsters, stitched channels across vinyl and a belt latch.
    s = Assembly("Seat")
    c = orange_flap if red else leather
    block(s, c, (0.0, 0.0, -0.162), (0.502, 0.115, 0.448), 0.051)
    back = rot_x(0.298)
    # Keep every cushion and lap belt at the measured height. Add height
    # only above the hip, between the bolsters of the closed cars.
    head = (0.181 if size in (0.932, 0.867) else 0.063) if x != 0 else 0.0
    mid = np.array([0.0, 0.186, 0.0]) + back[1] * (0.5 * head)
    block(s, c, mid, (0.46, 0.501 + head, 0.149), 0.074, back)
    for i in (-1, 1):
        block(
            s,
            c,
            mid
            + X * i * (0.179 if size in (0.932, 0.867) else 0.214)
            - back[2] * 0.039,
            (0.078, 0.424 + head, 0.163),
            0.038,
            back,
        )
    for i in range(-2, 3):
        q = mid + X * i * 0.067 - back[2] * 0.073
        tube(
            s,
            stone if not red else scarlet,
            [q - back[1] * (0.157 + 0.5 * head), q + back[1] * (0.193 + 0.5 * head)],
            0.0096,
        )
    s.box(amber, (-0.23, 0.073, -0.147), (0.046, 0.032, 0.069))
    a.join(s, (x, y, z), np.eye(3) * size)


def steering(size):
    # Wheel centred at the origin. Mount along local +Z, then turn around Z.
    a = Assembly("Bakelite steering")
    # Scale the Bakelite grip with the steering ring on the open carts.
    thickness = max(0.015, 0.21 * (size - 0.09))
    n = 18
    turn(
        a,
        rim_black,
        (0, 0, 0),
        [
            (-(13.0 / 15.0) * thickness, size),
            (0.0, size + thickness),
            ((13.0 / 15.0) * thickness, size),
            (0.0, size - thickness),
            (-(13.0 / 15.0) * thickness, size),
        ],
        Z,
        n,
    )
    for i in range(3):
        v = X * cos(tau * i / 3 + 0.5) + Y * sin(tau * i / 3 + 0.5)
        a.bar(chrome, (0, 0, 0), v * size, thickness * 0.6, 5, False)
    stud(a, gun, (0, 0, -0.013), Z, size * 0.31, 0.029, 10)
    stud(a, polished, (0, 0, 0.014), Z, size * 0.183, 0.007, 8)
    return a


DRIVER = [
    (-0.254, 0.973, -0.242, 0.119),
    (-0.243, 0.968, -0.42, 0.112),
    (0.0, 0.8, 0.087, 0.139),
    (-0.234, 1.725, -0.282, 0.103),
    (-0.223, 0.704, 0.052, 0.082),
    (0.0, 1.095, 0.359, 0.099),
]


def dash(a, k, w, front, back, y, seat_z, shift=0.0):
    # Sit below the window line with visible headrests and a real floor.
    for i in (-1, 1):
        bucket(
            a,
            i * abs(DRIVER[k][0]),
            cushion_y(k, y),
            seat_z,
            [0.932, 0.867, 0.98, 0.711, 0.674, 0.98][k],
        )
        if not isinstance(a, Mechanism):
            a.box(
                leather,
                (i * (w - 0.036), y - 0.103, (front + back) * 0.5),
                (0.048, 0.184, back - front),
            )
            a.box(
                black,
                (i * (w - 0.075), y - 0.051, seat_z - 0.071),
                (0.066, 0.029, 0.141),
            )
    if isinstance(a, Mechanism):
        cabin_floor(a, k, w, front, back, y, seat_z, abs(DRIVER[k][0]))
    if k == 0:
        # The parcel shelf follows the sloped backlight. Give the rolled
        # edge of the bench room below the inner seal even at the pillars.
        block(a, leather, (0.0, y - 0.119, back - 0.358), (w * 1.57, 0.153, 0.382))
        backrest = np.array([0.0, y - 0.022, back - 0.212])
        pitch = rot_x(0.167)
        block(a, leather, backrest, (w * 1.57, 0.305, 0.119), 0.053, pitch)
        tube(
            a,
            rim_black,
            [
                backrest + X * (x * w) + pitch[1] * h + pitch[2] * 0.052
                for x, h in [
                    (-0.747, 0.089),
                    (-0.68, 0.136),
                    (0.68, 0.136),
                    (0.747, 0.089),
                ]
            ],
            0.008,
            5,
        )
    block(a, base, (0, y - 0.029, front + 0.139), (w * 1.846, 0.161, 0.238), 0.05)
    if not isinstance(a, Mechanism):
        a.box(
            carpet,
            (0, y - 0.179, (front + back) * 0.5),
            (w * 1.945, 0.039, back - front),
        )
        a.box(leather, (0, y - 0.092, back - 0.038), (w * 1.938, 0.17, 0.068))
    # Soft top pad, demister strip, dial cluster, handbrake and buckle detail.
    a.box(leather, (0, y + 0.031, front + 0.139), (w * 1.712, 0.032, 0.17))
    for sign0 in (-1, 1):
        a.box(
            black, (w * 0.557 * sign0, y + 0.049, front + 0.093), (0.199, 0.012, 0.033)
        )
    wheel = np.array(DRIVER[k][:3])
    a.bar(gun, wheel - Y * 0.143 - Z * 0.257, wheel, 0.024, 8)
    c = np.array([wheel[0], y + 0.032, front + 0.249])
    a.dial_centres = []
    for j in [-1, 0, 1]:
        p = c + X * j * 0.123
        # The working face just clears the fixed pointer on the tabletop model.
        a.dial_centres.append((p + 0.027 * Z).tolist())
        stud(a, chrome, p, Z, 0.061, 0.014, 12)
        stud(a, ink, p + Z * 0.013, Z, 0.05, 0.006, 12)
        tube(
            a,
            orange_flap,
            [p + Z * 0.021, p + Z * 0.021 + X * (0.023 * j - 0.007) + Y * 0.026],
            0.005,
            4,
        )
    for i, m in enumerate([impulse, amber, wire]):
        stud(a, m, [0.017 + 0.039 * i, y + 0.006, front + 0.256], Z, 0.013, 0.014, 6)
    tube(a, chrome, [(0.0, y - 0.289, shift), (0.0, y - 0.047, shift + 0.08)], 0.012)
    a.ball(rim_black, (0, y - 0.047, shift + 0.08), (0.043,) * 3, 8, 4)


def cabin(
    a, k, w, tw, front, topfront, last, back, low, high, split, seat_z, *, blank=False
):
    # The glass sits inside these crown rails. Each quarter has a separate panel.
    m = lilac if k == 3 else finish[k]

    def points(i):
        return [
            np.array([i * width, y, z])
            for width, y, z in [
                (w, low, front),
                (tw, high, topfront),
                (tw + 0.003, high, last),
                (w, low, back),
                (w + 0.003, low, split),
                (tw + 0.012, high + 0.002, split - 0.008),
            ]
        ]

    l = points(-1)
    r = points(1)
    window(a, [r[0], l[0], l[1], r[1]], m, frame=0.058, bow=0.061)
    if not blank:
        window(a, [l[3], r[3], r[2], l[2]], m, frame=0.061, bow=0.038)
    for i in [-1, 1]:
        p = points(i)

        def invert(order):
            return [
                p[j] for j in (order if i > 0 else [order[j] for j in (1, 0, 3, 2)])
            ]

        if k < 2:
            side_posts(a, k, i, p)
        else:
            from stepside import stepside_posts

            stepside_posts(a, i, p)
        # wiper arms sit on the curvature of the windscreen
        o = np.array([i * 0.267, low + 0.058, front - 0.036])
        tube(
            a,
            gun,
            [o - Z * 0.007 - X * 0.169, o + Y * 0.006, o + X * 0.189 + Y * 0.023],
            0.0078,
            5,
        )
    for end, bow in [(0, -0.059), (3, 0.031 if blank else 0.044)]:
        if blank and end == 3:
            continue
        tube(
            a,
            m,
            [
                (u * w, low, [front, 0, 0, back][end] + bow * (1 - u * u))
                for u in np.linspace(-1, 1, 6)
            ],
            0.035,
            7,
        )
    # The driver sits on the same pair of fixed mounts beneath the revised glass.
    dash(a, k, 0.618 if k == 0 else w, front, back, 0.946 if k == 0 else low, seat_z)
    tube(
        a,
        gun,
        [(0.0, high - 0.018, topfront + 0.027), (0.0, high - 0.068, topfront + 0.037)],
        0.012,
        6,
    )
    block(
        a, rim_black, (0.0, high - 0.077, topfront + 0.042), (0.163, 0.054, 0.03), 0.012
    )
    a.box(bright, (0.0, high - 0.077, topfront + 0.058), (0.124, 0.041, 0.009))
    # A shoulder along the crown and a rolled rain gutter, curved in two axes.
    front_z = topfront - 0.081
    back_z = last + 0.071
    mid = (last + topfront) * 0.5

    def crown(u, v):
        zz = (v - mid) * 2 / (back_z - front_z)
        return high + 0.103 - 0.055 * (u / (tw + 0.037)) ** 4 - 0.052 * zz**4

    rings = []
    for f, h, rad in [(0, -0.063, 0.09), (0.005, -0.029, 0.11), (0.016, 0.0, 0.12)]:
        ring1 = ring(
            [0.0, 0.0, mid],
            X,
            -Z,
            2 * (tw + 0.046 - f),
            back_z - front_z - 2 * f,
            rad,
            4,
        )
        ring1[:, 1] = crown(ring1[:, 0], ring1[:, 2]) + h
        rings.append(ring1)

    # The roof skin is laid in strips. The front and rear widths follow a fillet.
    u = np.array(
        [-1.0, -0.943, -0.819, -0.581, -0.276, 0.0, 0.276, 0.581, 0.819, 0.943, 1.0]
    )
    z = np.r_[
        front_z + 0.016,
        front_z + 0.031,
        front_z + 0.064,
        np.linspace(front_z + 0.126, back_z - 0.126, 7),
        back_z - 0.064,
        back_z - 0.031,
        back_z - 0.016,
    ]
    z = z[::-1]
    d = np.maximum(0.0, np.maximum(z - (back_z - 0.136), front_z + 0.136 - z))
    w0 = tw + 0.03 - 0.12 + np.sqrt(np.maximum(0, 0.12**2 - d**2))
    uu, vv = np.meshgrid(u, z)
    xx = uu * w0[:, None]
    skin = np.stack([xx, crown(xx, vv), vv], axis=-1)
    a.grid(m, skin)
    hi = np.concatenate(
        [
            skin[0, :-1],
            skin[:-1, -1],
            skin[-1, ::-1][:-1],
            skin[::-1, 0][:-1],
            skin[0, :1],
        ]
    )
    middle = np.array([0.0, high, mid])
    ledge = middle + (hi - middle) * [1.024, 0.633, 1.023]
    below = middle + (hi - middle) * [1.009, 0.12, 1.008] - Y * 0.012
    basis = middle + (hi - middle) * [0.934, 0.0, 0.937] - Y * 0.019
    a.grid(m, [basis, below, ledge, hi])
    fan(a, leather, basis[::-1], middle - Y * 0.019, -Y)
    for end, b in [(topfront, -0.058), (last, 0.037)]:
        tube(
            a,
            m,
            [(u * tw, high, end + b * (1 - u * u)) for u in np.linspace(-1, 1, 7)],
            0.031,
            7,
        )
    for i in [-1.0, 1.0]:
        gutter = np.array(
            [(x * i, crown(x, s) - 0.004, s) for x, s in zip(w0[1:-1], z[1:-1])]
        )
        tube(a, m, gutter, 0.017, 5)
        chip(a, gutter + Y * 0.017, 43 + int(i), 11, 0.006)
    return crown


def lamp(a, p, d, r, m=clear, n=16):
    p = np.asarray(p)
    d = unit(np.asarray(d))
    turn(
        a,
        chrome,
        p,
        [(-0.74, 0.81), (-0.2, 1.034), (0.125, 0.994), (0.184, 0.827), (-0.052, 0.748)],
        d,
        n,
        r,
    )
    turn(a, bright, p, [(-0.13, 0.0), (-0.076, 0.692), (0.097, 0.82)], d, n, r)
    turn(
        a, m, p, [(0.092, 0.802), (0.234, 0.666), (0.324, 0.351), (0.345, 0.0)], d, n, r
    )
    if m is clear:
        turn(a, clear, p, [(0.273, 0.404), (0.321, 0.447), (0.256, 0.501)], d, n, r)
        # Seat the bulb in the scaled reflector, including the small
        # marker lamps. All the dimensions of this pressing follow r.
        stud(a, chalk, p - d * (0.154 * r), d, r * 0.236, r * 0.104, 8)


def pressed_bumper(a, width, y, z, depth=0.141):
    # Rounded end caps bend back towards the corners.
    t = sign(z)
    pieces = []
    for u in [
        -1.0,
        -0.969,
        -0.929,
        -0.811,
        -0.523,
        0.0,
        0.523,
        0.811,
        0.929,
        0.969,
        1.0,
    ]:
        x = u * width * 0.5
        sec = squircle(depth * (1 - 0.56 * u**36), 0.127 * (1 - 0.43 * u**24), 0.059, 2)
        pieces.append(
            np.c_[np.full(len(sec), x), sec[:, 1] + y, z - t * 0.083 * u**8 - sec[:, 0]]
        )
    a.grid(chrome, pieces)
    for i, axis in [(0, -X), (-1, X)]:
        fan(a, gunlight, pieces[i][:: int(axis[0])], pieces[i][:-1].mean(axis=0), axis)
    for i in (-1, 1):
        tube(
            a,
            polished,
            [
                (i * u * width * 0.5, y + 0.022, z + t * (depth * 0.5 - 0.083 * u**8))
                for u in [0, 0.62, 0.741, 0.914, 0.986]
            ],
            0.004,
            4,
        )
    chip(
        a,
        [(i * width * 0.427, y - 0.011, z + t * depth * 0.505) for i in [-1, 1]],
        283,
        11,
        0.007,
        Z * t,
    )


def grille(a, c, w, h, count=5):
    c = np.asarray(c)
    badge(a, chrome, c, -X, Y, w + 0.066, h + 0.048, h * 0.43, 0.031, 4)
    badge(a, base, c - Z * 0.031, -X, Y, w, h, h * 0.416, 0.012, 4)
    for i in range(count):
        v = (i + 0.5) / count - 0.5
        a.box(
            chrome,
            c - Z * 0.05 + v * h * Y,
            (w * (0.975 - 0.26 * (abs(v) * 2) ** 4), 0.017, 0.021),
        )


def taillight(a, p, dim=0.066):
    """Two moulded lenses share an oval reflector and a rolled chrome lip."""
    p = np.asarray(p)

    def rim(rad, h, z, mul=1.0):
        return ring(
            p + Z * z * dim, X, Y, dim * rad, dim * h, dim * rad * 0.49 * mul, 3
        )

    # Shoulder behind the lens, rolled nickel bezel, dark rubber gasket.
    a.grid(
        chrome,
        [
            rim(2.42, 4.35, -0.054),
            rim(2.44, 4.33, 0.184),
            rim(2.27, 4.214, 0.358),
            rim(1.984, 3.988, 0.371),
        ],
    )
    a.grid(ink, [rim(2.003, 4.006, 0.364), rim(1.89, 3.821, 0.31)])
    for j, m in enumerate([scarlet, amber]):
        sign = 2 * j - 1
        parts = []
        for r, z in [(0.953, 0.293), (0.928, 0.436), (0.81, 0.567), (0.517, 0.653)]:
            # Raised end of a capsule. The straight edge meets the other lens.
            t = np.linspace(0.0, pi, 10)
            x = r * np.cos(t)
            y = (r - r * 0.183) + r * np.sin(t)
            q = np.r_[
                [[r * 0.938, 0.013]],
                np.c_[x, y],
                [
                    [-r * 0.938, 0.013],
                    [-0.5 * r, 0.009],
                    [0.5 * r, 0.009],
                    [r * 0.938, 0.013],
                ],
            ]
            q[:, 1] = (q[:, 1] + (1 - r) * 0.914) * sign
            if sign < 0:
                q = q[::-1]
            parts.append(p + dim * np.c_[q, np.full(len(q), z)])
        a.grid(m, parts)
        fan(a, m, parts[-1], p + Y * sign * 0.937 * dim + Z * dim * 0.687, Z)
    tube(
        a,
        chrome,
        # Return the divider to the bezel at both ends.
        [p + dim * (x * X + z * Z)
         for x, z in [(-1.053, 0.365), (-0.81, 0.50), (0.81, 0.50), (1.053, 0.365)]],
        0.0042,
        4,
    )


def pipe(a, p, r=0.063):
    p = np.array(p)
    turn(
        a,
        chrome,
        p,
        [
            (-0.189, r),
            (-0.003, r),
            (0.009, r * 0.917),
            (0.009, r * 0.721),
            (-0.078, r * 0.721),
        ],
        Z,
        14,
    )
    stud(a, carpet, p - Z * 0.042, Z, r * 0.822, 0.005, 12)
