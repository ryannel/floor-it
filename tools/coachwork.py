"""Panel dies and interiors. In this shop the glazing belongs to its own opening.

The reference provides measurements. Every aperture has a rim, a separate
closure shown in the assembled position, and a hard stop measured in degrees.
The same leaves go to the rig, the bench and the closed racing LOD.
"""

from foundry import *
from io import BytesIO
from thrum_pipeline.asset.fabrication.hinges import Mechanism

saddle = sw("Chestnut vinyl", 0x84442B, 0.518)
piping = sw("Tobacco piping", 0xC18549, 0.418)
iron = sw("Grey iron", 0x595456, 0.569, 0.471)
brass = sw("Warm brass", 0xDB953D, 0.311, 0.736)
wire = sw("Woven insulation", 0x982617, 0.36)
carton = sw("Parcel card", 0xC69154, 0.721)
twine = sw("Parcel string", 0xF5D994, 0.697)
soot = sw("Joint rubber", 0x18161A, 0.714, two_sided=True)
felt = sw("Felt lining", 0x383337, 0.89)
blue_wire = sw("Blue cable", 0x125772, 0.482)
seal_red = sw("Sealing wax", 0xBD3029, 0.378)


def finished(a):
    closed = a.sample(details=False)
    closed.mechanism = a
    closed.dial_centres = a.dial_centres
    return closed


def side_key(s):
    return "left" if s < 0 else "right"


def edge(q):
    """CCW boundary of a grid whose outside normal is column x row."""
    return np.concatenate([q[0, :-1], q[:-1, -1], q[-1, :0:-1], q[::-1, 0]])


def paint_uv(points):
    d = np.linalg.norm(np.diff(points, axis=1), axis=2).mean(axis=0).cumsum()
    t = np.linalg.norm(np.diff(points, axis=0), axis=2).mean(axis=1).cumsum()
    return np.stack(np.meshgrid(np.r_[0, d] / 1.479, np.r_[0, t] / 1.443), axis=-1)


def skin(a, mat, p, flip=False):
    p = np.asarray(p)
    a.grid(mat, p, paint_uv(p), flip=flip, crease=np.deg2rad(86.0))


def wheelhouse(a, d, side, z, lip, sill, *, depth, top, trim=None):
    """Return a wing to the chassis around the spring seat and axle.

    The input runs from the leading to the trailing edge. The wheel sees
    the underside of the arch, the cabin sees the other side of the press.
    Draw the tower inboard of the swept tyre shoulder.
    """
    lip = np.asarray(lip)
    if lip[0, 1] > sill + .001:
        lip = np.vstack([[lip[0,0], sill, lip[0,2]], lip])
    if lip[-1, 1] > sill + .001:
        lip = np.vstack([lip, [lip[-1,0], sill, lip[-1,2]]])
    cap = lip.copy()
    cap[:, 0] = side * (d.pin_x() + 1.48 * d.axle)
    span = np.maximum(0, abs(cap[:, 2] - z) - 1.6 * d.axle)
    crown = top - 1.58 * span
    cap[:, 1] += np.maximum(crown-cap[:, 1], 0) * np.clip(1.7-span/0.119, 0, 1)
    inner = cap.copy()
    inner[:, 0] = side * depth
    skin(a, base, [inner, cap, lip], side > 0)
    # A folded wall at the back of the recess keeps the links outboard
    # of the bulkhead. Extend to the floor even on high-waisted bodies.
    centre = [side * depth, (sill + top) * 0.5, z]
    fan(a, base, inner, centre, side * X)
    if trim is not None:
        skin(a, trim, [inner, cap, lip], side < 0)
        fan(a, trim, inner, centre, -side * X)


def returned(a, m, line, direction, flip=False):
    """Turn a shut face and fit a rubber lip behind the opening."""
    delta = np.asarray(direction)
    q = np.asarray(line)
    skin(a, m, [q, q + 0.62 * delta], flip)
    a.grid(soot, [q + 0.62 * delta, q + delta], flip=flip)
    return q + delta


def pin(a, p, d, r=0.013, h=0.091):
    d = unit(d)
    a.bar(gunlight, p - h * 0.5 * d, p + h * 0.5 * d, r, 8)
    for t in (-1, 1):
        a.bar(chrome, p + t * h * 0.238 * d, p + t * h * 0.473 * d, r * 1.14, 8, False)


def inset_hinge(
    a, leaf, station, tongue, foot=None, *, radius=0.0024, half=0.006, live=False
):
    """Fit a pin in the seam between two folded edges, on the rotation axis.

    The stationary fork carries the axle. The panel owns the hollow sleeve
    between its ears. Keep fittings on the racing mesh only for parts
    that can still swing while driving.
    """
    fixed, moving = (a, leaf) if live else (a.inside, leaf.inside)
    axis = leaf.hinge.turns[0].axis
    c = leaf.hinge.pivot + station * axis
    foot = -tongue if foot is None else foot
    r = radius
    end = 1.5 * half + 0.0005
    fixed.bar(gun, c - end * axis, c + end * axis, 0.45 * r, 6, False)
    bore = 0.65 * r
    turn(moving, iron, c, [
        (-half, r), (half, r), (half, bore), (-half, bore), (-half, r)
    ], axis, 6)

    def tab(part, center, delta, width, start, thickness):
        span = delta - axis * np.dot(delta, axis)
        direction = unit(span)
        frame = [axis, direction, np.cross(axis, direction)]
        part.box(iron, center + (span + direction * start) / 2,
                 (width, np.linalg.norm(span) - start, thickness), frame)

    tab(moving, c, tongue, 1.8 * half, 0.8 * r, r)
    for sign in (-1, 1):
        tab(fixed, c + sign * end * axis, foot, half, -0.75 * r, 1.7 * r)


