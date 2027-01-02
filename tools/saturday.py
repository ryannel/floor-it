"""Wind-up radio alarm, tube television and a cassette with turning hubs.

The static shells and the moving details share their seat centres with Rust
through routes.rs. Distances are arc lengths on the very same tape as the tyres.
"""

from after_school import *
from paths import SNOOZE, TV, REWIND, smooth
from scipy.interpolate import CubicSpline

milk = sw("Piano keys", 0xEEE3C5, 0.377, 0.08)
plastic = sw("Bakelite", 0x383641, 0.41, 0.13)
carbon = sw("Tire black", 0x211E2C, 0.58, 0.04)
brown = sw("Veneer", 0x6C3729, 0.51)
redkey = sw("Alarm", 0xE62022, 0.29, 0.12, 0.17)
steel = sw("Anodised", 0xAEB4CB, 0.31, 0.63)
corn = sw("Pickup", 0xFFC627, 0.342, 0.141, 0.09)
rose = sw("Radio red", 0xFF3B22, 0.23, 0.04, 0.86)
screen = sw("Smoked plastic", 0x1C0C19, 0.28, 0.158)
moss = sw("Player light", 0x9EFF76, 0.232, 0.13, 0.69)
turq = sw("Lagoon", 0x0EA9AF, 0.31, 0.15, 0.033)
violet = sw("Grape soda", 0x7030C4, 0.296, 0.29, 0.071)
lead = sw("AV cable", 0x28232C, 0.63, 0.089)
casing = sw("ABS", 0xCECBBF, 0.46, 0.046)
shimmer = sw("Opal", 0xB4EBFD, 0.23, 0.66, 0.082)


@memo(None)
def art(index):
    with Image.open(HOME / "art/bedroom/saturday.png") as im:
        q = im.width // 2
        x, y = index % 2 * q, index // 2 * q
        tex = np.array(
            im.convert("RGB")
            .crop((x + 3, y + 3, x + q - 3, y + q - 3))
            .resize((768, 768), Image.Resampling.LANCZOS)
        )
    if index == 0:
        # Printed on the phosphor side of the curved tube.
        tex = tex.astype("float32")
        tex[2::3] *= 0.79
        return Finish(
            "Seaside circuit",
            roughness=0.24,
            diffuse=tex,
            glow=(0.56, 0.64, 0.74),
            emission=tex,
        )
    grain = tex.mean(axis=-1).astype("float32")
    h = grain - cv2.GaussianBlur(grain, (0, 0), 2)
    return Finish(
        ["", "Rocket kids", "Kickflip", "Overnight bag"][index],
        diffuse=tex,
        roughness=[0.48, 0.46, 0.63, 0.892][index],
        normal=relief(h / 32.0, 0.29),
    )


