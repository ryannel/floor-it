"""Service cowls for the two open roadsters and the mechanisms underneath."""

from coachwork import *


def open_cowl(a, k, p, uv, normals, zs):
    # Rows are periodic. Unwrap the two sides at the top centreline so that
    # the shell and its removable cover use precisely the same source vertices.
    front, last, bands = (-1.243, -0.291, 4) if k == 2 else (-1.214, 0.157, 5)
    i, j = list(zs).index(front), list(zs).index(last)
    cut = np.concatenate(
        [p[i : j + 1, -1 - bands : -1], p[i : j + 1, : bands + 1]], axis=1
    )
    mat = finish[k]
    mask = np.ones((len(p) - 1, len(p[0]) - 1), bool)
    mask[i:j, :bands] = False
    mask[i:j, -bands:] = False
    a.grid(mat, p, uv, normals, cells=mask, crease=np.deg2rad(86.0))
    # Front pivot on the clockwork toy, rear pivot on the racing cowling.
    if k == 2:
        hinge = cut[-1, bands] - 0.009 * Y - 0.005 * Z
    else:
        hinge = cut[0, bands] - 0.008 * Y - 0.002 * Z
    label = "Engine cowling" if k == 2 else "Mustard lid"
    hood = lid(
        a,
        mat,
        cut,
        hinge,
        X if k == 2 else -X,
        60 if k == 2 else 56,
        "bonnet",
        label,
        gap=0.011,
        depth=0.015 if k == 2 else 0.036,
    )
    # Only the turned lip and the two release catches are visible in a race.
    line = edge(cut)
    stop = returned(a, mat, line, -Y * 0.037, True)
    if k == 2:
        centre = stop[:-1].mean(axis=0)
        skin(a, soot, [stop, stop + (centre - stop) * [0.122, 0, 0.083]])
    else:
        # Leave room at the trailing edge for the wind-up cassette.
        front = stop[:len(cut[0])]
        skin(a, soot, [front, front + 0.032 * Z - 0.018 * Y])
    well(a.inside, line - 0.037 * Y, -0.018 * Y, 0.359 if k == 2 else 0.716, gun, 0.131)
    for s in (-1, 1):
        if k == 2:
            inset_hinge(a, hood, s * 0.033, -Z * 0.009)
        else:
            inset_hinge(a, hood, s * 0.081, Z * 0.012, radius=0.002)
        index = 2 if k == 2 else -2
        corner = cut[index, bands + (bands - 1) * s]
        u = unit(corner - cut[index, bands])
        n = unit(np.cross(unit(cut[index + 1, bands] - cut[index - 1, bands]), u)) * s
        stud(hood, chrome, corner, n, 0.019, 0.01, 8)
        stud(hood, gun, corner + 0.009 * n, n, 0.011, 0.004, 6)
    if k == 2:
        roundel(hood, inset_grid(cut, 0.011))
        six(a.inside)
    else:
        clockwork(a)


def roundel(hood, p):
    # Copy the curved facets exactly. A floating planar label would clip at
    # the crest or hang over the opening when the cover is raised.
    mark = Image.new("RGBA", (512, 512), (255, 241, 211, 0))
    pen = ImageDraw.Draw(mark)
    pen.ellipse([135, 135, 377, 377], fill=(255, 239, 197, 255))
    mat = Finish(
        "Bone racing disc",
        roughness=0.38,
        metal=0.12,
        diffuse=np.array(mark),
        mask=0.48,
    )
    uv = np.stack([p[:, :, 0] + 0.5, p[:, :, 2] + 1.394], axis=-1)
    ok = (uv[:-1, :-1, 1] < 0.82) & (uv[1:, 1:, 1] > 0.165)
    hood.grid(mat, p + 0.0026 * Y, uv, cells=ok)


