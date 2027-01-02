"""Common tooling for the other six hand-built toys. Y up, nose along -Z."""

from cabin import *

# All six enamel recipes share the tiny pits and oxidised zinc photographed
# on the player's ImageGen swatch sheets. Chrome and seats remain separate.
sky = worn("Lido", "paint", 0, 0x259CDC)
strawberry = worn("Hundreds and thousands", "paint", 2, 0xED777C)
vanilla = worn("Milk", "paint", 1, 0xFFE6B7, 0.328)
midnight = worn("Midnight", "paint", 0, 0x154296)
engine_green = worn("Brunswick", "paint", 3, 0x124838, 0.321)
dino = worn("Gooseberry", "paint", 1, 0x79A425, 0.34)
mars = sw("Red oxide", 0xCE2B0D, 0.303, 0.402)
pistachio = sw("Lime wheels", 0xB4C249, 0.339, 0.421)
mustard = sw("Caramel trim", 0xE7903F, 0.402)
caramel = sw("Butterscotch vinyl", 0xB8631B, 0.42, 0.103)
linen = sw("Milk thread", 0xFFEBCC, 0.569)
gold = sw("Burnished yellow brass", 0xE7A449, 0.229, 0.893)
ruby = sw("Garnet", 0x8B110D, 0.27, 0.198)
slate = sw("Stove black", 0x161622, 0.313, 0.376)
celery = sw("Fern", 0x174C2D, 0.35, 0.226)


def die(model):
    a = Mechanism(model.title)
    a.dial_centres = []
    return a


def press(a, m, rows, *, n=3, ends=True):
    """Transverse sections z,centre Y,half-width,half-height,corner radius."""
    section = np.array(
        [ring((0, y, z), X, Y, 2 * w, 2 * h, r, n) for z, y, w, h, r in rows]
    )
    skin(a, m, section)
    if ends:
        for j, s in [(0, -1), (-1, 1)]:
            z, y, *_ = rows[j]
            fan(a, m, section[j, ::s], [0, y, z], s * Z)
    return section


def cap(a, m, rows, n=3, underside=True):
    """Horizontal barrel sections y,centre Z,half width,half length,waist radius."""
    section = np.array(
        [ring((0, y, z), X, -Z, 2 * w, 2 * h, r, n) for y, z, w, h, r in rows]
    )
    skin(a, m, section)
    if underside:
        y, z, *_ = rows[0]
        fan(a, leather, section[0, ::-1], [0, y, z], -Y)
    y, z, *_ = rows[-1]
    fan(a, m, section[-1], [0, y, z], Y)
    return section


def oval(a, m, c, r, b=None, n=12, t=6):
    lathe = Assembly("Rolled oval")
    u = np.linspace(-pi / 2, pi / 2, t + 1)
    turn(lathe, m, (0, 0, 0), np.column_stack([np.sin(u), np.cos(u)]), Y, n)
    a.join(lathe, c, np.diag(r) @ (np.eye(3) if b is None else b))


def pennant_socket(a, rod, finish, profile, pole, end):
    """The ball on the flagpole rocks inside the rolled lip of the ferrule."""
    pivot = rod.hinge.pivot
    cup = [(0.024, 0.038), (0, 0.046), (-0.024, 0.038), (-0.042, 0.02), (-0.044, 0)]
    turn(a, finish, pivot, [*profile, *cup], Y, 12)
    oval(rod, finish, pivot, [0.0405] * 3, n=12, t=6)
    # Neck the pole down at the lip so it clears the cup at full tilt.
    axis = unit(end - pivot)
    length = np.linalg.norm(end - pivot)
    turn(rod, pole, pivot, [(0, .02), (.04, .02), (.052, .025), (length, .025)], axis, 9)
    return axis


def button(a, m, c, d, r, h=0.038, n=9):
    turn(a, m, c, [(0, r), (0.69 * h, 0.86 * r), (h, 0.54 * r), (h, 0)], d, n)


def pinstripe(a, edge, m=porcelain, width=0.018):
    tube(a, m, edge, width / 2, 5)


