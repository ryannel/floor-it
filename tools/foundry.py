"""Fresh, low-poly die cast components shared by all six working toys.

Y up, -Z forward. Left and right refer to the car, never to the camera.
One unit is roughly an inch at 1:55 scale. The simulation runs in play metres.
"""

from atelier import *
from bench import NAMES, gauge
from math import atan, atan2
from dataclasses import dataclass
from scipy.interpolate import PchipInterpolator
from random import Random
from thrum_pipeline.asset.fabrication.forms import chamfer
from thrum_pipeline.asset.fabrication.bends import bent_section

TITLES = [
    "Button",
    "Special Delivery",
    "Red Racer",
    "Grape Stomper",
    "Tangerine",
    "Top Dog",
]

# The swatches in atelier.py are cut from the artist's 3 ImageGen material sheets.
ink = sw("Obsidian rubber", 0x181416, 0.651)
base = sw("Underseal", 0x221B1D, 0.785, 0.089)
rim_black = sw("Black enamel", 0x272326, 0.29, 0.45)
gun = sw("Gunmetal", 0x36302A, 0.378, 0.736)
amber = sw("Indicators", 0xFA6B05, 0.215, 0.232, 0.124)
scarlet = sw("Rubies", 0xC41308, 0.19, 0.33, 0.13)
purple_glass = sw("Atomic acrylic",0xAB1BCA,.16,.01,two_sided=True)
pane = sw("Canopy", 0x463C38, 0.11, 0.015, two_sided=True)


def prismatic_lens():
    # Moulded radial flutes on each plastic lens. No additional tessellation.
    y, x = (np.indices((256, 256)) + 0.5) / 256.0
    h = 0.028 * np.cos(2 * pi * x * 32) * np.minimum(1.0, (1.0 - y) * 4.0)
    h += 0.057 * np.sqrt(0.5 + 0.5 * np.cos(2 * pi * y * 13))
    h += 0.014 * scatter(256, 262, (24, 116))
    return sw("Lamp cover", 0xF7EBD8, 0.191, 0.28, 0.047, normal=relief(h, 3.8))


clear = prismatic_lens()
leather = sw(
    "Leather", 0x2D2627, 0.514, 0.059, normal=relief(scatter(128, 4, (56, 121)), 0.168)
)
join = sw("Panel gap", 0x472D1C, 0.529, 0.36)
blue_rim = sw("Hub blue", 0x065EA9, 0.275, 0.446)
green_rim = sw("Green steel", 0x89A475, 0.342, 0.501)
lilac = stock("Grape trim", "shop", 3, 0.298, 0.257, colour=0xAA80B0)
orange_flap = sw("Mud guards", 0xB41A0A, 0.621)
elastic = sw("Elastic", 0xF6C989, 0.582)
nick = sw("Nicks", 0xDAC6A0, 0.417, 0.64)
gunlight = sw("Polished steel", 0xB6B8B8, 0.283, 0.59)
carpet = sw("Recess", 0x100E10, 0.493)
polished = sw("Bright edges", 0xCBD6DB, 0.172, 0.911)
chalk = sw("Ivory coating", 0xFFEFCB, 0.293, 0.218)
impulse = sw("Ignition", 0x60E6AE, 0.35, 0.21, 0.65)
coils = sw("Shock coating", 0xFA3A0C, 0.271, 0.317, 0.186)
finish = [turquoise, butter, rouge, plum, clementine, frank_red]


@dataclass(frozen=True)
class Design:
    # front axle, rear axle, track half width, radius, tyre half width, jounce & rebound
    f: float
    b: float
    x: float
    r: float
    h: float
    up: float
    drop: float
    axle: float  # spring radius
    top: float  # sprung upper mount height
    pin: float  # distance inboard of the contact patch
    steer: float
    rear_ratio: float = 1.0
    camber: float = 0.49  # fraction of the hub-to-hub slope followed by each spindle

    def diameter_scale(self, j):
        return 1.0 if j < 2 else self.rear_ratio

    def radius(self, j):
        return self.r * self.diameter_scale(j)

    def tyre_scale(self, j):
        t = self.diameter_scale(j)
        return np.array([1.0, t, t])

    def hub(self, j):
        return np.array(
            [self.x * (1 if j % 2 else -1), self.radius(j), self.f if j < 2 else self.b]
        )

    @property
    def lock(self):
        # Match Spec::lock. The casting recipe keeps the measured steering
        # input, the assembled car needs room for the actual steering rack.
        return max(.397, self.steer)

    def pin_x(self):
        return self.x - self.pin


