"""Tangerine. Scissor doors, front locker and an opening louvre cassette."""

from coachwork import *
from thrum_pipeline.asset.fabrication.hinges import Turn


def press_top(a, *, wing=False):
    """A shallow double curvature under the enamel, with a folded edge."""
    u, v = np.meshgrid(np.linspace(-1., 1., 13), np.linspace(-1., 1., 9))
    if wing:
        # A rounded leading edge and a finer, slightly upturned trailing edge.
        center = 1.279
        x = .543 * u
        z = center + .111 * v
        y = 1.0192 - .013 * u**2 - .022 * v**2 + .009 * v**3
        floor = .955 + .009 * v
        roll = .012
    else:
        # Keep the underside on the windscreen rail and the door seals.
        center = .352
        x = .373 * u
        z = center + .256 * v
        y = .923 - .019 * u**2 - .013 * v**2 - .002 * v
        floor = np.full_like(y, .849)
        roll = .013
    top = np.stack([x,y,z], axis=-1)
    skin(a,clementine,top,True)
    lip = edge(top)
    foot = edge(np.stack([x,floor,z],axis=-1))
    offset = roll * edge(np.stack([u,np.zeros_like(u),v],axis=-1))
    skin(a,clementine,[lip,lip+.71*offset-.003*Y,lip+offset-.012*Y,
                       foot+offset+.009*Y,foot])
    fan(a,clementine,foot,foot[:-1].mean(axis=0),-Y)


def locker(a, p, zs, mask):
    # Punch one aperture between the two headlight buckets. The lamps travel
    # in separate recesses, even if somebody opens both parts simultaneously.
    i, j = zs.index(-1.317), zs.index(-0.66)
    mask[i:j, 8:-8] = False
    cut = p[i : j + 1, 8:-8]
    hinge = cut[-1, 1] - 0.005 * Y - 0.004 * Z
    leaf = lid(a, clementine, cut, hinge, X, 60, "bonnet", "Front boot")
    well(a.inside, edge(cut), -0.034 * Y, 0.199, felt, 0.053)
    # A horizontal spare wheel, a tool wrap and retaining strap below the lid.
    bay = a.inside
    c = np.array([0.029, 0.206, -0.932])
    turn(
        bay,
        ink,
        c,
        [
            (0, 0.149),
            (0.023, 0.175),
            (0.106, 0.175),
            (0.123, 0.159),
            (0.123, 0.091),
            (0.019, 0.091),
        ],
        Y,
        20,
    )
    turn(
        bay,
        rim_black,
        c,
        [(0.079, 0), (0.077, 0.074), (0.116, 0.095), (0.116, 0.098)],
        Y,
        16,
    )
    turn(
        bay,
        chrome,
        c,
        [(0.11, 0.092), (0.118, 0.095), (0.118, 0.103), (0.11, 0.105)],
        Y,
        16,
    )
    stud(bay, gunlight, c + 0.087 * Y, Y, 0.026, 0.031, 9)
    for t in np.arange(6) * pi / 3:
        p = c + 0.079 * Y + (0.052 * cos(t)) * X + (0.052 * sin(t)) * Z
        stud(bay, gunlight, p, Y, 0.011, 0.005, 7)
    for s in (-1, 1):
        inset_hinge(a, leaf, s * 0.163, -Z * 0.007, radius=0.002)
    block(bay, wire, [-0.195, 0.25, -0.951], (0.078, 0.093, 0.379), 0.019)
    for z in [-1.052, -0.837]:
        bay.box(leather, [-0.195, 0.254, z], (0.086, 0.098, 0.023))
        bay.box(brass, [-0.195, 0.308, z], (0.029, 0.012, 0.027))
    # A real firewall below the screen ends before the front opening.
    bay.box(felt, [0, 0.371, -0.558], (0.436, 0.375, 0.148))