def hoop(a, m, feet, x, y, r=0.12, span=0.63, height=0.57, wire=0.041, n=9):
    points = [[u * span, 0] for u in (-1,)]
    for j in (-1, 1):
        for t in np.linspace(0, pi / 2, 6) if j == -1 else np.linspace(pi / 2, 0, 6):
            points.append([j * (span - r + r * cos(t)), height - r + r * sin(t)])
    points.append([span, 0])
    tube(a, m, [feet + u * x + v * y for u, v in points], wire, n)


def seat(a, c, w, h, d, m=caramel, trim=mustard, side=True, *, rake=.239):
    # Chunky channel-stitched vinyl on a simple mounting rail.
    c = np.array(c)
    back = rot_x(rake)
    block(
        a, leather, c - Y * 0.036 - Z * d * 0.406, (w * 0.738, 0.091, d * 0.738), 0.032
    )
    rounded(a, m, c - Z * d * 0.443, (w, 0.11, d), 0.048, None, 1)
    mid = c + Y * 0.018 + back[1] * h * 0.5
    rounded(a, m, mid, (w, h, 0.122), 0.059, back, 2)
    if side:
        for s in (-1, 1):
            block(
                a,
                m,
                mid + s * X * 0.413 * w - back[2] * 0.019,
                (w * 0.154, h * 0.92, 0.146),
                0.037,
                back,
            )
    for k in (-1.5, -0.5, 0.5, 1.5):
        pt = mid + X * w * k * 0.174 - back[2] * 0.06
        tube(
            a,
            trim,
            [
                pt - back[1] * (h * 0.399),
                pt + back[1] * (h * 0.4),
                pt + back[1] * (h * 0.473) + back[2] * 0.019,
                pt + back[1] * (h * 0.5) + back[2] * 0.055,
            ],
            0.006,
            4,
        )
        tube(
            a,
            trim,
            [
                c + X * w * k * 0.174 + Y * 0.054 - Z * d * 0.215,
                c + X * w * k * 0.174 + Y * 0.054 - Z * d * 0.856,
            ],
            0.004,
            4,
        )


def pedals(a, model, floor, z, scale=1.0):
    """Two rubber pads on a pivoting plate, centred on the column's footwell."""
    for offset, width in [(-0.054, 0.075), (0.055, 0.046)]:
        foot = np.array([model.driver[0] + offset * scale, floor, z])
        axis = rot_x(-0.45)
        centre = foot + axis[1] * (0.061 * scale)
        a.box(iron, centre, np.array([width, 0.135, 0.019]) * scale, axis)
        for t in (-0.039, 0, 0.039):
            a.box(ink, centre + (axis[1] * t + axis[2] * 0.012) * scale,
                  np.array([width * 0.95, 0.019, 0.009]) * scale, axis)


def gauges(a, model, width, length=0.165, rise=0.01):
    x, y, z, r = model.driver
    stem = np.array((x, y, z))
    panel = stem - rot_x(-0.55)[2] * length - Y * rise
    a.bar(gun, panel - rot_x(-0.55)[2] * 0.12 + Y * rise, stem, 0.024, 7, False)
    block(a, leather, (0, panel[1], panel[2] - 0.043), (width, 0.144, 0.105), 0.043)
    for j in range(3):
        vec = panel + X * ((j - 1) * r * 0.788) + Y * 0.023 + Z * 0.009
        radio = (0.32 if j != 1 else 0.432) * r
        stud(a, chrome, vec, Z, radio, 0.013, 10)
        stud(a, slate, vec + Z * 0.013, Z, radio * 0.882, 0.005, 10)
        p = vec + Z * 0.019
        tube(a, wire, [p, p + unit(Y + X * (j - 1.6)) * radio * 0.842], 0.004, 4)
        a.dial_centres.append(p.tolist())
    for i, c in enumerate([amber, seal_red, impulse]):
        stud(
            a,
            c,
            panel + X * (-1 if x > 0 else 1) * (1.36 * r + i * 0.024) + Z * 0.009,
            Z,
            0.008,
            0.005,
            6,
        )