def six(bay):
    # Cast-iron straight six with separate polished trumpets and ignition
    # wires. The row of intakes climbs with the crown of the little racer.
    block(bay, iron, [0, 0.509, -0.73], (0.278, 0.244, 0.648), 0.051)
    block(bay, gun, [0, 0.394, -0.668], (0.311, 0.069, 0.669), 0.025)
    basis = rot_x(-0.105)
    block(bay, rouge, [-0.043, 0.679, -0.717], (0.172, 0.134, 0.624), 0.042, basis)
    c = np.array([-0.047, 0.744, -0.716])
    for dx in [-0.043, -0.021, 0, 0.021, 0.043]:
        bay.box(chrome, c + dx * X, (0.008, 0.01, 0.467), basis)
    stud(bay, brass, [-0.044, 0.761, -0.464], Y, 0.038, 0.018, 12)
    stud(bay, gun, [-0.044, 0.774, -0.464], Y, 0.029, 0.012, 9)
    for j in range(6):
        z = -0.967 + j * 0.096
        p = np.array([0.114, 0.686 + (z + 0.748) * 0.179, z])
        direction = unit(Y + X * 0.435)
        turn(
            bay,
            chrome,
            p,
            [
                (-0.095, 0.035),
                (-0.068, 0.022),
                (0.0, 0.026),
                (0.018, 0.04),
                (0.024, 0.041),
                (0.024, 0.031),
                (0.009, 0.022),
            ],
            direction,
            12,
        )
        stud(bay, ink, p + 0.005 * direction, direction, 0.023, 0.004, 10)
        head = np.array([-0.127, p[1] - 0.031, z])
        stud(bay, porcelain, head, -X, 0.014, 0.025, 7)
        tube(
            bay,
            wire,
            [
                head - 0.018 * X,
                head - 0.054 * X + 0.012 * Y,
                [-0.194, 0.591, z + 0.029],
                [-0.184, 0.522, -0.552 + j * 0.014],
            ],
            0.008,
            5,
        )
    bay.bar(gun, [-0.173, 0.517, -0.591], [-0.173, 0.517, -0.396], 0.036, 10)
    q = np.array([0, 0.482, -1.092])
    block(bay, ink, q, (0.361, 0.193, 0.054), 0.019)
    for t in range(-4, 5):
        bay.box(gunlight, q - 0.03 * Z + X * t * 0.036, (0.007, 0.161, 0.012))
    block(bay, brass, q + 0.094 * Y, (0.347, 0.053, 0.069), 0.014)
    stud(bay, chrome, q + Y * 0.114, Y, 0.031, 0.024, 10)
    for s in [-1, 1]:
        tube(
            bay,
            rim_black,
            [
                q + s * X * 0.154 + Y * 0.089,
                q + s * X * 0.18 + 0.067 * Z + 0.078 * Y,
                [s * 0.153, 0.511, -0.939],
                [s * 0.116, 0.523, -0.889],
            ],
            0.019,
            7,
        )
        bay.box(iron, (s * 0.133, 0.5, -1.078), (0.053, 0.277, 0.047))
        block(bay, saddle, (s * 0.129, 0.567, -0.382), (0.115, 0.151, 0.078), 0.019)
        stud(bay, gunlight, [s * 0.129, 0.639, -0.382], Y, 0.029, 0.009, 8)