def scissor(a, p, zs, mask):
    # The belly return and the two wheel arches stay on the shell. Everything
    # between the pillars is cut away, including the old fixed door graphics.
    i, j = zs.index(-0.329), zs.index(0.536)
    mask[i:j, 4:-4] = False
    a.cockpit = {}
    for s in (-1, 1):
        m = clementine
        key = side_key(s)
        pivot = np.array([s * 0.579, 0.589, -0.305])
        # Swing clear of the sill and then lift out past the roof. Canting
        # the lift axis keeps both rotations inside one recessed socket.
        leaf = a.leaf(
            key,
            key.title() + " scissor door",
            pivot,
            -X + s * 0.58 * Y,
            np.deg2rad(66),
            pre=Turn(s * Y, np.deg2rad(17), end=0.28),
        )
        # A ball and stem on the moving door engage a cup in the front jamb.
        turn(a.inside, gun, pivot, [
            (-0.011, 0), (-0.011, 0.004), (-0.003, 0.005),
            (-0.001, 0.005), (-0.001, 0.004), (-0.003, 0.003), (-0.004, 0)
        ], Z, 9)
        leaf.inside.ball(iron, pivot, [0.0035] * 3, 10, 6)
        leaf.inside.bar(gun, pivot, pivot + Z * 0.016, 0.0019, 7)
        normal = X * s
        # Lower shut line, belt fold, shoulder and upswept window sill.
        q = np.array(
            [
                [
                    [0.599, 0.229, -0.292],
                    [0.604, 0.279, -0.292],
                    [0.604, 0.558, -0.295],
                    [0.599, 0.589, -0.295],
                    [0.514, 0.625, -0.295],
                ],
                [
                    [0.599, 0.229, 0.297],
                    [0.604, 0.279, 0.317],
                    [0.604, 0.568, 0.398],
                    [0.599, 0.612, 0.405],
                    [0.511, 0.637, 0.411],
                ],
            ]
        ) * [s, 1, 1]
        jamb = q.copy()
        jamb[0, :, 2] -= 0.017
        jamb[1, :, 2] += 0.017
        jamb[:, 0, 1] -= 0.013
        inner = q - normal * 0.038
        skin(leaf, m, q, s < 0)
        skin(leaf, leather, inner, s > 0)

        def border(g):
            return np.vstack([g[0, ::-1], g[1]])

        skin(leaf, m, [border(inner), border(q)], s > 0)
        stop = returned(a, m, border(jamb), -0.085 * normal, s < 0)
        inner_stop=stop.copy()
        inner_stop[:5,2]+=.039
        inner_stop[5:,2]-=.038
        inner_stop[4:6,1]+=.029
        skin(a,soot,[stop,inner_stop])
        for side, station in enumerate([i, j]):
            sill = p[station, 4:8] * [s, 1, 1]
            pts = np.vstack([sill[0], (sill[0] + sill[1]) * 0.5, sill[1:]])
            skin(a, m, [pts, jamb[side]], flip=(s < 0) ^ (side == 1))
        out = p[i : j + 1, 4] * [s, 1, 1]
        base = np.linspace(jamb[0, 0], jamb[1, 0], len(out))
        skin(a, m, np.stack([out, base], axis=1), s < 0)
        block(a, m, (s * 0.588, 0.172, 0.081), (0.086, 0.066, 0.788), 0.019)
        a.box(soot, (s * 0.489, 0.187, 0.014), (0.168, 0.063, 0.723))
        high_f = np.array([s * 0.377, 0.828, 0.146])
        high_b = np.array([s * 0.374, 0.829, 0.502])
        low_f, low_b = q[:, -1]
        a.cockpit[s] = [
            jamb[0, -1],
            high_f - 0.016 * Z,
            jamb[1, -1],
            high_b + 0.016 * Z,
        ]
        corners = (
            [low_b, low_f, high_f, high_b] if s > 0 else [low_f, low_b, high_b, high_f]
        )
        front_glass(leaf, m, corners, normal, 0.017, 0.024, 0.038)
        # Pearl flash follows the flare. Its last tip is on the fixed intake,
        # with a clear break at the trailing edge when the door is shut.
        stripe = np.array(
            [
                [-0.276, 0.246],
                [0.131, 0.325],
                [0.372, 0.481],
                [0.386, 0.586],
                [0.132, 0.576],
                [-0.146, 0.372],
            ]
        )
        z, y = stripe.T
        v = np.c_[
            s
            * (
                0.607
                - 0.095 * np.maximum(0.279 - y, 0)
                - 0.088 * np.maximum(y - 0.567, 0)
            ),
            y,
            z,
        ]
        leaf.mesh(
            chalk,
            v,
            np.tile(normal, (6, 1)),
            v[:, 1:],
            np.array([[0, 1, 5], [1, 4, 5], [1, 2, 4], [2, 3, 4]])[:, ::-s],
        )
        badge(
            leaf,
            gunlight,
            [s * 0.604, 0.554, 0.298],
            -s * Z,
            Y,
            0.122,
            0.022,
            0.01,
            0.009,
        )
        # Mirrors bolt to the leaf and both reflective backs follow the hinge.
        leaf.bar(
            ink, low_f + Z * 0.069 - Y * 0.009, (s * 0.616, 0.625, -0.249), 0.017, 6
        )
        block(leaf, rim_black, (s * 0.64, 0.637, -0.242), (0.131, 0.072, 0.097), 0.023)
        badge(
            leaf, gunlight, [s * 0.639, 0.636, -0.192], X, Y, 0.107, 0.051, 0.021, 0.007
        )
        upholstery(leaf, s, 0.541, 0.415, 0.013, 0.446, 0.223, rim_black)