def cushion_y(k, y):
    # The seat cushion sits below the waist. Leave space under the wheel.
    return y - [0.241, 0.219, 0.129, 0.156, 0.162, 0.129][k]


def cabin_floor(a, k, w, front, back, y, z, spacing):
    # Recessed footwell and the visible pair of kick panels. The seat runners
    # have a crossmember under each cushion, right down to the undertray.
    f = [0.354, 0.304, 0.0, 1.24, 0.249][k]
    rear = [0.543, 0.309, 0.0, 0.282, 0.448][k]
    deep = a.inside
    # Keep both the floor and its riser inside the tyre envelope at full
    # compression. Outer foot boards only exist between the two arches.
    low_z, high_z, width = [
        (-0.309, 0.449, 0.345),
        (-0.502, 0.309, 0.282),
        (0, 0, 0),
        (-0.417, 0.209, 0.366),
        (-0.34, 0.42, 0.242),
    ][k]
    a.box(base, [0, f - 0.022, (front + rear) * 0.5], [width * 2, 0.039, rear - front])
    for s in (-1, 1):
        reach = w * 0.923
        a.box(
            base,
            [s * (width + reach) * 0.5, f - 0.022, (low_z + high_z) * 0.5],
            [reach - width, 0.039, high_z - low_z],
        )
        a.box(
            soot,
            [s * (width + reach) * 0.5, 0.5 * (y + f) - 0.091, low_z + 0.022],
            [reach - width, y - f - 0.184, 0.043],
        )
        a.box(
            soot,
            [s * (width - 0.012), 0.5 * (y + f) - 0.091, (front + low_z) * 0.5],
            [0.019, y - f - 0.184, low_z - front],
        )
        p = s * spacing
        size = [0.932, 0.867, 0.0, 0.711, 0.674][k]
        top = cushion_y(k, y) - 0.05 * size
        deep.box(
            gun, (p, top - 0.026, z - 0.154 * size), (0.403 * size, 0.062, 0.312 * size)
        )
        for t in (-1, 1):
            xx = p + t * 0.162 * size
            deep.box(
                iron, [xx, f + 0.028, z - 0.168 * size], [0.033, 0.048, 0.412 * size]
            )
            deep.box(
                gunlight,
                [xx, f + 0.049, z - 0.166 * size],
                [0.027, 0.023, 0.386 * size],
            )
            for i in (-1, 1):
                pa = np.array([xx, f + 0.053, z - (0.164 + 0.096 * i) * size])
                pb = np.array([xx, top - 0.045, z - (0.164 - 0.093 * i) * size])
                deep.bar(rim_black, pa, pb, 0.016, 5, False)
            stud(deep, chrome, (pa + pb) * 0.5, s * X, 0.014, 0.026, 7)
        # Webbing continues from the seat to the upper bulkhead.
        if k < 2:
            belt = np.array(
                [p + s * size * 0.204, cushion_y(k, y) + size * 0.122, z + 0.043]
            )
            tube(
                deep,
                ink,
                [belt, belt + Y * 0.133 + Z * 0.069, belt + Y * 0.19 + Z * 0.113],
                0.012,
                5,
            )

        if s < 0:
            for j in range(3):
                x = -width + 0.053 + 0.075 * j
                deep.bar(
                    gun,
                    [x, f + 0.186, front + 0.013],
                    [x, f + 0.084, front + 0.129],
                    0.008,
                    5,
                    False,
                )
                deep.box(
                    rim_black,
                    [x, f + 0.08, front + 0.129],
                    [0.061, 0.074, 0.022],
                    rot_x(-0.337),
                )
    a.box(
        base,
        (0, 0.5 * (y + f) - 0.059, front + 0.005),
        (width * 2, y - f - 0.099, 0.039),
    )
    if k != 1:
        # Button's rear bulkhead turns inward at the rear wheel tubs. With
        # only one rear tyre lifted the roll carries that tyre further inboard
        # and further forward than a level full-compression test predicts.
        span = 2 * width if k == 0 else w * 1.66
        a.box(base, (0, 0.5 * (y + f) - 0.056, rear), (span, y - f - 0.103, 0.046))
    block(
        a,
        leather,
        (0, 0.5 * (y + f) - 0.103, z - 0.177),
        (0.137, y - f - 0.186, 0.443),
        0.036,
    )
    if k < 2:
        # Fixed side liners stop at the B-post. They must never bridge a doorway.
        end = (0.352, 0.049)[k]
        for s in (-1, 1):
            a.box(
                leather,
                (s * (w - 0.036), y - 0.107, (end + back) / 2 + 0.021),
                (0.046, 0.188, back - end - 0.042),
            )
        if k == 0:
            a.box(carpet, (0, y - 0.241, 0.727), (0.814, 0.134, 0.424))
            a.box(base, (0, 0.573, 0.577), (0.727, 0.431, 0.091))
        else:
            block(a, leather, (0, 0.593, 0.295), (0.974, 0.526, 0.053), 0.019)