def subframe(a, model, spine=0.256, cross=0.091):
    d = model.d
    low = (1.004 if model.k==0 else .813) * min(d.r, d.r * d.rear_ratio)
    a.box(base, (0, low + 0.031, (d.f + d.b) / 2), (spine, 0.137, d.b - d.f + 0.216))
    for j, z in enumerate([d.f, d.b]):
        level = d.radius(j * 2)
        a.box(gun, (0, level, z), (0.332, 0.114, 0.204))
        px = d.pin_x()
        a.box(iron, (0, d.top + 0.022, z), (2 * (px + d.axle), 0.05, cross))
        for s in (-1, 1):
            a.bar(
                iron,
                (s * 0.117, level, z),
                (s * (px - 0.055), d.top + 0.011, z),
                0.032,
                6,
                False,
            )
            stud(a, gun, (s * px, d.top + 0.011, z), -Y, d.axle * 1.319, 0.024, 8)
    for pos in model.exhaust:
        pipe(a, pos, 0.069 if model.k in (0,3,13) else 0.046)


def rubbers(a, model):
    for s in (-1, 1):
        for z in [model.d.f, model.d.b]:
            block(
                a,
                base,
                (s * (model.d.pin_x() - 0.025), model.d.top + 0.036, z),
                (0.164, 0.085, 0.133),
            )


def handles(a, s, p, length=0.116):
    block(a, join, p, (0.018, 0.032, length), 0.009)
    block(
        a,
        chrome,
        np.asarray(p) + X * s * 0.012 + Y * 0.004,
        (0.025, 0.024, length * 0.91),
        0.009,
    )
    stud(a, gunlight, np.asarray(p) + Z * 0.027 - Y * 0.031, s * X, 0.009, 0.012, 6)


def door_card(leaf, sheet, s, material, centre, size, bevel):
    """Return a padded inner card to the curved door on a pair of flanges."""
    block(leaf.inside, material, centre, size, bevel)
    _, y, z = centre
    width, height, length = size
    rear = s * centre[0] + .32 * width
    # Measure on the same ruled panel that carries the handle. The raised
    # sections end within the double skin of the door, under the paint.
    for station in (z - .29 * length, z + .29 * length):
        x0, y0 = (np.array([np.interp(station, row[:, 2], row[:, j])
                            for row in sheet]) for j in (0, 1))
        end = s * np.interp(y, y0, x0) - .009
        if end > rear:
            leaf.inside.box(leather, [s * .5 * (end + rear), y, station],
                            [end - rear, .58 * height, .028])


def mirror(a, s, p):
    p = np.asarray(p)
    tip = p + s * X * 0.087 + Y * 0.072
    tube(a, chrome, [p, tip], 0.016, 6)
    block(a, chrome, tip, (0.115, 0.075, 0.069), 0.033)
    badge(a, gunlight, tip + Z * 0.035, X, Y, 0.105, 0.068, 0.021, 0.005)


def rocker(a, m, s, z0, z1, x, y1, y2):
    q = np.array(
        [
            [[s * x0, y, z] for z in (z0, z1)]
            for x0, y in [
                (x - 0.046, y1),
                (x - 0.013, y1 + 0.017),
                (x, y1 + 0.059),
                (x, y2),
            ]
        ]
    )
    skin(a, m, q, flip=s == 1)
    return q


def arch(a, m, s, d, z0, w, reach, bulge=0.022, low=0.251, *, rub=4):
    """Press a rolled wing over a real circular opening. Returns the sill line."""
    theta = np.linspace(0, pi, 17)
    hub_y = d.r

    def lip(r, x):
        p = np.c_[
            np.full(len(theta), s * x),
            hub_y + r * np.sin(theta),
            z0 - r * np.cos(theta),
        ]
        if low < hub_y - 0.001:
            p = np.vstack(([s * x, low, z0 - r], p, [s * x, low, z0 + r]))
        return p

    throat = lip(reach, 0.38)
    wheelhouse(a, d, s, z0, throat, low, depth=0.117, top=d.top+0.058, trim=caramel)
    ledge = lip(reach, w - 0.045)
    a.grid(base, [throat, ledge], flip=s > 0)
    a.grid(caramel, [throat, ledge], flip=s < 0)
    arc = np.array(
        [
            lip(reach, w - 0.045),
            lip(reach, w + bulge * 0.54),
            lip(reach + 0.01, w + bulge),
            lip(reach + 0.037, w + bulge * 0.6),
            lip(reach + 0.048, w),
        ]
    )
    skin(a, m, arc, s > 0)
    skin(a, leather, arc[[0, -1]], s < 0)
    q = arc[-1]
    chip(a, arc[rub], 73 + s, 9, 0.005, s * X)
    return q