def side_intake(a, s, b0, b1, t0, t1):
    """Press a solid black intake into the flying buttress of the engine bay."""

    # The back quarter in the die-cast reference is a louvred duct.
    # Roll the surround into the shoulder and cant its blades towards the cab.
    def sample(u, h, proud):
        lo = b0 * (1 - u) + t0 * u
        hi = b1 * (1 - u) + t1 * u
        p = lo * (1 - h) + hi * h
        return p + s * X * (0.012 * sin(pi * u) + proud) + Y * proud * 0.25

    def rim(x, y, proud):
        return np.array(
            [
                sample(u, h, proud)
                for u, h in (
                    (x, y + 0.067),
                    (x, 1 - y - 0.074),
                    (x + 0.032, 1 - y),
                    (0.48, 1 - y),
                    (1 - x - 0.041, 1 - y),
                    (1 - x, 1 - y - 0.081),
                    (1 - x, y + 0.113),
                    (1 - x - 0.036, y),
                    (0.46, y),
                    (x + 0.024, y),
                    (x, y + 0.067),
                )
            ]
        )

    outer = rim(0.011, 0.013, 0.003)
    fold = rim(0.071, 0.107, 0.019)
    seat = rim(0.084, 0.134, 0.015)
    inner = rim(0.102, 0.153, -0.001)
    skin(a, clementine, [outer, fold, seat], s < 0)
    skin(a, ink, [seat, inner], s < 0)
    # A bent backing plate follows the curve of the haunch.
    mid = sample(0.5, 0.53, -0.006)
    fan(a, soot, inner, mid, s * X)
    for u in np.linspace(0.148, 0.842, 8):

        def blade(h):
            return [
                sample(u + d, h, lift)
                for d, lift in (
                    (-0.021, -0.006),
                    (-0.012, 0.013),
                    (0.002, 0.016),
                    (0.021, 0.012),
                    (0.021, -0.007),
                )
            ]

        skin(a, ink, [blade(0.12), blade(0.87)], s > 0)