def motor(a, c, scale=1.0, colour=turquoise, v=False):
    """A small, serviceable block. All hoses end at sockets or bosses.
    c is the air cleaner top. The block hangs down from that datum."""
    sub = Assembly("Motor")
    block(sub, iron, (0, -0.183, 0), (0.337, 0.203, 0.216), 0.024)
    block(sub, gun, (0, -0.29, 0), (0.292, 0.067, 0.177), 0.016)
    # Ribbed rocker cover, cap, four plugs and the ignition rail.
    for sign in [1, -1] if v else [1]:
        z = sign * (0.091 if v else 0.046)
        block(sub, colour, (0, -0.082, z), (0.371, 0.096, 0.112), 0.031)
        for t in [-0.025, 0, 0.025]:
            sub.box(gunlight, (0.041, -0.033, z + t), (0.211, 0.006, 0.007))
        stud(sub, gunlight, [-0.139, -0.04, z], Y, 0.029, 0.019, 10)
        stud(sub, gun, [-0.139, -0.022, z], Y, 0.019, 0.005, 8)
        for j in range(4):
            x = -0.117 + j * 0.078
            stud(sub, porcelain, [x, -0.104, sign * 0.109], Z * sign, 0.012, 0.02, 6)
            tube(
                sub,
                wire,
                [
                    [x, -0.104, sign * 0.128],
                    [x, -0.125, sign * 0.144],
                    [x + 0.026, -0.175, sign * 0.152],
                    [0.127, -0.188, sign * 0.152],
                ],
                0.007,
                5,
            )
    sub.bar(gun, [0.115, -0.188, 0.152], [0.187, -0.188, 0.152], 0.023, 8)
    # Pancake air filter, brass wing nut and a pair of clamped coolant hoses.
    q = X * 0.012 - Z * (0.093 if not v else 0)
    turn(
        sub,
        ink,
        q,
        [
            (-0.123, 0),
            (-0.116, 0.073),
            (-0.072, 0.083),
            (-0.054, 0.107),
            (-0.024, 0.107),
        ],
        Y,
        16,
    )
    turn(
        sub,
        chrome,
        q,
        [(-0.035, 0.112), (-0.019, 0.113), (-0.011, 0.095), (-0.009, 0)],
        Y,
        16,
    )
    stud(sub, brass, q - 0.01 * Y, Y, 0.016, 0.009, 7)
    for s in (-1, 1):
        p = np.array([s * 0.163, -0.154, 0.019])
        end = np.array([s * 0.238, -0.172, -0.127])
        tube(
            sub,
            rim_black,
            [p, p + s * 0.064 * X + 0.04 * Y, end + 0.067 * Y, end - 0.031 * Y],
            0.021,
            6,
        )
        sub.bar(brass, end - 0.013 * Y, end + 0.002 * Y, 0.023, 7, False)
        sub.bar(iron, end - 0.028 * Y, end - 0.05 * Y, 0.032, 8)
        sub.box(gun, [s * 0.207, -0.232, -0.014], [0.106, 0.054, 0.306])
    # Cast radiator, a pair of brass tanks and a toothed belt end.
    sub.box(ink, (0, -0.165, -0.195), (0.442, 0.132, 0.029))
    for j in range(9):
        sub.box(gunlight, (-0.193 + j * 0.049, -0.165, -0.176), (0.007, 0.126, 0.011))
    sub.box(iron, (0, -0.093, -0.195), (0.473, 0.032, 0.041))
    stud(sub, brass, [0.19, -0.082, -0.195], Y, 0.021, 0.015, 8)
    for z in (-0.034, 0.046):
        stud(sub, gunlight, [-0.172, -0.159, z], -X, 0.032, 0.028, 8)
        stud(sub, gun, [-0.2, -0.159, z], -X, 0.015, 0.007, 7)
    a.join(sub, c, np.eye(3) * scale)


def well(a, outline, down, bottom, m=base, bead=0.019, *, floor_width=1.0):
    """A recess bounded by a folded edge, a smaller inner lip and a tray."""
    q = np.asarray(outline)
    p = q + down
    centre = p[:-1].mean(axis=0)
    lip = centre + (p - centre) * (1 - bead)
    skin(a, m, [p, q])
    a.grid(soot, [p, lip])
    low = lip.copy()
    low[:, 0] = centre[0] + (lip[:, 0] - centre[0]) * floor_width
    low[:, 1] = bottom
    a.grid(m, [lip, low])
    fan(a, carpet, low, np.mean(low[:-1], axis=0), Y)


def inset_grid(q, amount):
    """Move each free edge by an absolute amount within the local sheet."""
    p = q.copy()
    for i, axis in enumerate((0, 1)):
        for end, j in [(0, 1), (-1, -2)]:
            v = np.take(q, j, axis=axis) - np.take(q, end, axis=axis)
            ix = [slice(None)] * 3
            ix[axis] = end
            p[tuple(ix)] += unit(v) * amount
    return p


def lid(
    a,
    m,
    opening,
    hinge,
    axis,
    angle=63,
    key="bonnet",
    label="Bonnet",
    striped=False,
    depth=0.016,
    gap=0.008,
):
    leaf = a.leaf(key, label, hinge, axis, np.deg2rad(angle))
    q = inset_grid(opening, gap)
    if striped:
        stripes = np.zeros((len(q) - 1, len(q[0]) - 1), bool)
        stripes[:, [2, -3]] = True
        uv = paint_uv(q)
        leaf.grid(porcelain, q, uv, cells=stripes)
        leaf.grid(m, q, uv, cells=~stripes)
    else:
        skin(leaf, m, q)
    outline = edge(q)
    skin(leaf, m, [outline - depth * Y, outline])
    skin(leaf.inside, m, q - depth * Y, True)
    # Follow the same curved grid as the die. Scaling x and z about the
    # centre would leave a floating hoop inside a barrel-shaped bonnet.
    inner = q.copy()
    for j in (0, -1):
        next = 1 if j == 0 else -2
        inner[j] = 0.5 * (q[j] + q[next])
    for j in (0, -1):
        next = 1 if j == 0 else -2
        inner[:, j] = 0.5 * (inner[:, j] + inner[:, next])
    tube(leaf.inside, iron, edge(inner) - Y * (depth + 0.001), 0.006, 5)
    return leaf