def brass_gear(a, slot, count, z, ratio, offset=0):
    # All three pinions share a 0.016 module and roll on their pitch circles.
    # Pressure angle 20 degrees. Sample both tooth flanks from the base circle.
    c = np.array([0.032, 0.932, z])
    gear = a.spindle("gear_" + str(slot), str(count) + " tooth wheel", c, Y, ratio)
    step = tau / count
    pitch = 0.008 * count
    pressure = np.deg2rad(20)
    rb = pitch * np.cos(pressure)
    bottom = pitch - 0.019
    top = pitch + 0.013
    metal = gunlight if slot == 2 else brass

    def flank(r):
        t = np.arccos(np.clip(rb / r, 0, 1))
        return step * 0.216 + np.tan(pressure) - pressure - (np.tan(t) - t)

    vertices = []
    for i in range(count):
        theta = step * (i + offset)
        for turn, levels in ((-1, (bottom, pitch, top)), (1, (top, pitch, bottom))):
            for r in levels:
                u = theta + turn * flank(max(r, rb))
                vertices.append(c + np.array([np.sin(u), 0, np.cos(u)]) * r)
    vertices = np.array([*vertices, vertices[0]])
    dirs = unit(vertices - c)
    inner = dirs * (bottom - 0.018) + c
    under = Y * 0.029
    gear.grid(metal, [vertices - under, vertices])
    gear.grid(metal, [vertices, inner])
    gear.grid(iron, [vertices - under, inner - under], flip=True)
    gear.grid(iron, [inner, inner - under])
    for i in range(5):
        d = Z @ rot_y(tau * i / 5.0)
        gear.bar(
            metal,
            c + 0.013 * d - Y * 0.014,
            c + d * (bottom - 0.008) - Y * 0.014,
            0.013,
            6,
            False,
        )
    turn_top = c - 0.033 * Y
    # Hollow boss on a smaller fixed rivet running through the mounting plate.
    turn_profile = [
        (-0.008, 0.013),
        (-0.008, 0.028),
        (0.033, 0.028),
        (0.044, 0.022),
        (0.044, 0.013),
        (-0.008, 0.013),
    ]
    gear.revolve(metal, turn_top, turn_profile, Y, 12)
    a.inside.bar(gun, c - Y * 0.14, c + 0.018 * Y, 0.009, 9)
    stud(a.inside, chrome, c + 0.017 * Y, Y, 0.017, 0.007, 8)
    a.inside.box(iron, c + 0.024 * Y, (0.019, 0.003, 0.004))


def clockwork(a):
    # A clock spring and drum, driving a reversible brass train. The
    # front doublet is phased by half a tooth for real meshing at rest.
    bay = a.inside
    block(bay, gun, [0, 0.786, -0.523], (0.431, 0.112, 1.116), 0.014)
    block(bay, iron, [0, 0.865, -0.606], (0.407, 0.041, 0.832), 0.013)
    for s in (-1, 1):
        for z in [-0.982, -0.248]:
            stud(bay, brass, [s * 0.172, 0.883, z], Y, 0.018, 0.011, 7)
        tube(
            bay,
            wire if s < 0 else ink,
            [
                [s * 0.122, 0.809, 0.014],
                [s * 0.194, 0.852, -0.038],
                [s * 0.194, 0.896, -0.227],
                [s * 0.171, 0.891, -0.247],
            ],
            0.008,
            6,
        )
    for idx, args in enumerate(
        [(18, -0.857, 0.5), (12, -0.617, -0.75, 0.5), (16, -0.393, 0.5625)], 1
    ):
        brass_gear(a, idx, *args)
    center = Z * -0.093 + Y * 0.856
    turn(
        bay,
        gunlight,
        center,
        [
            (-0.043, 0),
            (-0.041, 0.133),
            (-0.027, 0.149),
            (0.047, 0.149),
            (0.054, 0.14),
            (0.049, 0.134),
            (0.004, 0.134),
            (0.004, 0),
        ],
        Y,
        20,
    )
    angles = np.linspace(0, 5 * tau, 81)
    radii = np.linspace(0.029, 0.125, len(angles))
    path = (
        center
        + np.c_[
            radii * np.cos(angles), np.full(len(angles), 0.044), radii * np.sin(angles)
        ]
    )
    bay.grid(
        brass, [path - 0.029 * Y, path, path + 0.004 * unit(center + Y * 0.044 - path)]
    )
    stud(bay, brass, center + 0.009 * Y, Y, 0.029, 0.052, 9)
    # A little butterfly key for winding.
    barrel = center + 0.064 * Y
    bay.bar(chrome, barrel - 0.009 * Y, barrel + 0.05 * Y, 0.013, 8)
    for s in (-1, 1):
        path = ring(barrel + s * X * 0.049 + Y * 0.057, X, Y, 0.083, 0.061, 0.029, 3)
        tube(bay, brass, path, 0.011, 6)