def quarterlights(a, s, a0, a1, b0, b1, t0, t1):
    """Fixed quarter lights and side air scoops stop at the two jambs."""
    m = clementine
    f, top, rear, tail = a.cockpit[s]
    # The triangular forward light on the fixed scuttle has its own bezel.
    points = np.array([f, a0, top]) if s > 0 else np.array([a0, f, top])
    mid = points.mean(axis=0)
    q = mid + (points - mid) * 0.696 - 0.006 * X * s
    q = np.vstack((q, q[0]))
    r = np.vstack((points, points[0]))
    skin(a, m, [r, q])
    # A thin pressed gasket fits the acute tips where round cord would pinch.
    bevel = q * 0.81 + r * 0.19
    skin(a, ink, [bevel, (bevel + q) * 0.5 + s * 0.006 * X, q])
    fan(a, pane, q, mid - 0.005 * X * s, s * X)
    skin(a, m, [[top, a0], [a1, a0 - 0.014 * Z]], s < 0)
    skin(a, m, [[tail + 0.015 * Y, top + 0.015 * Y], [b1, a1]], s < 0)
    skin(a, m, [[b0, rear], [b1, tail]], s < 0)
    # The door kicks outwards before it swings up. Recess the jamb
    # until the outer haunch clears the top rear corner of the glass.
    low = np.array([s * 0.522, 0.662, 0.514])
    high = np.array([s * 0.433, 0.867, 0.617])
    skin(a, m, [[b0, b1], [low, high]], s < 0)
    side_intake(a, s, low, high, t0, t1)
    for line in [[a0, a1, b1, high, t1, t0], [b0, b1], [a0, f], [b0, low, t0]]:
        tube(a, m, line, 0.015, 6)
    for line in [[f, top], [top + 0.015 * Y, tail + 0.015 * Y], [tail, rear]]:
        returned(a, m, line, -X * s * 0.055, s < 0)
    stop=np.array([f,top,tail,rear])-.063*s*X
    skin(a,soot,[stop + np.array([[0,0,-.016],[0,.024,-.017],
                                 [0,.024,.036],[0,0,.044]]),
                 stop + np.array([[0,-.012,.045],[0,-.019,.011],
                                  [0,-.019,-.017],[0,-.01,-.028]])])
    skin(
        a,
        m,
        [
            [b0, low, t0],
            [
                [0.596 * s, 0.627, 0.447],
                [0.602 * s, 0.641, 0.514],
                [0.631 * s, 0.687, 0.961],
            ],
        ],
        s > 0,
    )
    # Flush opening behind the sill with a set of small intake vanes.
    q = np.array(
        [
            [0.611, 0.236, 0.368],
            [0.611, 0.242, 0.519],
            [0.611, 0.43, 0.587],
            [0.611, 0.415, 0.456],
        ]
    ) * [s, 1, 1]
    a.plate(ink, *q[::-s])
    for t in [0.21, 0.42, 0.63, 0.84]:
        tube(
            a,
            gun,
            [
                q[0] * (1 - t) + q[3] * t + X * s * 0.004,
                q[1] * (1 - t) + q[2] * t + X * s * 0.004,
            ],
            0.006,
            5,
        )
    out = np.array(
        [[0.607, 0.493, 0.415], [0.61, 0.62, 0.436], [0.612, 0.64, 0.659]]
    ) * [s, 1, 1]
    fan(a, chalk, out[::s], out.mean(axis=0), s * X)