def small_bonnet(a, k, hole):
    m = finish[k]
    y = hole[-1, :, 1].max()
    h = Y * (y - (0.0085 if k else 0.0065)) + Z * (hole[-1, 0, 2] - 0.0035)
    leaf = lid(a, m, hole, h, X, 65, striped=k == 0)
    well(a.inside, edge(hole), -0.036 * Y, 0.416, iron, 0.128)
    # The radiator cap just clears the underside at the lowest leading edge.
    motor(
        a.inside,
        [0, y - 0.174, h[2] - 0.241],
        0.912 if k == 0 else 0.781,
        rouge if k == 0 else butter,
    )
    # Pick up the cast block with two rubbers and complete a radiator loop.
    bay = a.inside
    for s in (-1, 1):
        block(bay, gun, (s * 0.201, 0.581, h[2] - 0.247), (0.061, 0.277, 0.162), 0.009)
        bay.box(iron, (s * 0.214, 0.536, h[2] - 0.238), (0.173, 0.061, 0.302))
        slot = h + X * s * 0.202 - 0.213 * Y - Z * 0.088
        block(bay, iron, slot, (0.112, 0.125, 0.11), 0.014)
        bay.box(gunlight, slot + 0.058 * Y, (0.141, 0.012, 0.129))
        path = [
            slot - 0.029 * Y,
            0.22 * s * X + Z * (h[2] - 0.13) + (y - 0.206) * Y,
            0.235 * s * X + Z * (h[2] - 0.232) + (y - 0.19) * Y,
            0.224 * s * X + Z * (h[2] - 0.326) + (y - 0.237) * Y,
            0.133 * s * X + Z * (h[2] - 0.31) + (y - 0.284) * Y,
        ]
        tube(bay, wire if s < 0 else ink, path, 0.0125, 6)
        for t in [-0.013, 0.018]:
            tube(
                bay,
                gunlight,
                [
                    slot + X * t + Y * 0.087,
                    slot + X * t + Y * 0.091 - Z * 0.06,
                    slot + X * t + Y * 0.089 - Z * 0.136,
                    slot + X * t + Y * 0.072 - Z * 0.164,
                ],
                0.005,
                5,
            )
        inset_hinge(a, leaf, s * 0.041, -Z * 0.006, radius=0.002)
        p = np.array([0.207 * s, y - 0.152, h[2] - 0.074])
        if s < 0:
            block(a.inside, base, p, (0.087, 0.078, 0.079), 0.008)
            for x, mat in [(-0.019, wire), (0.019, chrome)]:
                stud(a.inside, mat, p + 0.038 * Y + x * X, Y, 0.009, 0.014, 7)
        else:
            block(a.inside, chalk, p, (0.062, 0.081, 0.066), 0.008)
            stud(a.inside, blue_wire, p + 0.038 * Y, Y, 0.023, 0.013, 8)
    return leaf


def front_glass(leaf, m, corners, normal, margin=0.042, rad=0.037, depth=0.032):
    """Four stations define the *whole* light, from the waist to the roof.
    The frame returns around one uninterrupted piece of curved glass. The only
    rear seam is outside that frame, never through the middle of a pane.
    """
    outer = np.asarray(corners)
    w = (
        np.linalg.norm(outer[1] - outer[0]) + np.linalg.norm(outer[2] - outer[3])
    ) * 0.5
    h = (
        np.linalg.norm(outer[3] - outer[0]) + np.linalg.norm(outer[2] - outer[1])
    ) * 0.5

    def line(inset, height, r):
        xy = squircle(w - 2 * inset, h - 2 * inset, r, steps=2)
        u, v = (xy / [w, h] + 0.5).T[:, :, None]
        return (
            (1 - v) * ((1 - u) * outer[0] + u * outer[1])
            + v * ((1 - u) * outer[3] + u * outer[2])
            + normal * height
        )

    square = line(0, 0, 0.001)
    rail = line(margin, 0, rad + 0.013)
    bright = line(margin + 0.009, 0.003, rad + 0.007)
    shadow = line(margin + 0.019, -0.009, rad)
    inset = line(margin + 0.024, -0.016, rad - 0.003)
    q = np.array([square, rail])
    f = unit(outer[1] - outer[0])
    leaf.grid(m, q, np.stack((q @ f, -q @ Y), axis=-1) * 0.706)
    leaf.grid(gunlight, [rail, bright])
    leaf.grid(ink, [bright, shadow, inset])
    leaf.grid(
        leather, [inset, line(margin + 0.018, -depth, rad), square - normal * depth]
    )
    # Three returned sides. The bottom is welded to the door skin itself.
    skin(leaf, m, [square[:-1] - normal * depth, square[:-1]])
    fan(leaf, pane, inset, outer.mean(axis=0) - normal * 0.012, normal)
    return inset


def upholstery(leaf, s, x, y, z, width, height, colour=saddle):
    """Inner door card with armrest, pull, release lever and window crank."""
    p = np.asarray([s * x, y, z])
    q = leaf.inside
    block(q, colour, p, (0.039, height, width), 0.017)
    dx = -X * s
    q.box(
        leather,
        p + 0.023 * dx - 0.277 * height * Y,
        (0.011, 0.32 * height, width * 0.96),
    )
    q.box(piping, p + 0.023 * dx + 0.228 * height * Y, (0.009, 0.013, width * 0.919))
    block(q, leather, p + dx * 0.045 + Y * 0.013, (0.064, 0.051, width * 0.537), 0.018)
    q.box(
        gunlight,
        p + dx * 0.032 + Y * (0.33 * height) + Z * 0.19 * width,
        (0.021, 0.028, 0.157 * width),
    )
    w = p + dx * 0.019 + Y * (0.102 * height) - Z * 0.348 * width
    stud(q, chrome, w, dx, 0.022, 0.024, 8)
    arm = w + 0.035 * dx
    end = arm - 0.044 * Y - 0.032 * Z
    tube(q, gunlight, [arm, end], 0.009, 5)
    stud(q, gun, end, dx, 0.013, 0.028, 7)