def cord(a, mat, radius, *points):
    pts = np.array(points, dtype=float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    curve = CubicSpline(s, pts, bc_type="natural")
    path = curve(np.linspace(0, s[-1], max(12, round(s[-1] * 1.3))))
    path[:, 1] = np.maximum(path[:, 1], radius * 0.94)
    line(a, mat, path, radius, 7)


def bands(a, colours, c, x, y):
    # Strips of fluorescent vinyl.
    for i, colour in enumerate(colours):
        decal(a, colour, c + y * (i + 0.497), x, y * 1.014)


def dial(a, c, dx=1.0):
    cyl(a, carbon, c, 1.19 * dx, 0.83 * dx, Z, 20)
    cyl(a, rim, c + Z * 0.38 * dx, 1.072 * dx, 0.41 * dx, Z, 20)
    cyl(a, plastic, c + Z * 0.566 * dx, 0.94 * dx, 0.136 * dx, Z, 20)
    a.box(
        milk,
        c + np.array([0.186, 0.44, 0.667]) * dx,
        (0.144 * dx, 0.742 * dx, 0.124 * dx),
        rot_z(-0.293),
    )
    for k in range(13):
        b = rot_z((k - 6) * 0.37)
        a.box(
            milk,
            c + b[1] * 1.415 * dx + Z * 0.113 * dx,
            (0.125 * dx, 0.289 * dx, 0.151 * dx),
            b,
        )


def clock(a):
    # Origin is the centre of the red clock display. Deep glass with a
    # silver lip, FM dial, chunky radio presets and little slip-proof feet.
    for s in (-1, 1):
        for side in (-1, 1):
            cyl(a, ink, (s * 10.4, -5.736, -5.7 + 3.06 * side), 1.142, 1.32, Y, 10)
    rounded(a, brown, (0, 0, -6.02), (29.16, 11.38, 11.14), 1.526, q=3)
    rounded(a, cream, (0, 0, -1.7), (29.32, 11.46, 2.38), 1.124)
    rounded(a, plastic, (0, 0, -1.064), (29.061, 11.185, 1.5), 0.72)
    rounded(a, carbon, (0, -0.033, -0.653), (20.87, 8.69, 1.12), 0.49)
    rounded(a, steel, (0, 0, -0.298), (20.36, 8.113, 0.42), 0.202)
    rounded(a, screen, (0, 0, -0.164), (19.87, 7.77, 0.328), 0.14)
    decal(
        a,
        label("AM", 0xFF7852, size=128, glow=0.52),
        np.array([8.41, 2.194, 0.047]),
        X * 1.63,
        Y * 0.938,
    )
    for i in range(-9, 10):
        a.box(
            ink, (12.48, i * 0.429, -0.282), (2.28 if abs(i) < 8 else 1.77, 0.19, 0.117)
        )
        a.box(
            steel,
            (12.48, i * 0.429 + 0.101, -0.244),
            (2.23 if abs(i) < 8 else 1.732, 0.037, 0.086),
        )
    for s in (-1, 1):
        dial(a, np.array([-12.473, s * 2.15, -0.305]), 0.881)
    for i in range(6):
        x = i * 2.077 + 1.53
        rounded(
            a,
            [milk, milk, milk, milk, milk, redkey][i],
            (x, 5.723, -5.0),
            (1.63, 0.88, 3.04),
            0.19,
            q=1,
        )
    rounded(a, redkey, (-5.507, 5.77, -4.75), (10.32, 1.061, 3.82), 0.413)
    for i in range(4):
        x = i * 2.16 - 8.99
        a.box(brown, (x, 6.273, -4.67), (0.162, 0.091, 2.37))
    for t in range(4):
        a.box(pale, (-1.0, -4.726 + t * 0.227, -0.264), (16.2, 0.068, 0.084))
    for j in range(39):
        h = 0.716 if j % 5 == 0 else 0.312
        a.box(milk, (j * 0.408 - 8.7, -4.484, -0.257), (0.063, h, 0.091))
    a.box(redkey, (-4.292, -4.44, -0.174), (0.153, 0.916, 0.107))
    decal(
        a, label("FM", 0xFFDA77), np.array([8.735, -4.442, -0.247]), X * 1.5, Y * 0.636
    )
    a.bar(steel, (9.0, 4.0, -8.3), (14.6, 20.27, -11.0), 0.122, 8)
    a.ball(steel, (14.6, 20.27, -11.0), (0.344, 0.344, 0.344), 10, 6)


def skateboard(a):
    # Concave pressed maple deck tipped against the side of the toy chest.
    # Local +Z points towards the trucks and the screen printed dinosaur.
    u = np.linspace(-1, 1, 39)
    v = np.linspace(-1, 1, 7)
    U, V = np.meshgrid(u, v, indexing="ij")
    xx = V * 6.87 * np.sqrt(1.0 - np.maximum(0, (abs(U) - 0.728) / 0.273) ** 2)
    yy = U * 19.56
    zz = -0.47 * V**2 - 1.773 * np.maximum(0, (abs(U) - 0.704) / 0.291) ** 1.39
    p = np.stack([xx, yy, zz], axis=-1)
    uv = np.stack([0.5 + xx / 13.74, 0.5 - yy / 39.12], axis=-1)
    a.grid(art(3), p, uv)
    a.grid(ink, p - Z * 0.41, uv, flip=True)
    for edge in [p[:, 0], p[:, -1], p[0], p[-1]]:
        line(a, timber, edge - Z * 0.209, 0.251, 7)
    # Silk-screen ink follows the actual curve of the board.
    dims = np.linspace(-1.0, 1.0, 16)
    y, x = np.meshgrid(dims, dims, indexing="ij")
    a.grid(
        art(2),
        np.stack([x * 6.66, y * 8.46, -0.47 * (x * 6.66 / 6.87) ** 2 + 0.057], axis=-1),
        np.stack([0.5 + x * 0.5, 0.5 - y * 0.5], axis=-1),
    )
    for sign in (-1, 1):
        y = sign * 11.71
        rounded(a, carbon, (0, y, 0.27), (4.36, 3.8, 0.642), 0.316, q=1)
        rounded(a, steel, (0, y, 0.91), (3.1, 2.92, 1.71), 0.455, q=1)
        cyl(a, steel, (0, y, 2.39), 0.632, 11.28, X, 12)
        for side in (-1, 1):
            p = np.array([5.19 * side, y, 2.39])
            cyl(a, corn, p, 1.918, 2.53, X, 24)
            cyl(a, ink, p + X * side * 1.252, 0.984, 0.208, X, 16)
            cyl(a, steel, p + X * side * 1.38, 0.568, 0.416, X, 8)


def membrane(a, p, b, width, depth, finish, ring):
    """Press a thin switch into the boards. Both ends roll up onto the
    contact. A raised box used to kick a rear wheel out in a broadslide.
    The metal surround, face and tyre sweeps share one continuous profile.
    """

    def band(inset, h):
        x, z = width / 2 - inset, depth / 2 - inset
        r = 0.18 - inset * 0.19
        octagon = [
            (-x + r, z),
            (x - r, z),
            (x, z - r),
            (x, -z + r),
            (x - r, -z),
            (-x + r, -z),
            (-x, -z + r),
            (-x, z - r),
        ]
        return np.array(
            [p + b[0] * i + b[2] * j + Y * h for i, j in [*octagon, octagon[0]]]
        )

    with lays(a, Coating.TAPE):
        rim = band(0.0, 0.002)
        for mat, dx, h in [
            (carbon, 0.148, 0.014),
            (ring, 0.296, 0.022),
            (finish, 0.418, 0.034),
        ]:
            edge = band(dx, h)
            a.grid(mat, np.stack([rim, edge]))
            rim = edge
        top = np.concatenate([[p + Y * 0.034], rim])
        face = [[0, i, i + 1] for i in range(1, len(top) - 1)]
        a.mesh(finish, top, np.tile(Y, (len(top), 1)), top[:, [0, 2]], face)


def alarm(a, w):
    from sill import nook

    nook(a, clock)
    box = Assembly("Overnight bag")
    rounded(box, art(3), (0.0, 7.39, 0.0), (26.0, 14.78, 12.76), 2.88, q=4, rep=0.047)
    rounded(box, milk, (0.0, 12.67, 0.0), (26.01, 0.31, 12.81), 0.14, q=1)
    rounded(box, turq, (0.0, 6.49, 6.37), (18.0, 8.26, 1.18), 0.534, q=2)
    bands(box, [redkey, chart, turq], np.array([0.0, 5.31, 7.011]), X * 17.82, Y * 0.86)
    a.join(box, (-7.0, 0.0, -128.3), rot_y(-0.18))
    deck = Assembly("Thrash")
    skateboard(deck)
    b = rot_z(-0.2) @ rot_x(-0.25) @ rot_y(-0.27)
    feet = min((v[0] @ b)[:, 1].min() for m, v in deck.batches())
    a.join(deck, (-6.3, -feet, -117.8), b)
    # A wired red snooze switch. Its footprint matches the contact surface.
    s, x = SNOOZE
    b = w.frame(s, x)
    p = w.point(s, x)
    membrane(a, p, b, 4.52, 4.52 * 0.817, redkey, steel)
    decal(
        a,
        label("SNOOZE", 0xFFF4BB, glow=0.33),
        p + Y * 0.039,
        b[0] * 3.48,
        -b[2] * 1.49,
    )
    cord(
        a,
        redkey,
        0.072,
        (-37.965, 18.538, -123.813),
        (-36.91, 17.69, -122.602),
        (-35.884, 17.574, -116.3),
        (-36.18, 17.58, -113.987),
        (-36.394, 17.439, -112.897),
        (-36.64, 16.37, -112.47),
        (-36.69, 13.211, -112.204),
        (-37.413, 6.898, -111.78),
        (-38.362, 1.314, -111.033),
        (-39.758, 0.219, -110.061),
        (-40.8, 0.139, -109.14),
        (-43.0, 0.165, -105.0),
        (-42.12, 0.166, -101.0),
        (-46.2, 0.136, -94.5),
        p - b[0] * 3.47 + Y * 0.073,
        p - b[0] * 2.04 + Y * 0.062,
    )
    from pennants import across_room

    across_room(a)


def television(a):
    # 4:3 curved tube in a deep graphite cabinet. Origin is the centre of
    # the faceplate. There is physical setback behind the rim for the glass.
    for sign in (-1, 1):
        rounded(a, ink, (sign * 13.4, -16.31, -8.17), (7.81, 1.67, 13.43), 0.64, q=1)
    rounded(a, plastic, (0, -0.7, -8.87), (41.1, 30.18, 13.65), 1.843, q=3)
    rounded(a, carbon, (0, -0.5, -19.63), (30.62, 25.9, 12.79), 1.64)
    rounded(a, ink, (0, -0.521, -25.03), (17.47, 20.56, 6.21), 1.62)
    rounded(a, ink, (0, -0.69, -1.784), (41.58, 30.42, 3.54), 1.46, q=3)
    rounded(a, plastic, (0, -0.6, -1.158), (41.3, 30.24, 2.77), 1.2, q=3)
    rounded(a, ink, (0, 0.68, 0.196), (32.83, 25.23, 1.08), 0.53, q=2)
    u, v = np.meshgrid(np.linspace(-1, 1, 39), np.linspace(-1, 1, 34))
    xx = u * (15.762 - 0.541 * np.abs(v) ** 10)
    yy = v * (11.57 - 0.65 * np.abs(u) ** 10)
    zz = 1.84 - 0.634 * u * u - 0.36 * v * v
    p = np.stack([xx, yy + 0.66, zz], axis=-1)
    a.grid(art(0), p, np.stack([(u + 1) * 0.5, (1 - v) * 0.5], axis=-1))
    for edge in [p[:, 0], p[:, -1], p[0], p[-1]]:
        line(a, carbon, edge, 0.314, 8)
    for sign in (-1, 1):
        rounded(a, ink, (sign * 18.319, 0.68, 0.139), (3.139, 24.3, 0.446), 0.202, q=1)
        for j in range(47):
            a.box(
                plastic, (sign * 18.33, 12.0 - j * 0.493, 0.338), (2.93, 0.246, 0.112)
            )
        for j in range(14):
            a.box(ink, (sign * 20.52, 10.47 - j * 0.514, -9.41), (0.2, 0.324, 8.85))
        rounded(a, ink, (sign * 12.47, -13.52, 0.118), (7.17, 1.455, 0.46), 0.226, q=1)
    for j, m in enumerate([corn, milk, redkey]):
        p = np.array([-14.7 + j * 2.15, -13.53, 0.39])
        cyl(a, m, p, 0.568, 0.538, Z, 20)
        cyl(a, carbon, p + 0.267 * Z, 0.284, 0.194, Z, 12)
    for j in range(4):
        rounded(
            a,
            plastic,
            (10.12 + j * 1.14, -13.496, 0.385),
            (0.813, 0.862, 0.487),
            0.16,
            q=1,
        )
    cyl(a, moss, (8.286, -13.41, 0.331), 0.153, 0.361, Z, 12)
    cyl(a, steel, (14.869, -13.47, 0.39), 0.574, 0.55, Z, 16)
    decal(
        a,
        label("SUNNY", 0xDCDBD2, size=128, slant=0.12),
        np.array([0.0, -13.62, 0.31]),
        X * 4.68,
        Y * 0.818,
    )


def controller(a, m):
    # Chunky pads with two shoulders, analogue stick, a real D-pad and
    # separately moulded buttons. The backs settle into the throw.
    for sign in (-1, 1):
        b = rot_z(sign * 0.18)
        rounded(a, m, (sign * 6.38, -1.15, 0.0), (6.0, 12.46, 4.35), 2.134, b, 4)
        rounded(a, ink, (sign * 6.1, 5.208, -0.634), (4.631, 1.541, 2.55), 0.71, b, 2)
    rounded(a, ink, (0, 0.44, 0.0), (18.14, 8.84, 3.94), 1.78, q=3)
    rounded(a, m, (0, 0.683, 0.33), (17.73, 8.55, 3.819), 1.84, q=3)
    p = np.array([-5.79, 1.41, 2.093])
    cyl(a, plastic, p, 2.75, 0.459, Z, 28)
    cyl(a, ink, p + 0.225 * Z, 2.62, 0.108, Z, 28)
    for j in range(4):
        b = rot_z(j * pi * 0.5)
        rounded(
            a, steel, p + b[1] * 1.23 + Z * 0.487, (1.316, 2.11, 0.621), 0.207, b, 1
        )
        a.box(ink, p + b[1] * 1.658 + Z * 0.817, (0.704, 0.224, 0.036), b)
    rounded(a, steel, p + 0.467 * Z, (1.31, 1.31, 0.748), 0.22, q=1)
    for j, col in enumerate([redkey, corn, turq, moss]):
        b = rot_z(j * pi * 0.5 + 0.198)
        q = np.array([5.74, 1.06, 2.116]) + b[0] * 2.011
        cyl(a, ink, q, 1.236, 0.545, Z, 20)
        a.revolve(
            col,
            q,
            [
                (0.241, 0.89),
                (0.286, 1.008),
                (0.825, 1.008),
                (0.997, 0.91),
                (0.998, 0.72),
            ],
            Z,
            26,
        )
        cyl(a, col, q + 0.879 * Z, 0.794, 0.31, Z, 16)
    for j in range(2):
        x = -1.24 + j * 2.46
        rounded(
            a, plastic, (x, 1.79, 2.449), (1.85, 0.669, 0.792), 0.291, rot_z(0.28), 2
        )
        q = np.array([x * 2.166, -2.131, 2.243])
        cyl(a, plastic, q, 1.684, 0.57, Z, 16)
        cyl(a, ink, q + 0.653 * Z, 0.758, 1.01, Z, 12)
        spoke(a, carbon, q + 1.164 * Z, Z, 1.424, 0.846, 16)
        band(a, plastic, q + 2.015 * Z, Z, 1.223, 0.041, 0.09, 16)
    decal(a, label("1 · 2", 0xF5D798), np.array([0, 3.288, 2.27]), X * 3.23, Y * 0.75)


def console(a):
    for sign in (-1, 1):
        cyl(a, ink, (sign * 8.74, 0.34, 1.0), 0.86, 0.673, Y, 12)
    rounded(a, casing, (0, 3.17, 0.0), (22.237, 5.112, 15.88), 1.284, q=3)
    rounded(a, plastic, (0, 3.0, 0.0), (22.3, 0.37, 15.93), 0.18, q=1)
    cyl(a, milk, (0, 5.48, 0.0), 6.543, 1.04, Y, 36)
    cyl(a, ink, (0, 5.96, 0.0), 6.11, 0.21, Y, 36)
    cyl(a, casing, (0, 6.08, 0.0), 5.893, 0.32, Y, 36)
    for j in range(3):
        a.box(plastic, (0, 6.23, 2.0 + j * 0.492), (4.0 - 0.61 * j, 0.436, 0.272))
    for s in (-1, 1):
        spoke(a, steel, (s * 8.73, 5.619, 3.122), Y, 1.465, 0.623, 18)
        p = np.array([s * 4.0, 1.912, 7.89])
        rounded(a, ink, p, (5.79, 1.578, 0.575), 0.261, q=1)
        rounded(a, lead, p + Z * 0.759, (4.754, 1.396, 1.716), 0.389, q=1)
        a.box(steel, p + Y * 2.207, (7.26, 1.056, 0.416))
        for j in range(14):
            a.box(ink, (s * 11.11, 4.07, 5.0 - 0.733 * j), (0.19, 1.221, 0.394))
    cyl(a, moss, (-8.527, 3.46, 7.88), 0.331, 0.394, Z, 14)


def video(a, index, sleeve=True):
    # A two-piece black VHS cassette, with white toothed tape spools.
    colour = [purple, coral, turq, chart][index % 4]
    if sleeve:
        rounded(a, colour, (0, 0, 0), (11.07, 18.09, 2.98), 0.364, q=1)
        rounded(a, ink, (0, -0.826, 1.439), (10.84, 15.52, 0.192), 0.071, q=1)
        decal(a, art(1), np.array([0.0, 0.252, 1.582]), X * 10.56, Y * 14.106)
        decal(
            a,
            label("ROCKET KIDS", 0xFFF9BD, size=256, slant=0.15),
            np.array([0.0, 8.117, 1.619]),
            X * 9.39,
            Y * 1.27,
        )
        bands(
            a, [redkey, corn, turq], np.array([0, -8.157, 1.612]), X * 10.572, Y * 0.28
        )
    else:
        rounded(a, carbon, (0, 0, 0), (10.46, 18.01, 2.74), 0.271, q=1)
        rounded(a, plastic, (4.411, 0, 1.242), (1.464, 17.87, 0.333), 0.134, q=1)
        for sign in (-1, 1):
            t = np.array([-0.31, sign * 5.61, 1.436])
            rounded(a, ink, t, (6.714, 5.824, 0.234), 0.113, q=1)
            cyl(a, plastic, t + 0.098 * Z, 2.781, 0.193, Z, 24)
            cyl(a, milk, t + 0.216 * Z, 1.693, 0.277, Z, 20)
            cyl(a, carbon, t + 0.394 * Z, 1.204, 0.118, Z, 20)
            for k in range(6):
                b = rot_z(k * pi / 3)
                a.box(milk, t + b[0] * 1.07 + Z * 0.417, (0.519, 0.518, 0.192), b)
        a.box(pale, (-0.63, 0.0, 1.412), (6.414, 4.27, 0.125))
        decal(
            a,
            label("SAT AM", 0x183154),
            np.array([-0.67, 0.0, 1.516]),
            X * 5.483,
            Y * 1.489,
        )


def floor_pose(a, fn, x, z, b, *args):
    piece = Assembly("Display")
    fn(piece, *args)
    h = min(float((v[0] @ b)[:, 1].min()) for m, v in piece.batches())
    a.join(piece, (x, -h, z), b)


def tv_stand(a):
    # A corner TV cart. Origin is on the floor below the face of the CRT.
    # The tube needs all the depth behind the shelf. Keep the two bay
    # openings high enough for the lid and the plugs on the front to clear.
    from sleepover import DARK, PINE, BRASS

    for side in (-1, 1):
        for end in (-1, 1):
            c = X * 22.11 * side + Z * (-12.99 + 12.355 * end)
            cyl(a, carbon, c + Y * 0.995, 0.98, 0.89, X, 16)
            cyl(a, BRASS, c + Y * 0.995, 0.447, 1.123, X, 12)
            cyl(a, ink, c + Y * 2.013, 0.891, 0.874, Y, 12)
        rounded(
            a,
            PINE,
            (side * 24.476, 8.118, -12.941),
            (1.284, 10.273, 30.912),
            0.182,
            rep=0.047,
        )
    rounded(a, DARK, (0.0, 7.981, -27.41), (48.0, 9.219, 0.648), 0.128, rep=0.069)
    rounded(a, PINE, (4.331, 8.241, -12.767), (1.201, 10.276, 30.371), 0.207, rep=0.048)
    for y, h in ((2.816, 1.114), (13.477, 1.392)):
        rounded(a, PINE, (0.0, y, -13.02), (51.367, h, 32.181), 0.287, rep=0.044)
        rounded(
            a, DARK, (0.0, y - 0.198, 3.073), (50.98, 0.271, 0.118), 0.052, rep=0.05
        )
    # Feet on the table, not through its top or balancing on the fascia.
    part(a, television, (0.0, 14.173 + 17.145, 0.0), np.eye(3))
    space = 3.373
    part(a, console, (-8.66, space, -7.521), np.eye(3))
    # Three worn sleeves, one pushed almost to the back.
    for j in range(3):
        part(
            a,
            video,
            (14.039, space + 1.492 + j * 3.073, -8.067 - j * 0.682),
            rot_x(-pi * 0.5) @ rot_y(0.027 - 0.019 * j),
            j,
        )
        p = np.array([14.039, space + 1.492 + j * 3.073, 0.978 - j * 0.682])
        b = rot_y(0.027 - 0.019 * j)
        rounded(a, cream, p + 0.179 * b[2], (8.765, 1.99, 0.052), 0.026, b)
        decal(
            a,
            label(["CARTOONS", "HOLIDAY", "SAT AM"][j], 0x29354A),
            p + b[2] * 0.225,
            b[0] * 7.74,
            b[1] * 1.18,
        )
    # Composite video, left and right audio. Let them hang over the rim
    # and run back into the open bay rather than disappearing into the floor.
    for j, col in enumerate([corn, milk, redkey]):
        t = np.array([-14.7 + j * 2.15, 31.318 - 13.53, 0.61])
        a.bar(col, t, t + Z * 2.49, 0.42, 12)
        x = -17.91 - j * 0.697
        cord(
            a,
            lead,
            0.134,
            t + Z * 2.46,
            t + Z * 4.32 - Y * 1.034,
            (x, 11.31, 5.291),
            (x - 0.163, 6.127, 3.83),
            (x - 2.293, 4.413, 0.716),
            (x - 0.41, 4.491, -15.86),
            (-14.41 + j * 1.351, 5.187, -15.612),
        )


def arcade(a, w):
    tube = rot_y(-1.02)
    at = np.array([220.0, 0.0, -109.5])
    part(a, tv_stand, at, tube)
    # The two pads are actually plugged in, with strain relief on the top
    # of each. Tape the leads to the boards so they can be run over.
    from blanket import crest, flannel, HANDSETS, PAD_TILT, MOVIE, VHS_TILT
    from atelier import stock

    flannel(a)
    for i, (name, col) in enumerate([("Mulberry", 0x785094), ("Tidal blue", 0x187F89)]):
        c = stock(name, "shop", 3, 0.377, 0.035, colour=col, bump=0.062, micro=0.045)
        x, z, angle = HANDSETS[i]
        b = rot_z([0.031, -0.032][i]) @ rot_x(PAD_TILT) @ rot_y(angle)
        pad = Assembly("Controller")
        controller(pad, c)
        shell = np.concatenate([points @ b for _, (points, _, _, _) in pad.batches()])
        support = crest(shell[:, 0] + x, shell[:, 2] + z) - shell[:, 1]
        y = float(support.max()) - 0.121
        anchor = np.array([x, y, z])
        a.join(pad, anchor, b)
        p = anchor + b[1] * 5.338
        a.bar(lead, p - b[1], p + b[1] * 1.396, 0.416, 10)
        cable = np.array([-12.66 + 8.0 * i, 5.286, 1.913])
        station = 386.29 + 0.734 * i
        # The lead droops down the blanket and lies flat under two quiet
        # pieces of tape where it crosses the lane.
        knots = np.array(
            [
                at + cable @ tube,
                at + (cable + Z * 2.126) @ tube,
                (204.0 + i * 5.282, 0.878, -112.0 + i * 0.814),
                w.point(station, -10.0, 0.128),
                w.point(station, -6.0, 0.128),
                w.point(station, 0.0, 0.128),
                w.point(station, 6.0, 0.128),
                w.point(station, 11.0, 0.205),
                (185.0 + 5.31 * i, 0.288, -81.923),
                (174.0 + 17.46 * i, 0.275, -75.388),
                (x - 0.416, 1.3, z - 10.191),
                p + b[1] * 1.398,
                p + b[1] * 0.474,
            ]
        )
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(knots, axis=0), axis=1))]
        curve = CubicSpline(t, knots, bc_type="natural")
        distance = np.linspace(0, t[-1], 453)
        path = curve(distance)
        xz = path[:, ::2]
        clearance = crest(*xz.T) + 0.257
        # A cable can bridge a dip, but never dives through the cloth.
        rise = np.maximum(0.0, clearance - path[:, 1])
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        bend = np.abs(arc[:, None] - arc[None, :])
        path[:, 1] = np.maximum(
            0.128, path[:, 1] + np.maximum(0.0, rise[None, :] - 0.241 * bend**2).max(1)
        )
        from thrum_pipeline.asset.fabrication.bends import bent_section

        # A flat twin lead pressed down between the two pieces of tape.
        # Bring its underside to the wood. Previously the round lead
        # hovered above the boards and intersected low front aprons.
        pressed = smooth((distance - t[3] + 1.1) / 2.4) * smooth((t[7] + 0.5 - distance) / 2.4)
        scale = 1. - .42 * pressed
        path[:, 1] += pressed * (.078 - path[:, 1])
        sheath, normals = bent_section(path, 0.134, 8)
        sheath[..., 1] = path[:, None, 1] + (sheath[..., 1] - path[:, None, 1]) * scale[:, None]
        normals[..., 1] /= scale[:, None]
        normals = unit(normals)
        a.grid(lead, sheath, normal=normals)
    for side in (-1.0, 1.0):
        # Press the masking tape down over the cable ends, in the same
        # place on the rug and the floor that the wheels read.
        b = w.frame(386.65)
        base = w.point(386.65, 7.89 * side, 0.0)
        u, v = np.meshgrid(np.linspace(-1.0, 1.0, 3), np.linspace(-1.0, 1.0, 17))
        h = 0.023 + 0.154 * np.exp(-(((np.abs(v) - 0.29) / 0.244) ** 2))
        p = base + np.stack((u * 1.477, h, v * 1.351), axis=-1) @ b
        with lays(a, Coating.TAPE):
            a.grid(tape, p, flip=True)
    # The tape lies on the floor, printed side up. Its empty case
    # sits in a shallow depression on the tapered end of the throw.
    p = w.point(453.0, -16.98)
    floor_pose(
        a, video, p[0], p[2], rot_x(-pi * 0.5) @ rot_y(0.638) @ w.frame(453.0), 0, False
    )
    x, z, angle = MOVIE
    b = rot_x(VHS_TILT) @ rot_y(angle)
    case = Assembly("The empty sleeve")
    video(case, 0, True)
    shell = np.concatenate([points @ b for _, (points, _, _, _) in case.batches()])
    y = float(np.max(crest(shell[:, 0] + x, shell[:, 2] + z) - shell[:, 1])) - 0.078
    a.join(case, (x, y, z), b)