# Hand trade-off between the measurements of the two cast sides and mechanical clearance.
# Axle centres use the median of the contact patch. The shoulders on a Tripo tyre
# vary around its circumference. Fit a new, truly round tyre inside that outline.
DESIGNS = [
    Design(
        -0.716, 0.827, 0.647, 0.324, 0.129, 0.054, 0.096, 0.043, 0.735, 0.253, 0.358
    ),
    Design(
        -0.873,
        0.796,
        0.558,
        0.289,
        0.125,
        0.048,
        0.083,
        0.045,
        0.672,
        0.247,
        0.35,
        camber=0.55,
    ),
    Design(
        -0.863,
        0.893,
        0.657,
        0.399,
        0.139,
        0.108,
        0.16,
        0.054,
        0.649,
        0.309,
        0.353,
        camber=0.71,
    ),
    Design(
        -0.788,
        0.791,
        0.790,
        0.534,
        0.268,
        0.122,
        0.206,
        0.09,
        1.279,
        0.509,
        0.405,
        camber=0.92,
    ),
    Design(
        -0.672,
        0.951,
        0.523,
        0.232,
        0.121,
        0.037,
        0.085,
        # Keep the strut outboard of the locker and below the arch liner.
        0.030,
        0.503,
        0.196,
        0.335,
        1.18,
        camber=0.37,
    ),
    Design(
        -0.889,
        0.914,
        0.79,
        0.337,
        0.143,
        0.117,
        0.161,
        0.059,
        0.604,
        0.298,
        0.373,
        1.115,
        camber=0.76,
    ),
]