def fill_strake(a, m, s, line, height, x=None):
    """From the wheel arch line up to the shoulder crease."""
    high = line.copy()
    high[:, 1] = height
    if x is not None:
        high[:, 0] = s * x
    skin(a, m, [line, high], flip=s > 0)
    return high


def pane_side(part, m, s, waist, head, margin=0.03, rad=0.036, depth=0.027):
    corners = np.array([waist[0], waist[-1], head[-1], head[0]])
    if s > 0:
        corners = corners[[1, 0, 3, 2]]
    return front_glass(
        part,
        m,
        corners,
        unit(np.cross(corners[1] - corners[0], corners[3] - corners[0])),
        margin,
        rad,
        depth,
    )


def front_seal(a, m, base, roof, split=False):
    for u, v in [(-1, -0.002), (0.002, 1)] if split else [(-1, 1)]:
        p = [base(v), base(u), roof(u), roof(v)]
        n = unit(np.cross(np.subtract(p[1], p[0]), np.subtract(p[3], p[0])))
        front_glass(a, m, p, n, 0.029, 0.041, 0.03)


def jamb(part, m, q, normal, depth=0.024, interior=True):
    """Paint the edge of a skin and seat a dark seal behind it."""
    normal = np.asarray(normal)
    path = edge(q)
    if np.linalg.norm(path[-1] - path[0]) > 1e-5:
        path = np.vstack((path, path[0]))
    back = path - depth * normal
    skin(part, m, [back, path])
    if interior:
        skin(part.inside, leather, q - depth * normal, True)
    return back


def liner(a, m, s, z0, z1, h, level):
    a.box(m, (s * (h - 0.012), level, (z0 + z1) / 2.0), (0.025, 0.038, z1 - z0))


# The family wagon and crate use the same veneer swatch as the skate.
weave = stock("Green high top canvas", "trunk", 0, .627, .009, colour=0x284326)
veneer = stock("Woodgrain", "trunk", 1, .34, .087, gain=(.96,.97,1.02))
gum = stock("Gum rubber","trunk",2,.556,.03,colour=0xF2DBAE)
valise = stock("Suitcase leather","trunk",3,.434,.014,gain=(1.03,1.02,1.06))
lime = sw("Acid yellow",0xCAEE08,.275,.26)
saffron=sw("Tangerine urethane",0xE75002,.29,.16)
watermelon=worn("Candy pink","paint",2,0xF91C6C,.278)
tool_red=worn("Pump red","paint",2,0xBE160C,.299)
denim=worn("Petrol blue","paint",0,0x50BAAB,.307)
navy=sw("Cobalt lens",0x1435EA,.19,.3)
steel=worn("Pewter","paint",0,0x68707A,.245)
ebony=worn("Coal","paint",3,0x1C1B23,.39)
from thrum_pipeline.asset.fabrication.transfer import Transfer


def ribbons(a, ink, base, stations, *, u=X, v=Y, depth, lift=.003):
    """Pairs of points across an ink stroke. The stroke may taper to either end."""
    stencil=[]
    for (lo,hi),(a1,b1) in zip(stations,stations[1:]):
        if not np.allclose(lo,hi):
            stencil.append((lo,hi,a1))
        if not np.allclose(a1,b1):
            stencil.append((hi,b1,a1))
    plate=Transfer(stencil,u=u,v=v,depth=depth)
    return plate.apply(a,ink,where=lambda mat:mat==base,lift=lift)


def flourish(a, ink, base, s, stations, depth=(.39,1.),lift=.003):
    """Project a side decal, specified as (Z,Y) pairs."""
    return ribbons(a,ink,base,np.asarray(stations)*[-s,1.],u=-s*Z,v=Y,depth=depth,lift=lift)