def ticket(leaf, s, q):
    # Clip the printed roundel to the existing topology. Lift it just above
    # the paint. The door is barrelled and a flat quad floats at its edges.
    m = label("8", 0x181411, 0xFFEDC4, 256, True, weight=0.041)
    points = q.copy()
    # Restrict to a middle patch and pad the transparent border of the ink.
    m = replace_stamp(m)
    uv = (
        np.stack([-s * (points[:, :, 2] - 0.044), 0.608 - points[:, :, 1]], axis=-1)
        / 0.479
    )
    # Match the press's diagonal through each non-planar quad exactly.
    leaf.grid(m, points + s * 0.0029 * X, uv * 0.5 + 0.5,
              flip=s < 0, crease=np.deg2rad(86.0))


@memo(None)
def replace_stamp(m):
    from dataclasses import replace

    src = np.array(Image.open(BytesIO(m.diffuse)).convert("RGBA"))
    return replace(m, diffuse=encode(np.pad(src, ((128, 128), (128, 128), (0, 0)))))


def side_doors(a, k, p, samples, mask, first, last):
    """Cut from the actual arch ribs. Bend the leading edge around the tyre.
    No uncut skin remains behind the swinging door or its window."""
    m = finish[k]
    front, rear = [(-0.236, 0.352), (-0.442, 0.049)][k]
    znew = [
        [-0.236, -0.261, -0.296, -0.3455, -0.398, -0.429, -0.447, -0.455],
        [-0.442, -0.461, -0.493, -0.529, -0.566, -0.595, -0.607, -0.617],
    ][k]
    i, j = samples.index(front), samples.index(rear)
    # A radius around the two lower corners, clear of the mud flap. The
    # front jamb is sloped, becoming the A pillar at the window sill.
    for index, fz in enumerate(znew, 3):
        rz = rear - [0.023, 0.004, 0, 0, 0, 0, 0, 0][index - 3]
        ids = slice(first, last + 1)
        z = np.interp(
            samples[ids],
            [samples[first], front, rear, samples[last]],
            [samples[first], fz, rz, samples[last]],
        )
        # Keep the sheet continuous across the front arch. This is the
        # parameterisation of each existing row, never an offset shell.
        for axis in range(2):
            p[ids, index, axis] = np.interp(z, samples, p[:, index, axis])
        p[ids, index, 2] = z
        p[ids, -index - 1] = p[ids, index] * [-1, 1, 1]
    mask[i:j, 3:10] = False
    mask[i:j, -10:-3] = False
    # The moving upper frame has four corners shared with the skin. Hand
    # those points to the fixed post builder so it closes around the door.
    a.sash = {}
    a.rear_corners = {}
    for s in (-1, 1):
        window_m = m
        outline = p[i : j + 1, 3:11] * [s, 1, 1]
        q = outline.copy()
        q[0, :, 2] += 0.012
        q[-1, :, 2] -= 0.013
        q[:, 0, 1] += 0.011
        # The lower return of the front wing has a moulded radius.
        q[0, 0, 2] += 0.012
        q[-1, 0, 2] -= 0.012
        # The van's last sample is closer to the edge than the shut gap.
        # Fit the intermediate ribs inside the new outline so the metal
        # cannot double back round the corner under its own window.
        if k:
            t = (outline[..., 2] - outline[0, :, 2]) / (
                outline[-1, :, 2] - outline[0, :, 2]
            )
            q[..., 2] = (1 - t) * q[0, :, 2] + t * q[-1, :, 2]
        pivot = np.array(
            [s * 0.738, 0.62, -0.315] if not k else [s * 0.662, 0.56, -0.506]
        )
        axis = Y - Z * (0.27 if k else 0.303)
        # The bottom rail of the window and the paint share one sill.
        u = (q[:, -1:, 2] - q[0, -1, 2]) / (q[-1, -1, 2] - q[0, -1, 2])
        q[:, -1] = q[0, -1] * (1 - u) + q[-1, -1] * u
        key = side_key(s)
        leaf = a.leaf(
            key,
            key.title() + " door",
            pivot,
            axis * s,
            np.deg2rad(63 if k == 0 else 68),
        )
        skin(leaf, m, q, flip=s < 0)

        # One continuous shut face around the bottom and both vertical edges.
        def jamb(sheet):
            return np.concatenate([sheet[0, :0:-1], sheet[:-1, 0], sheet[-1]])

        lip = jamb(outline)
        dx = -X * s
        # A step at the rear of the opening gives clearance to the door card.
        closed = returned(a, m, lip, 0.078 * dx, flip=s > 0)
        stop = closed.copy()
        stop[:7,2] += .029
        stop[-7:,2] -= .029
        stop[7:-7,1] += .027
        skin(a, soot, [closed,stop])
        skin(leaf, m, [jamb(q) + dx * 0.038, jamb(q)], flip=s > 0)
        skin(leaf, leather, q + 0.038 * dx, flip=s > 0)
        # Sill, wheel-side jamb and rear quarter liner end at the reveal.
        inner = closed.copy()
        inner[:, 0] = s * np.minimum(np.abs(closed[:, 0]) - 0.023, (0.519, 0.457)[k])
        inner[:, 1] = np.maximum(inner[:, 1], (0.348, 0.301)[k])
        inner[:, 2] = np.clip(inner[:, 2], -0.289 if not k else -0.498, rear + 0.049)
        a.grid(leather, [closed, inner], flip=s > 0)
        if not k:
            ticket(leaf, s, q)
        hand = q[-1, 5] * 0.66 + q[-1, 4] * 0.34 - Z * 0.106 - s * X * 0.003
        badge(leaf, chrome, hand, -Z * s, Y, 0.149, 0.034, 0.016, 0.018, 2)
        upholstery(
            leaf,
            s,
            [0.643, 0.573][k],
            [0.565, 0.526][k],
            [0.044, -0.202][k],
            [0.493, 0.393][k],
            [0.399, 0.366][k],
        )
        for t in (-0.041, 0.041):
            inset_hinge(a, leaf, s * t, 0.012 * Z)
        a.rear_corners[s] = p[last, 10] * [s, 1, 1]
        high = (1.354, 1.22)[k]
        x = (0.502, 0.474)[k]
        low_f, low_b = q[0, -1], q[-1, -1]
        high_f = np.array([s * x, high, (-0.192, -0.406)[k]])
        high_b = np.array([s * (x + 0.004), high, rear - 0.018])
        a.sash[s] = (
            outline[0, -1],
            outline[-1, -1],
            high_f - 0.013 * Z,
            high_b + 0.018 * Z,
        )
        corners = (
            [low_b, low_f, high_f, high_b] if s > 0 else [low_f, low_b, high_b, high_f]
        )
        front_glass(
            leaf, window_m, corners, X * s, margin=0.032, rad=0.042, depth=0.038
        )
        # Reveal following the A and B pillars, backed by a dark weatherstrip.
        for col in [
            [outline[0, -1], high_f - 0.013 * Z],
            [high_b + 0.018 * Z, outline[-1, -1]],
        ]:
            returned(a, m, col, dx * 0.076, flip=s < 0)
        for start, end in [(first, i), (j, last)]:
            outer = p[start : end + 1, 10] * [s, 1, 1]
            inner = outer.copy()
            inner[:, 0] = (0.581, 0.523)[k] * s
            inner[:, 1] = (0.92, 0.836)[k]
            skin(a, m, [outer, inner], flip=s < 0)
            a.grid(ink, [inner, inner - Y * 0.058], flip=s < 0)


