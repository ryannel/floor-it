"""Grape Stomper. Deep arched doors, a tilting gate and a two-tone bonnet."""

from coachwork import *


def flatbed(a):
    # The lamp housings stand on the fixed corner posts. A drop gate sits
    # between them and turns parallel to the seven stamped ribs of the bed.
    block(a, plum, (0.0, 1.452, 0.33), (0.996, 0.309, 0.062), 0.026)
    block(a, plum, (0.0, 1.599, 0.335), (1.059, 0.042, 0.093))
    block(a, plum, (0.0, 1.218, 1.379), (0.875, 0.213, 0.096))
    pivot = np.array([0.0, 1.343, 1.446])
    gate = a.leaf("tailgate", "Tailgate", pivot, X, np.deg2rad(90))
    block(gate, plum, (0.0, 1.469, 1.398), (0.783, 0.265, 0.074), 0.027)
    badge(gate, plum, [0, 1.466, 1.434], X, Y, 0.716, 0.202, 0.028, 0.012)
    badge(gate, plum, [0, 1.47, 1.446], X, Y, 0.638, 0.122, 0.022, 0.009)
    badge(gate, chrome, [0, 1.559, 1.445], X, Y, 0.149, 0.024, 0.011, 0.012)
    block(gate, plum, (0.0, 1.609, 1.396), (0.787, 0.034, 0.098))
    for i in [-1, 1]:
        pin(a, pivot + X * i * 0.319, X, 0.012, 0.121)
        gate.box(
            gunlight,
            pivot + X * i * 0.318 + Y * 0.036 - Z * 0.014,
            (0.059, 0.031, 0.023),
        )
        gate.box(plum, (i * 0.231, 1.466, 1.354), (0.03, 0.176, 0.02))
        a.box(gun, (i * 0.319, 1.324, 1.433), (0.12, 0.026, 0.031))
        # Stop blocks meet the gate at either end of its arc.
        a.box(plum, (i * 0.389, 1.465, 1.314), (0.059, 0.25, 0.056))


def power_wagon(a, zs, widths, ys):
    # One continuous pressing divided at two longitudinal ribs. Turn the
    # central lavender section into a real lid in the high arched bonnet.
    t = np.array(
        [
            0,
            0.27,
            0.54,
            0.81,
            1.15,
            1.37,
            pi * 0.5,
            pi - 1.37,
            pi - 1.15,
            pi - 0.81,
            pi - 0.54,
            pi - 0.27,
            pi,
            pi + 0.442,
            pi + 0.839,
            1.5 * pi,
            2 * pi - 0.839,
            2 * pi - 0.442,
            2 * pi,
        ]
    )

    def curve(x):
        return np.where(abs(x) < 1.0e-10, 0, np.sign(x) * abs(x) ** (2 / 3.78))

    p = np.asarray(
        [
            np.c_[
                w * curve(np.cos(t)),
                1.177 + 0.5 * (h - 1.177) * (1 + curve(np.sin(t))),
                np.full(len(t), z),
            ]
            for z, w, h in zip(zs, widths, ys)
        ]
    )
    # Keep the underside and front crown intact. The lavender insert spans
    # stations 4..8. The chrome spine is broken at both shut lines.
    front, last = 2, 8
    mask = np.ones((len(zs) - 1, len(t) - 1), bool)
    violet = np.zeros_like(mask)
    mask[front:last, 4:8] = False
    violet[:, 4:8] = True
    uv = paint_uv(p)
    a.grid(plum, p, uv, cells=mask & ~violet)
    a.grid(lilac, p, uv, cells=mask & violet)
    for i in [0, -1]:
        fan(
            a,
            plum,
            p[i, ::-1] if i == 0 else p[i],
            p[i, :-1].mean(axis=0),
            -Z if i == 0 else Z,
        )
    cut = p[front : last + 1, 4:9]
    hinge = cut[-1, 2] + Y * 0.002
    door = lid(a, lilac, cut, hinge, X, 65)
    well(a.inside, edge(cut), -0.033 * Y, 1.325, iron, 0.096)
    motor(a.inside, [0, 1.537, -0.972], 0.793, lilac, True)
    # A chrome binding above the detachable section; its curved ends belong
    # to the fixed cowl and grille. A pair of hinge stays connects to the same pin.
    for obj, centre in [
        (door, inset_grid(cut, 0.009)[:, 2]),
        (a, p[: front + 1, 6]),
        (a, p[last:, 6]),
    ]:
        path = centre.copy()
        path[0] += unit(path[1] - path[0]) * 0.009
        path[-1] += unit(path[-2] - path[-1]) * 0.009
        tube(obj, bright, path + Y * 0.007, 0.011, 5)
    for s in (-1, 1):
        pin(a.inside, hinge + X * 0.165 * s, X, 0.007, 0.062)
        a.inside.box(
            gun, hinge + X * s * 0.165 - Y * 0.042 + Z * 0.02, (0.049, 0.082, 0.038)
        )
        door.inside.box(
            chrome, hinge + X * s * 0.165 - Y * 0.018 - Z * 0.063, (0.029, 0.015, 0.087)
        )
        a.inside.box(iron, [s * 0.164, 1.405, -0.987], [0.046, 0.139, 0.199])
        tube(
            a.inside,
            wire,
            [
                [s * 0.122, 1.43, -0.934],
                [s * 0.159, 1.494, -0.862],
                [s * 0.169, 1.484, -0.784],
                [s * 0.148, 1.447, -0.763],
            ],
            0.013,
            5,
        )
        block(a.inside, gun, [s * 0.138, 1.424, -0.789], (0.085, 0.096, 0.073), 0.014)