def tray_pose(k):
    # The same four numbers go into the Blender set and the live picker.
    x = (k % 3 - 1) * 4.09 + [0.043, 0.104, 0.003, 0.092, 0.058, -0.05][k]
    z = (k // 3 - 0.5) * 4.683 - 0.134 - [0.191, 0.109, 0.097, 0.008, 0.183, 0.038][k]
    yaw = [2.204, 2.101, 2.247, 2.133, 2.335, 2.101][k]
    size = [1.253, 1.215, 1.222, 1.117, 1.293, 1.194][k]
    return (x, z, yaw, size)


def tie_down(a, material, load, center, across, width, thickness):
    """Wrap a flat strap around the selected load and its supports."""
    from scipy.spatial import ConvexHull

    # A taut loop bridges hollows. Clip the triangles to the whole width
    # of the strap so even a tilted edge will clear a gutter or a wheel arch.
    triangles = np.concatenate([p[f] for _, (p, _, _, f) in load.batches()])
    edges = triangles.reshape(-1, 3)
    ends = np.roll(triangles, 1, axis=1).reshape(-1, 3)
    across = unit(across)
    along = np.cross(across, Y)
    w = width / 2
    start = (edges - center) @ along
    stop = (ends - center) @ along
    points = [edges[np.abs(start) <= w]]
    for cut in (-w, w):
        hit = (start < cut) != (stop < cut)
        t = (cut - start[hit]) / (stop[hit] - start[hit])
        points.append(edges[hit] + (ends[hit] - edges[hit]) * t[:, None])
    basis = np.array([across, Y])
    xy = (np.vstack(points) - center) @ basis.T
    hull = xy[ConvexHull(xy).vertices]
    # Merge almost collinear points left by the triangle diagonals.
    outline = cv2.approxPolyDP(hull.astype(np.float32), 0.00012, True)[:, 0]
    path = center + outline @ basis
    normal = unit(np.cross(np.roll(path, -1, axis=0) - path, along))
    bisect = unit(normal + np.roll(normal, 1, axis=0))
    offset = bisect / (bisect * normal).sum(axis=1, keepdims=True)

    # Rolled edges with a flat inner face. Leave a hair of clearance
    # beyond the simplification tolerance and close both seams.
    r = thickness * 0.27
    h = thickness
    profile = [
        (w-r, h), (-w+r, h), (-w, h-r), (-w, r),
        (-w+r, 0), (w-r, 0), (w, r), (w, h-r),
    ]
    ring = np.stack([path + u * along + (v + 0.0003) * offset for u, v in profile], axis=1)
    ring = np.concatenate([ring, ring[:, :1]], axis=1)
    a.grid(material, np.concatenate([ring, ring[:1]]), crease=np.deg2rad(75))


def tube(a, m, q, r=0.009, n=5):
    q = np.array(q)
    if len(q) == 2:
        a.bar(m, q[0], q[1], r, n, cap=False)
    else:
        points, normals = bent_section(q, r, n)
        a.grid(m, points, normal=normals)


def turn(a, m, c, profile, axis, n=16, s=1.0):
    a.revolve(m, np.array(c), np.asarray(profile) * s, axis, n)


def stud(a, m, p, d, r, h=0.01, n=10):
    p = np.asarray(p)
    a.revolve(m, p, [(0.0, r), (h, r * 0.932), (h, 0.0)], d, n)


def chip(a, q, seed=91, n=18, r=0.006, out=Y):
    gen = Random(seed)
    q = np.array(q)
    for i in range(n):
        k = gen.randrange(len(q) - 1)
        p0 = q[k] + (q[k + 1] - q[k]) * gen.random()
        step = unit(q[k + 1] - q[k])
        p = p0 + out * 0.0007
        side = unit(np.cross(step, out)) * r * gen.uniform(0.62, 1.34)
        tip = p + step * gen.uniform(0.007, 0.036)
        a.plate(
            nick if i % 4 else gunlight,
            p - side,
            p + side,
            tip + side * 0.28,
            tip - side * 0.61,
        )


def squircle(w, h, rad=0.08, steps=2):
    # Uniformly spaced around the corners, CCW from bottom right.
    r = min(w * 0.499, h * 0.499, rad)
    arc = np.linspace(0, pi * 0.5, steps + 1)
    pts = []
    for j in range(4):
        t = arc + (j - 1) * pi / 2.0
        pts.extend(
            np.c_[
                (w * 0.5 - r) * (1 if j in (0, 1) else -1) + r * np.cos(t),
                (h * 0.5 - r) * (1 if j in (1, 2) else -1) + r * np.sin(t),
            ]
        )
    return np.array(pts + [pts[0]])


def ring(c, x, y, w, h, r=0.04, n=2):
    q = squircle(w, h, r, n)
    return np.asarray(c) + x * q[:, :1] + y * q[:, 1:]


def outline(a, m, c, x, y, w, h, r=0.04, d=0.006, n=2):
    q = ring(c, x, y, w, h, r, n)
    tube(a, m, q, d, 4)
    return q


def fan(a, m, edge, c, normal=None, *, project=None):
    e = np.asarray(edge)
    if np.linalg.norm(e[0] - e[-1]) < 1.0e-6:
        e = e[:-1]
    p = np.vstack([c, e])
    i = np.arange(1, len(p))
    f = np.c_[i * 0, i, np.roll(i, -1)]
    if normal is None:
        normal = unit(np.cross(e[0] - c, e[len(e) // 3] - c))
    # A boundary is often borrowed from an adjacent loft. Orient the
    # cap using the requested OUTWARD normal, including mirrored openings.
    elif np.sum(np.cross(e - c, np.roll(e, -1, axis=0) - c) @ normal) < 0:
        f = f[:, ::-1]
    u = unit(e[0] - c)
    v = unit(np.cross(normal, u))
    uv = np.c_[(p - c) @ u, (p - c) @ v]
    uv = project(p) if project else uv / np.max(np.ptp(uv, axis=0)) + 0.5
    a.mesh(m, p, np.broadcast_to(normal, p.shape), uv, f)


def badge(a, m, c, x, y, w, h, r=0.036, depth=0.016, steps=2):
    # Tangentially rounded corners on a thin, bevelled plate. Only the exposed face is capped.
    n = unit(np.cross(x, y))
    c = np.asarray(c)
    edge = ring(c, x, y, w, h, r, steps)
    inner = ring(
        c + n * depth,
        x,
        y,
        w - depth * 1.41,
        h - depth * 1.41,
        max(0.004, r - depth * 0.6),
        steps,
    )
    a.grid(m, np.stack([edge, inner]))
    fan(a, m, inner, c + n * depth, n)


def block(a, m, p, size, r=0.024, b=None):
    if b is None:
        b = np.eye(3)
    if min(size) < 0.044:
        a.box(m, p, size, b)
    elif m in (plum, rouge, clementine) and r >= 0.063:
        rounded(a, m, p, size, min(min(size) * 0.488, r), b, 1)
    else:
        chamfer(a, m, p, size, min(min(size) * 0.425, r * 0.827), basis=b)


@memo(None)
def tyre_paint(truck):
    # The grooves stay crisp on a spinning tyre. Chamfers still change the silhouette.
    n = 512
    y, x = (np.indices((n, n), dtype=float) + 0.5) / n
    h = scatter(n, 821, (56, 125, 236)) * 0.035
    phase = np.minimum(y, 1 - y)
    lines = phase + np.sin(tau * x * 19) * 0.0011
    if not truck:
        for i in (0.345, 0.445):
            h -= 0.546 * saturation(2.2 - np.abs(lines - i) * 215.0)
    cut = np.sin((x + abs(0.5 - y) * 0.074) * tau * (28 if truck else 35))
    h -= (
        0.327
        * saturation(6.0 * (cut - 0.72))
        * saturation((0.39 - phase) * 18)
        * saturation((phase - 0.172) * 18)
    )
    edge = saturation((0.224 - phase) * 26) * saturation((phase - 0.15) * 43)
    h += 0.118 * edge * np.cos(tau * 43 * x)
    raw = cv2.resize(scan("shop", 2), (n, n)).astype(float)
    # The bead carries two raised mould lines and a knurled outer shoulder.
    for band in [0.069, 0.089, 0.173]:
        h += 0.187 * np.exp(-(((phase - band) / 0.0037) ** 2))
    h += (
        0.094
        * np.cos(tau * x * 79)
        * saturation((0.157 - phase) * 94)
        * saturation((phase - 0.127) * 117)
    )
    arr = raw * np.array([0.748, 0.694, 0.677]) * (0.967 + 0.894 * h[..., None])
    dust = np.clip(scatter(n, 992, (8, 41, 95)) + 0.21, 0.0, 1.0)
    arr += np.array([28.0, 16.0, 7.0]) * dust[..., None] * (0.603 if truck else 0.213)
    return Finish(
        "Soft rubber",
        roughness=0.535,
        metal=0.047,
        diffuse=np.clip(arr, 9.0, 144.0),
        normal=relief(h, 2.52),
    )


def tread_block(a, m, c, b, w):
    # Tapered, open underside bears on the tyre. Tilt corner normals a little
    # to catch a highlight along the rubbed rubber without a second bevel loop.
    bottom = np.array(
        [
            [-w, -0.038, 0.062],
            [w, -0.038, 0.062],
            [w, -0.038, -0.062],
            [-w, -0.038, -0.062],
        ]
    )
    crown = bottom * [0.873, 0.0, 0.898] + Y * 0.031
    uv = np.array([[0.0, 0.0], [1, 0], [1, 1], [0.0, 1.0]])
    nxz = unit((crown * ([1.0, 0.0, 1.0])) @ b)
    a.mesh(
        m, c + crown @ b, unit(b[1] + nxz * 0.183), uv * 0.163, [[0, 1, 2], [0, 2, 3]]
    )
    for i in range(4):
        j = (i + 1) % 4
        p = np.array([bottom[i], bottom[j], crown[j], crown[i]]) @ b
        normal = unit(np.cross(p[1] - p[0], p[2] - p[0]))
        n = unit(
            np.array([normal, normal, normal + b[1] * 0.157, normal + b[1] * 0.157])
        )
        a.mesh(m, c + p, n, uv * 0.099, [[0, 1, 2], [0, 2, 3]])


def wheel(k, *, design=None, rim=None):
    body = Assembly("Rolled tyre")
    d = design or DESIGNS[k]
    r, h = d.r, d.h
    paint = rim or [porcelain, chrome, chrome, green_rim, rim_black, blue_rim][k]
    big = k == 3
    r *= 0.91 if big else 1.0
    tyre = tyre_paint(big)
    n = 24 if not big else 22
    # A single handed rim. The instance across the car is turned through 180 degrees.
    profile = [
        (-0.97, 0.516),
        (-0.98, 0.871),
        (-0.743, 0.989),
        (-0.47, 1.0),
        (0.47, 1.0),
        (0.743, 0.989),
        (0.94, 0.923),
        (1.0, 0.768),
        (0.982, 0.56),
    ]
    if k in {2, 5}:
        # Rounded shoulders for the old narrow cross-ply tyres.
        profile[1:4] = [(-0.967, 0.772), (-0.794, 0.936), (-0.487, 0.997)]
        profile[5:8] = [(0.794, 0.939), (0.966, 0.808), (1.0, 0.693)]
    if big:
        profile[1] = (-0.97, 0.818)
        profile[2] = (-0.73, 0.951)
        profile[5] = (0.73, 0.951)
        profile[6] = (0.949, 0.879)
    body.revolve(tyre, (0.0, 0.0, 0.0), [(sx * h, sy * r) for sx, sy in profile], X, n)
    if big:
        for i in range(15):
            for j in (-1, 0, 1):
                b = rot_x((i + (0.179 if j == 0 else 0.0)) * tau / 15.0)
                tread_block(
                    body,
                    tyre,
                    np.array([j * h * 0.635, r * 1.019 - abs(j) * 0.019, 0.0]) @ b,
                    rot_y(0.14 * j) @ rot_z(-0.219 * j) @ b,
                    h * 0.326,
                )
    p = X * h * 0.987
    lip = 0.637 if k in (0, 1) else 0.586
    body.revolve(
        paint,
        p,
        [
            (-0.013, r * lip),
            (0.007, r * (lip - 0.009)),
            (0.005, r * (lip - 0.042)),
            (-0.013, r * (lip - 0.093)),
            (-h * 0.449, r * (lip - 0.151)),
            (-h * 0.525, r * 0.32),
            (-h * 0.289, r * 0.186),
            (-h * 0.246, 0.0),
        ],
        X,
        18,
    )
    # A real recessed bearing pocket. The tyre yaws and rotates about its
    # centre. Its inboard face must clear the stationary stub at full lock.
    socket = d.axle * 0.974
    body.revolve(
        gun,
        (0.0, 0.0, 0.0),
        [
            (socket, 0.0),
            (socket * 0.716, socket * 0.716),
            (0.0, socket),
            (0.0, r * 0.266),
            # The knobbly tyres have the deepest dish. Flare the inner
            # mouth to clear the fixed stub through full Ackermann lock.
            (-h * 1.011, r * (0.506 if big and design is not None else 0.459)),
            (-h * 0.97, r * 0.553),
        ],
        X,
        9,
    )
    if k == 1:
        body.revolve(
            chrome,
            p,
            [
                (-0.057, r * 0.403),
                (-0.018, r * 0.341),
                (-0.007, r * 0.207),
                (0.003, 0.0),
            ],
            X,
            16,
        )
    else:
        stud(
            body,
            chrome if k != 3 else green_rim,
            p - X * (h * 0.31),
            X,
            r * 0.144,
            h * 0.154,
            10,
        )
        stud(body, gunlight, p - X * h * 0.171, X, r * 0.112, h * 0.053, 8)
    if k != 1:
        # Six rounded cast bosses share the same conical seat as the
        # rim, so none of the tiny heads hover in front of the metal.
        # One radial fan per boss. Its edge sinks into the turned rim.
        depth = 0.525 - 0.076 * (0.388 - 0.32) / (lip - 0.151 - 0.32)
        for i in range(6):
            az = tau * i / 6
            point = p - h * depth * X + (Y * cos(az) + Z * sin(az)) * 0.388 * r
            radius = (0.061 if k in (0, 3) else 0.075) * r
            side = np.arange(6) * tau / 6
            vec = np.cos(side)[:, None] * Y + np.sin(side)[:, None] * Z
            edge = point + vec * radius - X * 0.038 * h
            tips = np.vstack([point + X * 0.56 * radius, edge])
            normals = np.vstack([X, unit(X + vec * 1.35)])
            ring = np.arange(1, 7)
            body.mesh(
                gun if k in (2, 4, 5) else gunlight,
                tips,
                normals,
                np.vstack([np.zeros((1, 2)), vec[:, 1:]]),
                np.c_[ring * 0, ring, np.roll(ring, -1)],
            )
    # A few chips on the bead and a valve give the spinning rim a point of reference.
    pts = [
        p + X * 0.0073 + (Z * sin(t) + Y * cos(t)) * r * (lip - 0.021)
        for t in np.linspace(0.22, 1.03, 5)
    ]
    chip(body, pts, k * 7, 4, 0.004, X)
    stud(body, ink, p + Y * r * (lip - 0.127) - X * 0.028, X, 0.011, 0.029, 5)
    return body


def suspension(k, *, design=None):
    d = design or DESIGNS[k]
    # The spring is a 1-unit vertical part with a constant wire gauge. In use the
    # axial scale varies with the two live mounting points, the other axes don't.
    a = Assembly("Spring and damper")
    radius = d.axle
    wire = radius * (0.326 if k == 3 else .241 if k==7 else 0.158)
    laps = 5.2 if k == 3 else 3.8
    t = np.linspace(0, 1, 47 if k in (3,7) else 24)
    p = np.c_[np.cos(t * tau * laps) * radius, t, np.sin(t * tau * laps) * radius]
    length = d.top - d.r
    p[:, 1] *= length
    part = Assembly("Coil")
    tube(part, coils if k in (0, 2, 3, 5) else chrome, p, wire, 5 if k in (3,7) else 4)
    a.join(part, basis=np.diag([1.0, 1 / length, 1.0]))
    a.bar(polished, (0, 0, 0), (0, 1.0, 0), radius * 0.376, 6, False)
    for s in (0.0, 0.965):
        a.bar(gun, (0, s, 0), (0, s + 0.035, 0), radius * 1.212, 7)
    return a


def hub(k, *, design=None):
    d = design or DESIGNS[k]
    a = Assembly("Hub carrier")
    a.bar(
        gun,
        (-d.pin - 0.059, 0.0, 0.0),
        (0.0, 0.0, 0.0),
        d.axle * (0.573 if k == 3 else 0.644),
        8,
        False,
    )
    # A captive round bearing turns freely in the matching concave cup.
    ball = d.axle * 0.814
    a.revolve(
        gun,
        (0.0, 0.0, 0.0),
        [
            (-ball * 0.711, ball * 0.711),
            (0.0, ball),
            (ball * 0.711, ball * 0.711),
            (ball, 0.0),
        ],
        X,
        8,
    )
    if k in (2, 3, 5):
        # The steel upright is fixed to the axle, never to the
        # spinning tyre. The lower eye travels with the damper foot.
        p = np.array([-d.pin, 0.0, 0.0])
        size = d.axle
        a.bar(gun, p - Y * size, p + Y * size * 0.48, size * 0.873, 7, False)
        stud(a, gunlight, p - Z * 0.069, -Z, size * 0.56, 0.023, 6)
        a.bar(
            gun,
            p + X * size * 0.55,
            p + X * (d.pin - d.h - (0.119 if k == 3 else 0.051)),
            size * 0.864,
            7,
            False,
        )
    if k in {2, 5}:
        # Yoke and clevis at the outside of each open-wheel car. This support
        # travels with the hub. Its forward ends stay inboard of the turned rim.
        end = np.array([-(d.h + 0.078), 0.0, 0.0])
        foot = np.array([-d.pin, 0.0, 0.0])
        for sign in (-1, 1):
            corner = foot + Z * 0.141 * sign
            a.bar(gunlight, corner, end, 0.026, 7, False)
            a.bar(gun, corner, foot, 0.029, 7, False)
        stud(a, polished, foot - Z * 0.124, -Z, 0.037, 0.023, 8)
    a.bar(
        coils if k == 3 else gun,
        (-d.pin, -0.01, 0.0),
        (-d.pin, 0.129, 0.0),
        d.axle * 0.531,
        6,
        False,
    )
    return a


def arm(k, *, design=None):
    a = Assembly("Wishbone")
    for s in (-1.0, 1.0):
        a.bar(
            gunlight if k in (2, 3, 5) else gun,
            (0.0, 0.0, s * 0.081),
            (1.0, 0.0, 0.0),
            (design or DESIGNS[k]).axle * (0.532 if k in (2, 3, 5) else 0.39),
            6,
            False,
        )
    return a


# Light centres and exhaust sockets. Each positive lateral coordinate is mirrored.
# The same tables drive the lamps in Blender and moving, shadowed game lighting.
HEAD = [
    (0.493, 0.703, -1.314),
    (0.468, 0.62, -1.416),
    (0.253, 0.449, -1.465),
    (0.474, 1.349, -1.459),
    (0.389, 0.481, -1.332),
    (0.422, 0.455, -1.467),
]
STOP = [
    (0.532, 0.6, 1.335),
    (0.502, 0.501, 1.399),
    (0.26, 0.53, 1.429),
    (0.506, 1.283, 1.513),
    (0.34, 0.47, 1.502),
    (0.352, 0.614, 1.451),
]
EXHAUST = [
    [(0.32, 0.196, 1.327)],
    [(-0.252, 0.189, 1.356), (0.0, 1.564, 1.099)],
    [(0.0, 0.339, 1.382)],
    [(-0.363, 1.01, 1.376), (0.363, 1.01, 1.376)],
    [(x, 0.218, 1.466) for x in (-0.349, -0.244, 0.244, 0.349)],
    [(-0.719, 0.319, 0.422), (0.719, 0.319, 0.422)],
]