def side_posts(a, k, s, p):
    from cabin import window

    # Fixed A pillar and rear side glass, matching the free sash.
    m = finish[k]
    f, b, top, tail = a.sash[s]
    skin(a, m, [[f, p[0]], [top, p[1]]], s < 0)
    # Frame the top edge of the opening underneath the rain channel.
    skin(
        a,
        m,
        [
            [
                [s * x, y, z]
                for x, y, z in [
                    (abs(tail[0]), tail[1] + 0.014, tail[2]),
                    (abs(top[0]), top[1] + 0.014, top[2]),
                ]
            ],
            [p[5], p[1]],
        ],
        s < 0,
    )
    dx = -X * s
    returned(a, m, [top + 0.014 * Y, tail + 0.014 * Y], 0.076 * dx, s < 0)
    # Continuous inner window stop. The top rail and both upright
    # returns stay with the body when the glass swings away.
    stop = np.array([f,top,tail,b]) + dx*.062
    inward = stop + np.array([[0,0,.03],[0,-.023,.025],
                              [0,-.023,-.026],[0,-.012,-.028]])
    skin(a,soot,[stop + np.array([[0,0,-.004],[0,.016,-.009],
                                  [0,.016,.009],[0,-.016,.005]]),inward])
    v = tail.copy()
    v[1] = p[5][1] - 0.023
    q = [p[3], b, v, p[2]] if s > 0 else [b, p[3], p[2], v]
    window(a, q, m, frame=0.041, bow=0.014, blank=k == 1)
    tube(a, m, [p[0], p[1]], 0.03, 7)
    tube(a, m, [p[3], p[2]], 0.031, 7)
    tube(a, m, [b + Z * 0.017, v + Z * 0.019], 0.015, 6)
    tube(a, m, [b + Z * 0.027, p[3]], 0.026, 6)
    # The rear pillar rolls under the light and into the haunch.
    base = a.rear_corners[s]
    roll = p[3] - Y * 0.032 - X * s * 0.014
    lip = p[3] - Z * 0.083 - Y * 0.017
    skin(a, m, [[p[3], lip], [roll, base]], flip=s > 0)
    tube(a, m, [p[3], roll, base], 0.025, 7)
    tube(a, m, [p[1], p[5], p[2]], 0.032, 7)
    chip(a, [p[0] + s * X * 0.031, p[1] + s * X * 0.031], 31, 6, 0.004, s * X)


@memo(None)
def boot_paint():
    return worn("Lagoon", "paint", 0, 0x048995, stripes=True)


def closed_boot_uv(p):
    # All the brasswork and the lining are separate from this surface.
    # X here is measured on the car, before any hinge rotations.
    return np.asarray(p)[..., :2] * [0.689, -0.707] + [0.5, 0.76]