def cassette(a):
    # A C90 in a cardboard sleeve above the roadway. The moving hubs are
    # their own instances. The tape around each centre is fixed to the shell.
    c = Y * 13.79
    rounded(a, cream, c, (25.25, 14.18, 2.38), 1.027, q=3)
    # B-side visible above the railway tin on the return journey. A tinted
    # panel, pads and a strip of hand-labelled tape wrap the same case.
    rounded(a, carbon, c - Z * 1.038, (24.73, 13.66, 0.643), 0.298, q=3)
    rounded(a, milk, c + Y * 0.949 - Z * 1.387, (22.817, 9.643, 0.147), 0.071, q=2)
    bands(a, [coral, redkey, violet], c - Z * 1.471 - Y * 3.556, -22.801 * X, 0.437 * Y)
    decal(
        a,
        label("SIDE B", 0x382F44, slant=0.12),
        c + Y * 4.05 - Z * 1.471,
        -X * 5.055,
        Y * 1.721,
    )
    for sign in (-1, 1):
        p = c + X * sign * 5.6 + Y * 0.24
        cyl(a, brown, p - Z * 1.416, 2.503, 0.139, Z, 27)
        cyl(a, plastic, p - Z * 1.476, 1.737, 0.124, Z, 24)
        band(a, steel, p - Z * 1.542, -Z, 1.977, 0.045, 0.146, 26)
        for t in range(6):
            b = rot_z(t * pi / 3)
            rounded(
                a, casing, p - Z * 1.519 + b[1] * 1.166, (0.421, 0.454, 0.131), 0.04, b
            )
        for dy in (-1, 1):
            t = c + X * sign * 11.361 + Y * dy * 5.648
            cyl(a, steel, t - Z * 1.377, 0.215, 0.104, Z, 18)
            a.box(ink, t - 1.446 * Z, (0.285, 0.057, 0.046), rot_z(0.423 * sign * dy))
    rounded(a, carbon, c + 0.884 * Z, (25.0, 13.96, 0.996), 0.491, q=2)
    rounded(a, corn, c + 1.374 * Z + 0.774 * Y, (23.572, 10.631, 0.301), 0.144, q=2)
    rounded(a, milk, c + 1.521 * Z + 1.892 * Y, (23.1, 7.919, 0.213), 0.101, q=1)
    bands(a, [coral, redkey, violet], c - 3.635 * Y + 1.618 * Z, X * 23.116, Y * 0.921)
    decal(
        a,
        label("MIX 99", 0x212845, size=256, slant=0.14),
        c + 4.366 * Y + 1.684 * Z,
        X * 10.67,
        Y * 2.013,
    )
    rounded(a, ink, c + 0.267 * Y + 1.692 * Z, (18.74, 5.62, 0.35), 0.172, q=1)
    for j in range(13):
        h = 0.923 if j % 3 == 0 else 0.525
        a.box(milk, c + np.array([(j - 6) * 0.423, 0.49, 1.899]), (0.068, h, 0.116))
    for sign in (-1, 1):
        p = c + np.array([sign * 5.6, 0.24, 1.864])
        band(a, steel, p, Z, 2.586, 0.157, 0.16, 28)
        cyl(a, brown, p, 0.0 + 2.251, 0.26, Z, 28)
        for side in (-1, 1):
            t = c + np.array([sign * 11.31, side * 5.628, 1.59])
            cyl(a, steel, t, 0.291, 0.073, Z, 10)
            a.box(ink, t + 0.051 * Z, (0.348, 0.093, 0.027), rot_z(0.51))
        cyl(a, carbon, c + np.array([sign * 9.711, 3.98, 1.642]), 0.862, 0.188, Z, 20)
        cyl(a, corn, c + np.array([sign * 9.711, 3.98, 1.761]), 0.458, 0.149, Z, 20)
    # A homemade label. Child-sized felt-pen arrows below the window.
    for sign in (-1, 1):
        a.box(plastic, c + np.array([sign * 5.61, -5.398, 1.43]), (4.784, 1.496, 0.158))
        for dx in [-0.71, 0.155, 0.984]:
            cut(
                a,
                chart,
                c + np.array([sign * 5.61 + dx, -5.38, 1.53]),
                [(-0.493, 0), (0.227, 0.547), (0.227, -0.547)],
            )
    decal(
        a,
        label("A", 0xFFDE58),
        c - 10.59 * X - 5.39 * Y + 1.465 * Z,
        X * 1.52,
        Y * 1.56,
    )
    decal(
        a,
        label("B", 0xFFDE58),
        c + 10.59 * X - 5.39 * Y + 1.465 * Z,
        X * 1.52,
        Y * 1.56,
    )