def stepside(a):
    # Sills below the doorway. Two bulkheads locate the upholstered tub
    # without any material passing across the door opening.
    block(a, plum, (0.0, 1.091, -0.151), (0.71, 0.194, 0.82), 0.046)
    block(a, plum, (0.0, 1.395, -0.55), (1.107, 0.436, 0.119), 0.035)
    block(a, plum, (0.0, 1.383, 0.245), (1.129, 0.462, 0.11), 0.041)
    a.sash = {}
    # z changes with height to step the leading edge around the front arch.
    levels = np.array(
        [1.088, 1.11, 1.174, 1.266, 1.343, 1.412, 1.47, 1.534, 1.572, 1.593]
    )
    cut = np.array(
        [-0.103, -0.129, -0.14, -0.171, -0.217, -0.281, -0.342, -0.398, -0.429, -0.446]
    )
    back = np.array(
        [0.079, 0.104, 0.119, 0.123, 0.123, 0.123, 0.123, 0.123, 0.123, 0.123]
    )
    side = np.array(
        [0.608, 0.631, 0.641, 0.641, 0.641, 0.641, 0.641, 0.64, 0.631, 0.585]
    )
    for s in (-1, 1):
        key = side_key(s)
        pivot = np.array([0.666 * s, 1.456, -0.331])
        axis = Y - s * X * 0.118 - Z * 0.367
        leaf = a.leaf(key, key.title() + " door", pivot, s * axis, np.deg2rad(63))
        p = np.stack([np.c_[s * side, levels, z] for z in [cut, back]])
        jamb = p.copy()
        jamb[0, :, 2] -= 0.013
        jamb[1, :, 2] += [
            0.035,
            0.028,
            0.021,
            0.015,
            0.013,
            0.012,
            0.012,
            0.012,
            0.012,
            0.012,
        ]
        jamb[:, 0, 1] -= 0.011
        # The little truck has a compound-curved wing covering its front
        # wheel. Above it the verge becomes a single diagonal A-post.
        for j in [0, 1]:
            end = jamb[j].copy()
            end[:, 0] *= 0.884
            end[:, 2] = (-0.57, 0.276)[j]
            if not j:
                end[:4, 2] = [-0.172, -0.192, -0.203, -0.313]
            skin(a, plum, [end, jamb[j]], flip=(s < 0) ^ (j == 1))
            returned(a, plum, jamb[j], -X * s * 0.108, flip=(s > 0) ^ (j == 1))
        skin(leaf, plum, p, s < 0)
        skin(leaf, leather, p - X * s * 0.046, s > 0)
        rim = np.concatenate([p[0, ::-1], p[1]])
        skin(leaf, plum, [rim - X * s * 0.046, rim], s > 0)
        low_f, low_b = p[:, -1]
        high_f = np.array([s * 0.473, 1.949, -0.326])
        high_b = np.array([s * 0.473, 1.949, 0.107])
        corners = (
            [low_b, low_f, high_f, high_b] if s > 0 else [low_f, low_b, high_b, high_f]
        )
        front_glass(leaf, lilac, corners, s * X, 0.034, 0.038, 0.046)
        a.sash[s] = (jamb[0, -1], jamb[1, -1], high_f - 0.016 * Z, high_b + 0.016 * Z)
        upholstery(leaf, s, 0.566, 1.404, -0.028, 0.208, 0.229)
        badge(
            leaf,
            chrome,
            [s * 0.636, 1.532, 0.039],
            -Z * s,
            Y,
            0.116,
            0.029,
            0.012,
            0.018,
        )
        # One small bolt stamp is centred on each door. Keep both of its
        # pointed ends within the arch relief and off the step board below.
        centre = np.array([s * 0.644, 1.339, -0.036])
        coords = np.array(
            [
                (0.142, 0.179),
                (-0.012, 0.179),
                (-0.134, 0.025),
                (0.007, 0.025),
                (-0.115, -0.195),
                (0.161, 0.059),
                (0.021, 0.059),
            ]
        ) * [0.864, 0.928]
        pts = centre - s * Z * coords[:, :1] + Y * coords[:, 1:]
        ids = np.array([[0, 1, 6], [1, 2, 3], [1, 3, 6], [3, 4, 5], [5, 6, 3]])
        leaf.mesh(chalk, pts, np.broadcast_to(s * X, pts.shape), coords, ids)
        for t in [-0.049, 0.077]:
            c = pivot + axis * t
            pin(a.inside, c, axis, 0.01, 0.054)
            leaf.inside.bar(
                gunlight, c + 0.021 * Z, c - 0.053 * s * X + 0.114 * Z, 0.009, 5
            )
        block(a, plum, (s * 0.533, 1.012, -0.029), (0.211, 0.112, 0.459), 0.033)
        a.box(chrome, (s * 0.624, 0.998, 0.009), (0.127, 0.04, 0.411))


def stepside_posts(a, s, p):
    f, b, top, tail = a.sash[s]
    for corner, base, under, roof in [(p[0], f, top, p[1]), (b, p[3], p[2], tail)]:
        skin(a, lilac, [[base, corner], [under, roof]], s < 0)
    skin(a, lilac, [[tail + 0.026 * Y, top + 0.026 * Y], [p[2], p[1]]], s < 0)
    for ends in [[f, top], [top + 0.026 * Y, tail + 0.026 * Y], [tail, b]]:
        returned(a, lilac, ends, -X * s * 0.076, s < 0)
    tube(a, lilac, [p[0], p[1], p[2], p[3]], 0.026, 7)
    a.box(leather, (s * 0.514, 1.506, 0.192), (0.036, 0.163, 0.077))
    # Front and rear cabin rails are welded to the shell.
    tube(a, plum, [p[0], f], 0.024, 6)
    tube(a, plum, [b, p[3]], 0.023, 6)