def rear_surround(a, k, p, last, w, low, high):
    m = finish[k]

    # The die turns around the actual tail aperture. Outer vertices are shared
    # with the wings. Inner vertices end at each door's mechanical stop.
    def aft(y):
        return 1.292 if k == 0 else 1.346 - (y - 0.377) * 0.188

    half = p[-1, :11]
    if k == 0:
        outside = p[-1, :18]
        inner = [
            (0.293, low),
            (0.326, low + 0.002),
            (0.353, low + 0.009),
            (0.369, low + 0.024),
            (0.375, low + 0.053),
            (0.375, low + 0.099),
            (0.375, low + 0.158),
            (0.375, high - 0.078),
            (0.375, high - 0.046),
            (0.371, high - 0.021),
            (0.354, high - 0.006),
            (0.332, high),
            (0.294, high),
            (0.251, high),
            (0.212, high),
            (0.161, high),
            (0.075, high),
            (0, high),
        ]
    else:
        shoulder = np.array([0.575, 0.858, 1.259])
        head = np.array([0.461, 1.274, 1.121])
        outside = np.vstack(
            (
                half,
                shoulder,
                head,
                [0.337, 1.274, 1.155],
                [0.166, 1.274, 1.173],
                [0, 1.274, 1.177],
            )
        )
        inner = [
            (0.266, low),
            (0.306, low),
            (0.347, low),
            (0.372, low),
            (0.387, low),
            (0.389, 0.476),
            (0.389, 0.535),
            (0.389, 0.611),
            (0.389, 0.658),
            (0.389, 0.693),
            (0.389, 0.729),
            (0.389, 0.867),
            (0.389, high),
            (0.32, high),
            (0.157, high),
            (0, high),
        ]
        # Carry the rear haunch into the fixed post. No cap runs behind the van doors.
        for s in (-1, 1):
            ledge = p[last:, 10] * [s, 1, 1]
            anchor = shoulder * [s, 1, 1]
            trim = np.linspace(anchor - Z * 0.05, anchor, len(ledge))
            # A rolled quarter, closing all the way to the shut line.
            roll = ledge * 0.38 + trim * 0.62 + X * s * 0.012
            skin(a, m, [ledge, roll, trim], flip=s > 0)
            # The crease runs from the lip to the rolled corner.
            skin(a, m, [[anchor, ledge[0]], [trim[0], roll[0]]], s > 0)
    inner = np.array([[x, y, aft(y)] for x, y in inner])
    for s in (-1, 1):
        rim = np.stack([outside, inner]) * [s, 1, 1]
        a.grid(
            m if k else boot_paint(),
            rim,
            np.stack([outside, inner])[:, :, :2] * [0.673, -0.701]
            if k
            else closed_boot_uv(rim),
            flip=s < 0,
        )
    # Flat threshold under the opening. The jamb is returned into the luggage bay.
    outer = np.stack((outside[0] * [-1, 1, 1], outside[0]))
    inside = np.stack((inner[0] * [-1, 1, 1], inner[0]))
    if k:
        skin(a, m, [outer, inside])
    else:
        ledge = [outer, inside]
        a.grid(boot_paint(), ledge, closed_boot_uv(ledge))
    contour = np.vstack((inner, inner[-2::-1] * [-1, 1, 1], inner[:1]))
    rear = returned(a, m, contour, -0.087 * Z, True)
    q = rear.copy()
    q[:, 2] = 0.933 if k == 0 else 0.719
    q[:, 0] *= 0.815
    a.inside.grid(felt if not k else saddle, [rear, q])
    return aft


def rally_boot(a, p, last):
    aft = rear_surround(a, 0, p, last, 0.375, 0.464, 0.769)
    m = turquoise
    pivot = np.array([0, 0.473, 1.312])
    leaf = a.leaf("boot", "Drop boot", pivot, X, np.deg2rad(87))

    def shape(w, h, r, y, z):
        return ring([0, y, z], X, Y, w, h, r, 3)

    rear = [
        shape(0.72, 0.278, 0.047, 0.617, 1.262),
        shape(0.729, 0.284, 0.044, 0.617, 1.3),
        shape(0.713, 0.273, 0.041, 0.617, 1.319),
        shape(0.676, 0.249, 0.037, 0.617, 1.326),
        shape(0.498, 0.155, 0.029, 0.591, 1.328),
        shape(0.466, 0.13, 0.024, 0.591, 1.317),
        shape(0.438, 0.111, 0.023, 0.591, 1.298),
    ]
    q = np.asarray(rear)
    leaf.grid(boot_paint(), q, closed_boot_uv(q))
    fan(leaf, boot_paint(), q[-1], [0, 0.591, 1.298], Z, project=closed_boot_uv)
    # A shallow stamped inner pan, the edge remains body colour.
    rear_trim = shape(0.639, 0.229, 0.036, 0.617, 1.256)
    skin(leaf.inside, m, [q[0], rear_trim])
    fan(leaf.inside, felt, rear_trim[::-1], [0, 0.617, 1.256], -Z)
    for x in [-0.288, 0.288]:
        for y in [0.542, 0.694]:
            stud(leaf.inside, gunlight, [x, y, 1.256], -Z, 0.009, 0.006, 6)
    badge(
        leaf.inside, gunlight, [0, 0.707, 1.259], -X, Y, 0.078, 0.024, 0.009, 0.013, 1
    )
    chip(leaf, q[2], 33, 19, 0.005, Z)
    badge(leaf, chrome, [0, 0.705, 1.325], X, Y, 0.166, 0.039, 0.017, 0.017, 3)
    for x in (-0.185, 0.185):
        stud(leaf, gunlight, [x, 0.61, 1.299], Z, 0.007, 0.006, 6)
        inset_hinge(a, leaf, x, Y * 0.014, -Y * 0.013 - Z * 0.024, radius=0.003)
    # Spare and tool roll lie below the parcel shelf, behind the rear seat.
    bay = a.inside
    bay.box(felt, (0, 0.542, 0.893), (0.643, 0.163, 0.061))
    bay.box(carpet, (0, 0.44, 1.031), (0.704, 0.049, 0.401))
    c = np.array([-0.077, 0.464, 1.057])
    turn(
        bay,
        ink,
        c,
        [
            (0, 0.13),
            (0.017, 0.153),
            (0.108, 0.153),
            (0.122, 0.139),
            (0.122, 0.091),
            (0.049, 0.091),
        ],
        Y,
        20,
    )
    turn(
        bay,
        chalk,
        c,
        [(0.065, 0), (0.058, 0.074), (0.104, 0.086), (0.117, 0.094), (0.106, 0.098)],
        Y,
        16,
    )
    stud(bay, chrome, c + 0.061 * Y, Y, 0.026, 0.046, 9)
    for t in np.arange(6) * pi / 3:
        stud(
            bay,
            gun,
            c + 0.068 * Y + (0.053 * cos(t)) * X + (0.053 * sin(t)) * Z,
            Y,
            0.01,
            0.004,
            6,
        )
    bay.bar(wire, [0.176, 0.519, 0.971], [0.176, 0.519, 1.195], 0.055, 10)
    for z in [1.01, 1.158]:
        bay.bar(
            leather,
            [0.176, 0.519, z - 0.013],
            [0.176, 0.519, z + 0.013],
            0.058,
            10,
            False,
        )
        bay.box(brass, [0.176, 0.576, z], (0.039, 0.009, 0.025))
    # A lip hides the spare from the rear seats.
    bay.box(felt, (0, 0.765, 1.007), (0.661, 0.027, 0.342))