def spool():
    a = Assembly("Mixtape spool")
    band(a, milk, np.array([0.0, 0.0, -0.17]), Z, 1.88, 0.277, 0.411, 24)
    band(a, casing, np.array([0.0, 0.0, -0.176]), Z, 1.982, 0.167, 0.137, 24)
    for i in range(6):
        b = rot_z(i * pi / 3.0)
        a.box(milk, b[0] * 1.236, (0.688, 0.411, 0.208), b)
        a.box(steel, b[0] * 1.818 + Z * 0.107, (0.17, 0.094, 0.084), b)
    a.box(redkey, np.array([0.0, 1.623, 0.148]), (0.736, 0.367, 0.087))
    return a


def hub():
    save(spool(), "moving", "tapehub")


def disc(a):
    # Iridescent undersides on the floor catch the light between spines.
    band(a, shimmer, np.zeros(3), Z, 7.32, 0.198, 6.42, 52)
    band(a, steel, np.array([0, 0, 0.207]), Z, 1.33, 0.038, 0.449, 24)
    colours = [turq, jet, moss, corn, candy, violet, rose, shimmer]
    for i in range(8):
        u = (i - 4.0) * 0.044
        for offset in [-1.48, 1.763]:
            a.revolve(
                colours[i],
                (0, 0, 0),
                [(0.212, 1.79), (0.212, 7.012)],
                Z,
                4,
                arc=(offset + u, offset + u + 0.044),
            )