def access(a, p, zs, mask):
    # The clamshell and seven individual blades swing forward as one piece.
    # The outer buttresses and both spoiler uprights stay on the car.
    begin, end = zs.index(0.536), zs.index(1.174)
    mask[begin:end, 8:-8] = False
    m = clementine
    profile = np.array(
        [
            [0.538, 0.39, 0.61, 0.848],
            [0.592, 0.399, 0.615, 0.891],
            [0.64, 0.412, 0.618, 0.879],
            [0.731, 0.431, 0.641, 0.855],
            [0.889, 0.449, 0.646, 0.818],
            [1.035, 0.459, 0.637, 0.772],
            [1.095, 0.461, 0.622, 0.74],
            [1.173, 0.467, 0.623, 0.715],
            [1.248, 0.464, 0.618, 0.68],
            [1.29, 0.455, 0.611, 0.661],
        ]
    )
    cut = np.asarray(
        [
            [[x, h - 0.006, z] for x in [0.316, 0.29, -0.29, -0.316]]
            for z, w, l, h in profile[2:7]
        ]
    )
    for s in (-1, 1):
        rails = np.array(
            [
                [
                    [s * w, l, z],
                    [s * w, h - 0.032, z],
                    [s * (w - 0.027), h, z],
                    [s * 0.316, h - 0.006, z],
                ]
                for z, w, l, h in profile
            ]
        )
        skin(a, m, rails, s < 0)
        skin(a, m, [rails[0], rails[0] - 0.035 * Y - 0.017 * Z], s > 0)
    centre = np.array(
        [[[s * 0.316, h - 0.006, z] for s in [1, -1]] for z, w, l, h in profile]
    )
    skin(a, m, centre[:3])
    skin(a, m, centre[6:])
    # Metal turned down around a slot in the casting. The engine is visible
    # through the louvers. Keep it even in the closed racing LOD.
    hinge = np.array([0, 0.867, 0.646])
    leaf = a.leaf("engine", "Engine cover", hinge, -X, np.deg2rad(63))
    for s in (-1, 1):
        q = np.array(
            [
                [[s * x, h - 0.003, z] for x in [0.306, 0.274]]
                for z, _, _, h in profile[2:7]
            ]
        )
        q[0] += Z * 0.012
        q[-1] -= Z * 0.012
        skin(leaf, m, q, flip=s < 0)
        skin(leaf, m, [q[:, 0], q[:, 0] - Y * 0.021], flip=s > 0)
        skin(leaf, ink, [q[:, 1], q[:, 1] - Y * 0.021], flip=s < 0)
        skin(leaf, m, q - 0.021 * Y, s > 0)
        # Turn both ends of each louvre rail back to the inner skin.
        for j in (0, -1):
            skin(leaf, m, [q[j], q[j] - Y * 0.021], (s < 0) ^ (j == 0))
        inset_hinge(a, leaf, s * 0.29, Z * 0.011, -Z * 0.015 + Y * 0.012)
    for z in np.linspace(0.683, 1.049, 7):
        y = np.interp(z, profile[:, 0], profile[:, 3])
        # Each blade is a closed stamped strip. Leave a line of sight under
        # its rolled forward edge. No solid blocked-out cowl underneath.
        section = [
            (-0.008, -0.031),
            (0.027, -0.031),
            (0.031, -0.018),
            (-0.003, 0.033),
            (-0.014, 0.033),
        ]
        line = np.array(
            [[[s * 0.281, y + h, z + offset] for h, offset in section] for s in [-1, 1]]
        )
        for i, mat in enumerate((base, gun, ink, base)):
            leaf.plate(mat, line[0, i], line[0, i + 1], line[1, i + 1], line[1, i])
        leaf.plate(iron, line[0, -1], line[0, 0], line[1, 0], line[1, -1])
        for r, s in zip(line, (-1, 1)):
            fan(leaf, rim_black, r[::s], r.mean(axis=0), X * s)
    well(a, edge(cut), -0.032 * Y, 0.279, gun, 0.188)
    block(a, iron, (0, 0.542, 0.856), (0.331, 0.213, 0.306), 0.031)
    # A transverse motor. Ribbed twin red cam covers either side of the
    # aluminium plenum, six braided leads, inlet trumpets, black hoses.
    block(a, gunlight, [0, 0.655, 0.84], (0.134, 0.071, 0.319), 0.026)
    for s in (-1, 1):
        x = 0.144 * s
        block(a, rouge, [x, 0.648, 0.847], (0.127, 0.074, 0.344), 0.033)
        a.box(nick, [x, 0.684, 0.849], (0.061, 0.007, 0.202))
        for t in [-0.027, -0.009, 0.009, 0.027]:
            a.inside.box(iron, [x + t, 0.689, 0.845], (0.008, 0.006, 0.183))
        for j in [-1, 0, 1]:
            z = 0.846 + j * 0.101
            tube(
                a.inside,
                chrome,
                [
                    [0, 0.665, z],
                    [0.042 * s, 0.713, z],
                    [0.088 * s, 0.713, z],
                    [0.106 * s, 0.661, z],
                ],
                0.014,
                6,
            )
            tube(
                a.inside,
                wire,
                [
                    [x, 0.679, z],
                    [0.198 * s, 0.696, z],
                    [0.229 * s, 0.655, z + 0.049],
                    [0.207 * s, 0.582, 0.997],
                ],
                0.007,
                5,
            )
        block(a.inside, gun, [s * 0.172, 0.486, 0.859], (0.127, 0.291, 0.324), 0.018)
        stud(a.inside, chrome, [x, 0.685, 0.709], Y, 0.022, 0.011, 9)
        tube(
            a.inside,
            ink,
            [
                [0.206 * s, 0.561, 0.717],
                [0.216 * s, 0.605, 0.736],
                [0.246 * s, 0.613, 0.851],
                [0.226 * s, 0.571, 0.926],
            ],
            0.019,
            7,
        )