def courier_back(a, p, last):
    bottom, top = 0.379, 1.219
    aft = rear_surround(a, 1, p, last, 0.389, bottom, top)
    m = butter
    slope = Y - 0.188 * Z
    normal = unit(Z + 0.188 * Y)
    belt = 0.839
    for s in [-1, 1]:
        pivot = np.array([s * 0.383, 0.491, aft(0.491) - 0.0038])
        leaf = a.leaf(
            "rear_" + side_key(s),
            side_key(s).title() + " cargo door",
            pivot,
            s * slope,
            np.deg2rad(94),
        )

        def point(x, y):
            return np.array([s * x, y, aft(y)])

        l, r = (0.009, 0.378) if s > 0 else (0.378, 0.009)
        # One metal pressing runs unbroken around each rear window. The
        # vertical door seam continues through the waist up to the header.
        low = np.array([point(l, bottom + 0.013), point(r, bottom + 0.013)])
        mid = np.array([point(l, belt), point(r, belt)])
        outer = np.array([point(l, top - 0.011), point(r, top - 0.011)])
        skin(leaf, m, [low, mid])
        depth = 0.035
        line = np.vstack([mid[0], low, mid[1]])
        skin(leaf, m, [line - depth * Z, line])
        leaf.grid(m, [low - depth * Z, mid - depth * Z], flip=True)
        front_glass(leaf, m, [*mid, outer[1], outer[0]], Z, 0.036, 0.044, depth)
        # Stamped exterior and inner stiffeners. A single recessed latch on
        # each door lets a player choose which cargo door to open first.
        x = point(0.193, 0.61)
        facing = np.array([X, unit(slope), normal])
        q = ring(x, X, unit(slope), 0.324, 0.346, 0.031, 2)
        r2 = ring(x + 0.006 * normal, X, unit(slope), 0.295, 0.311, 0.024, 2)
        skin(leaf, m, [q, r2])
        fan(leaf, m, r2, x + 0.009 * normal, normal)
        badge(
            leaf,
            chrome,
            point(0.086, 0.743) + 0.006 * normal,
            X,
            unit(slope),
            0.117,
            0.027,
            0.013,
            0.014,
            2,
        )
        # Each door brings half the centre seal. Close the daylight slit
        # through the van while leaving both doors free to open first.
        leaf.box(ink, point(0.0065, 0.799) - 0.021 * Z,
                 (0.01, 0.819, 0.012), facing)
        leaf.inside.box(saddle, x - 0.04 * Z, (0.298, 0.313, 0.018), facing)
        leaf.inside.box(
            rim_black, x - 0.061 * Z + 0.073 * Y, (0.144, 0.022, 0.032), facing
        )
        for y in (0.49, 1.108):
            inset_hinge(a, leaf, s * (y - pivot[1]) * np.linalg.norm(slope), -s * X * 0.009)
    # Planked floor with two wheel tubs and individual little parcels.
    bay = a.inside
    a.box(felt, (0, 0.337, 0.795), (0.719, 0.076, 0.95))
    for i in range(-3, 4):
        bay.box(
            saddle if i % 2 else piping,
            (0.091 * i, 0.382, 0.774),
            (0.089, 0.019, 0.884),
        )
    for s in (-1, 1):
        block(bay, iron, [s * 0.347, 0.514, 0.754], (0.11, 0.291, 0.695), 0.056)
        # Stop the fabric on top of the wheel tub, clear of the rolling tyre.
        bay.box(felt, (s * 0.367, 0.803, 0.672), (0.029, 0.323, 0.703))
    for j, (x, y, z, w, h, d) in enumerate(
        [
            (-0.135, 0.391, 0.703, 0.284, 0.233, 0.411),
            (0.143, 0.391, 0.648, 0.231, 0.313, 0.456),
            (-0.136, 0.624, 0.717, 0.235, 0.147, 0.31),
            (0.079, 0.391, 1.018, 0.307, 0.173, 0.193),
        ]
    ):
        c = np.array([x, y + h * 0.5, z])
        block(bay, carton if j % 2 == 0 else piping, c, (w, h, d), 0.011)
        bay.box(twine, c, (0.018, h + 0.004, d + 0.006))
        bay.box(twine, c, (w + 0.006, h + 0.007, 0.018))
        bay.box(
            chalk,
            c + Z * (d * 0.5) + X * w * 0.216 + Y * h * 0.191,
            (w * 0.285, h * 0.228, 0.007),
        )
        bay.box(
            ink,
            c + Z * (d * 0.5 + 0.004) + X * w * 0.189 + Y * h * 0.193,
            (w * 0.143, 0.007, 0.002),
        )
        stud(bay, seal_red, c + Y * (h * 0.5 + 0.004), Y, 0.021, 0.006, 8)