def mixtape(a, w):
    s = REWIND
    b = w.frame(s)
    c = w.point(s)
    part(a, cassette, c, b)
    for sign in (-1, 1):
        for j in range(3):
            p = c + b[0] * sign * 11.153 + Y * (1.14 + j * 2.239)
            block(
                a,
                p,
                2.267,
                -np.arctan2(b[0, 2], b[0, 0]) + 0.082 * sin(3.14 * sign + j),
                1 + j + sign,
                ("XIM" if sign < 0 else "POT")[j],
            )
        # Foil-topped buttons tagged as the same tape surface as the track.
        dx = sign * 3.51
        q = w.point(s, dx)
        k = w.frame(s, dx)
        membrane(a, q, k, 5.56, 5.56 * 0.92, plastic, steel)
        for j in [-1, 1]:
            cut(
                a,
                paper,
                q + k[0] * j * 0.941 + Y * 0.039,
                [(-0.836, 0), (0.689, 0.947), (0.689, -0.947)],
                k[0],
                -k[2],
            )
    for i, (x, z) in enumerate(
        [(226.9, 57.4), (193.0, 84.0), (206.0, 77.0), (228.0, 72.0)]
    ):
        floor_pose(a, disc, x, z, rot_x(-pi * 0.5) @ rot_y(i * 0.719))
    # The empty Rocket Kids sleeve on the other side of the room has
    # gone missing from this little pile. The tape is still by the rocket.
    floor_pose(a, video, 214.21, -9.41, rot_x(-pi * 0.5) @ rot_y(-1.493), 1, False)
    for i in range(3):
        part(
            a,
            video,
            (230.211, 1.492 + i * 3.109, -7.76),
            rot_x(-pi * 0.5) @ rot_y(-0.158 * i - 0.124),
            3 + i,
        )
    from upholstery import place

    place(a, (248.922, 0.0, -3.27), 14.23, 10.147, 7.5, -0.043, 3, -0.033, 845)
