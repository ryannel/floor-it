"""Child's solar system, wind-up railway and wooden block town for Pillow Fort.
All props are in the same frame as the course bed and its support facets."""

from play import *
from paths import smooth

salt = sw("Moonlight", 0xB4FFDA, 0.59, 0.12, 0.96)
bluebell = sw("Indigo", 0x161B51, 0.72)
glow = sw("Luminous amber", 0xFFCA65, 0.44, 0.03, 1.0)
copper = sw("Clockwork brass", 0xE99D39, 0.33, 0.68)
rim = sw("Plated spokes", 0xC6CECA, 0.29, 0.71)
ink = sw("Polished wheel", 0x201C24, 0.59, 0.2)
candy = sw("Crossing red", 0xE43126, 0.34, 0.11, 0.08)
bottle = sw("Deep teal", 0x106361, 0.39, 0.2)
coral = sw("Starfruit", 0xF7713F, 0.6, 0.05, 0.19)
purple = sw("Space blue", 0x1E458E, 0.63, 0.1, 0.049)
jet = sw("Comet", 0x58CDFD, 0.41, 0.09, 0.421)
stars = sw("Starburst", 0xFDFABA, 0.46, 0.015, 1.0)
matte = sw("Night", 0x1A183B, 0.98)
twill = sw("String", 0xD6AC74, 0.8)


@memo(None)
def school(index):
    with Image.open(HOME / "art/bedroom/after-school.png") as im:
        q = im.width // 2
        x, y = index % 2 * q, index // 2 * q
        tex = np.array(
            im.convert("RGB")
            .crop((x + 4, y + 4, x + q - 4, y + q - 4))
            .resize((768, 768), Image.Resampling.LANCZOS)
        )
    grain = tex.mean(axis=-1).astype("float32")
    h = grain - cv2.GaussianBlur(grain, (0, 0), 2)
    k = [0.328, 0.261, 0.04, 0.019][index]
    return Finish(
        ["Space mural", "Stars underfoot", "Ticket office", "Town rug"][index],
        roughness=0.91,
        diffuse=tex,
        normal=relief(h / 28.0, 0.18 if index != 3 else 0.51),
        glow=(k, k, k),
        emission=tex if index < 2 else None,
    )


def orb(a, r, colour=0, ring=False):
    # A paper planet with a painted equator and wire hanger.
    m = [coral, jet, paintbox[3], chart, bluebell, purple][colour % 6]
    a.ball(m, (0.0, 0.0, 0.0), (r, r, r), 20, 12)
    for t, col in [(0.21, cream), (-0.67, bluebell)]:
        cyl(a, col, Y * (t * r), r * sqrt(1.0 - t * t) + 0.024, 0.128 * r, Y, 24)
    if ring:
        band(a, chart, -0.14 * Y, Y, 1.82 * r, 0.28, 0.46 * r, 40)
        band(a, foam, -0.1 * Y, Y, 2.1 * r, 0.2, 0.1 * r, 32)


def cutout(a, r, m):
    # Actual cut paper, sandwiched between two sides of one sheet.
    for j in range(5):
        d = j * tau / 5 + 0.146
        xy = lambda t, f: (r * f * sin(t), r * f * cos(t))
        polygon = [(0.0, 0.0), xy(d - 0.628, 0.448), xy(d, 1.0), xy(d + 0.628, 0.448)]
        cut(a, m, (0, 0, 0.042), polygon)
    # Back face for the return camera.
    for j in range(5):
        d = j * tau / 5 - 0.146
        cut(
            a,
            m,
            (0.0, 0.0, -0.044),
            [(0.0, 0.0), xy(d - 0.628, 0.448), xy(d, 1.0), xy(d + 0.628, 0.448)],
            -X,
            Y,
        )


def tube(a, w):
    # A recognisable pale cardboard roll, lined with starry fabric. The
    # camera sits inside the mouth at every playable cross-track offset.
    s0, s1 = MOON[0] + 22.0, MOON[1] - 22.0
    lane = 3.82

    def shape(s, r):
        b = w.frame(s, lane)
        t = np.linspace(-0.412, pi + 0.412, 29)
        return (
            w.point(s, lane, 1.927)
            + np.outer(np.cos(t) * r, b[0])
            + np.outer(np.sin(t) * r, Y)
        )

    def barrel(m, h, lo, hi, inside, repeat):
        ss = np.linspace(lo, hi, max(2, int(hi - lo) + 1))
        lines = np.array([shape(u, h) for u in ss])
        vv, uu = np.meshgrid(np.linspace(0, repeat, lines.shape[1]), (ss - lo) / 8.14)
        # longitudinal tangent points down -Z. Set grid winding explicitly.
        if not inside:
            lines = lines[:, ::-1]
            vv = vv[:, ::-1]
        a.grid(m, lines, np.stack([vv, uu], axis=-1))

    barrel(kraft(), 5.6, s0, s1, False, 4.4)
    barrel(school(1), 5.31, s0, s1, True, 2.14)
    for d in [s0, s1]:
        a.grid(kraft(0.12), np.stack([shape(d, 5.6), shape(d, 5.304)]), flip=d == s1)
        line(a, chart, shape(d, 5.56), 0.141, 8)
        line(a, jet, shape(d, 5.327), 0.089, 7)
        for t in range(4, 26, 3):
            a.ball(salt, shape(d, 5.305)[t], (0.138, 0.138, 0.138), 8, 4)
    for d in np.arange(s0 + 3.0, s1, 4.3):
        line(a, jet, shape(d, 5.29), 0.076, 6)
    for d in np.arange(s0 + 2.0, s1 + 2.0, 5.23):
        b = w.frame(d, lane)
        for j in range(2):
            chevron(
                a, jet, w.point(d - j * 0.988, lane, 0.047), -b[2] * 1.42, -b[0] * 2.25
            )
    for d in [s0 - 3.63, s1 + 1.12]:
        for dx in [-1, 1]:
            a.box(
                tape,
                w.point(d, lane + dx * 3.13, 0.061),
                (0.745, 0.046, 2.77),
                w.frame(d, lane),
            )


def loft_walk(a, w):
    # The other lane climbs the lid of a games box to a clear passing lane.
    ss = np.linspace(*MOON, 126)
    x = -3.86
    left = np.array([w.point(d, x - 3.74) for d in ss])
    right = np.array([w.point(d, x + 3.74) for d in ss])
    with lays(a, Coating.RULE):
        ribbon(a, school(1), ss, left, right, (7.48, 10.4))
    for j, edge in enumerate([left, right]):
        skirt = edge - np.maximum(edge[:, 1], 0.045)[:, None] * Y
        ribbon(a, purple, ss, edge, skirt, reverse=(j == 0))
        line(a, glow, edge + 0.041 * Y, 0.069, 5)
    for d in np.arange(MOON[0] + 5.0, MOON[1] - 3.0, 5.14):
        for lane in (-6.931, -0.679):
            t = w.frame(d, lane)
            a.box(stars, w.point(d, lane, 0.055), (0.16, 0.05, 1.67), t)
    for d in [MOON[0] + 2.7, MOON[1] - 2.7]:
        with lays(a, Coating.TAPE):
            a.box(tape, w.point(d, x, 0.052), (7.81, 0.033, 0.85), w.frame(d, x))


def diorama(a, w):
    with surface.roadway_parts(a):
        loft_walk(a, w)
    tube(a, w)
    # Blackout paper on three edges of the bed with a crayon launchpad.
    # +X along the old straight points toward the far end of this run.
    for j in range(4):
        x = 53.0 + j * 21.0
        a.box(bluebell, (x, 10.5, -39.9), (21.06, 21.0, 0.39))
        decal(
            a,
            school(0 if j % 2 == 0 else 1),
            np.array([x, 10.47, -39.671]),
            X * 20.78,
            Y * 20.78,
        )
    for i, z in enumerate([-28.0, -7.0]):
        a.box(bluebell, (45.0, 10.5, z), (0.39, 21.0, 21.05))
        decal(a, school(i), np.array([45.221, 10.47, z]), -Z * 20.81, Y * 20.81)
    for j in range(3):
        x = 82.0 + j * 18.0
        a.box(bluebell, (x, 10.5, -4.0), (18.06, 21.0, 0.37))
        decal(
            a,
            school(1 if j == 1 else 0),
            np.array([x, 10.47, -4.21]),
            -X * 17.82,
            Y * 17.82,
        )
    # The lid of a pencil box, armatures, hanging orrery and sticky stars.
    color = [chart, jet, purple, coral]
    for j, (s, x, h, r) in enumerate(
        [
            (283.0, 1.0, 14.0, 2.46),
            (292.0, 0.0, 9.2, 2.66),
            (307.0, 0.0, 11.18, 3.41),
            (315.0, 1.0, 14.1, 2.43),
            (324.0, -1.0, 9.69, 2.96),
            (338.0, -1.0, 14.1, 3.46),
            (352.0, -2.0, 12.43, 2.33),
            (374.0, 0.0, 14.6, 2.62),
        ]
    ):
        s += MOON[0] - 273.0
        p = w.path.at(s) + Y * h + np.array([0.0, 0.0, x])
        a.bar(twill, p, p + Y * (21.04 - h), 0.046, 6)
        part(
            a,
            orb,
            p,
            rot_z(0.389 * sin(j * 41.0 - 0.7)) @ rot_x(0.16),
            r,
            j,
            j in [1, 2, 6],
        )
    rng = Random(9678)
    for j in range(53):
        s = rng.uniform(MOON[0] + 12.0, MOON[0] + 103.0)
        base = w.path.at(s)
        offset = w.path.frame(s)[0] * rng.uniform(-13.0, 13.0)
        p = base + offset + Y * rng.uniform(13.13, 18.653)
        a.bar(twill, p, p + Y * (21.0 - p[1]), 0.033, 5)
        part(
            a,
            cutout,
            p,
            rot_z(rng.uniform(-0.42, 0.42)) @ w.frame(s),
            rng.uniform(0.52, 1.45),
            [salt, stars, jet][j % 3],
        )
    # The apex is the first moment when both entrances can be seen
    # together. A pencil gantry marks the actual split, above the lanes.
    d = MOON[0] - 0.27
    p = w.point(d, 0.0, 0.0)
    b = w.frame(d, 0.0)
    for sign in (-1, 1):
        col = paintbox[sign + 2]
        base = p + b[0] * 9.016 * sign
        a.bar(col, base, base + Y * 9.02, 0.377, 6)
        a.bar(cream, base + 8.81 * Y, base + 9.39 * Y, 0.404, 12)
        a.bar(coral, base + 9.39 * Y, base + 9.918 * Y, 0.379, 12)
    a.bar(timber, p - b[0] * 9.63 + Y * 8.81, p + b[0] * 9.63 + Y * 8.81, 0.238, 10)
    for lane, word, colour in [(-1, "MOON", 0xFFDE55), (1, "EXPRESS", 0x65E9FF)]:
        q = p + Y * 7.68 + b[0] * lane * 4.21
        rounded(a, cream, q, (7.98, 2.369, 0.41), 0.148, b, 1)
        rounded(a, bluebell, q + b[2] * 0.173, (7.76, 2.13, 0.21), 0.09, b, 1)
        decal(
            a, label(word, colour, glow=0.34), q + b[2] * 0.298, b[0] * 6.88, Y * 1.387
        )
        for t in range(3):
            s = w.frame(d - 7.0 + t * 2.0)
            q = w.point(d - 7.0 + t * 2.0, lane * 3.86, 0.084)
            if lane < 0:
                chevron(a, glow, q, -s[2] * 1.441, -s[0] * 2.47)
            else:
                chevron(a, jet, q, -s[2] * 1.441, -s[0] * 2.47)


def shed(a, p, side, track):
    # A two-bay ticket office and a genuine tunnel mouth. The moving
    # vehicles enter it fully before they can be culled at either end.
    b = track
    for z in (-2.32, 2.32):
        rounded(a, bottle, p + Y * 2.091 + b[2] * z, (10.6, 4.2, 1.14), 0.21, b, 1)
    rounded(a, bottle, p + Y * 4.29, (10.82, 1.0, 5.72), 0.16, b, 1)
    rounded(a, cream, p + Y * 4.82, (10.9, 0.26, 5.77), 0.08, b, 1)
    rounded(a, candy, p + Y * 5.17, (11.5, 0.51, 6.17), 0.18, b, 1)
    for dx in [-4.6, -2.31, 0.1, 2.34, 4.61]:
        a.box(timber, p + Y * 2.21 + b[0] * dx + b[2] * 2.96, (0.21, 4.13, 0.14), b)
    q = p + Y * 4.155 + b[2] * 6.25
    rounded(a, timber, q, (10.32, 8.35, 6.76), 0.22, b)
    decal(a, school(2), q + b[2] * 3.393, b[0] * 10.015, Y * 8.15)
    for dx in (-1, 1):
        a.box(
            candy,
            q + Y * 4.91 + b[0] * dx * 2.87,
            (6.12, 0.56, 7.36),
            rot_z(-0.27 * dx) @ b,
        )
    for j in [-1, 1]:
        a.box(cream, q + Y * 3.2 + b[0] * j * 4.9, (0.203, 1.64, 7.15), b)
    a.box(timber, q + Y * 2.36 + b[0] * 3.0, (0.84, 7.5, 1.14), b)


def station(a, w):
    p = w.point(RAIL)
    b = w.frame(RAIL)
    # Scope the grooves to the visible rail surface, including both ridges.
    for j, x in enumerate(np.linspace(-21.0, 21.0, 13)):
        with lays(a, Coating.RULE):
            a.box(timber, p + b[0] * x + Y * 0.018, (3.478, 0.136, 2.29), b, scale=3.0)
        for t in [-0.658, 0.658]:
            a.box(chesnut, p + b[0] * x + b[2] * t + Y * 0.086, (3.418, 0.016, 0.27), b)
            with lays(a, Coating.RULE):
                a.box(
                    rim, p + b[0] * x + b[2] * t + Y * 0.109, (3.444, 0.046, 0.102), b
                )
        cyl(a, chesnut, p + b[0] * (x + 1.732) + Y * 0.084, 0.166, 0.024, Y, 10)
    for side in (-1, 1):
        shed(a, p + b[0] * side * 18.76, side, b)
        post = p + b[0] * 9.97 * side + b[2] * 3.055
        # The same two mounting points are used by the alternating signal.
        cyl(a, cream, post + Y * 3.14, 0.246, 6.27, Y, 12)
        for n in range(5):
            cyl(a, candy, post + Y * (0.923 * n + 0.411), 0.261, 0.425, Y, 14)
        rounded(a, ink, post + Y * 4.378, (3.61, 1.528, 0.686), 0.33, b)
        for j in (-1, 1):
            q = post + b[0] * j * 0.851 + Y * 4.383 + b[2] * 0.361
            cyl(a, cream, q, 0.618, 0.181, b[2], 18)
            a.ball(candy, q + b[2] * 0.13, (0.492, 0.492, 0.185), 14, 8)
            a.box(ink, q + Y * 0.61 + b[2] * 0.092, (1.02, 0.205, 0.74), b)
            cross = rot_z(0.69 * j) @ b
            q = post + Y * 6.92 + b[2] * 0.36 * j
            rounded(a, cream, q, (4.98, 1.12, 0.469), 0.116, cross)
            for dx in [-1, 1]:
                a.box(
                    candy,
                    q + cross[0] * dx * 1.88 + b[2] * 0.248,
                    (0.947, 1.03, 0.099),
                    cross,
                )
    # Triangular, crayon-orange outlines leading onto the jump.
    for t in [RAIL - 36.0, RAIL - 29.0, RAIL - 22.0]:
        u = w.frame(t, -3.0)
        chevron(a, amber, w.point(t, -3.0, 0.082), -u[2] * 2.05, -u[0] * 3.92)
    for dx, word in [(-1, "JUMP"), (1, "CROSSING")]:
        d = RAIL - 20.0
        q = w.point(d, dx * 11.37, 3.54)
        u = rot_y(-dx * 0.49) @ w.frame(d)
        rounded(a, note, q, (6.92, 2.41, 0.462), 0.151, u)
        decal(a, label(word, 0x331523), q + u[2] * 0.275, u[0] * 5.96, Y * 1.43)
        rounded(a, timber, q - Y * 2.15, (1.1, 3.3, 0.73), 0.16, u)


def train():
    # +X is the nose. Two real bogies on timber track, off-centre axle
    # buttons make the rolling visible across both chase cameras.
    blue = enamel("Ocean enamel", 0x1571BF, 0.26, 0.33, 256, 0.84)
    red = enamel("Cherry", 0xDE3621, 0.18, 0.38)
    for engine in (True, False):
        a = Assembly("Choo choo" if engine else "Letter wagon")
        deck = 4.64 if engine else 4.32
        rounded(
            a,
            blue if engine else bottle,
            (0.0, 0.869, 0.0),
            (deck, 0.461, 1.742),
            0.095,
        )
        rounded(a, timber, (0.0, 0.606, 0.0), (deck * 0.843, 0.211, 1.19), 0.08, q=1)
        for t in [-1, 1]:
            cyl(a, ink, (t * deck * 0.5, 0.797, 0.0), 0.174, 0.63, X, 11)
            cyl(a, rim, (t * (deck * 0.5 + 0.13), 0.797, 0.0), 0.26, 0.209, X, 14)
        if engine:
            rounded(a, red, (-1.29, 1.658, 0.0), (1.69, 1.21, 1.64), 0.134)
            for j in [-1, 1]:
                rounded(
                    a,
                    red,
                    (-1.32 + 0.713 * j, 2.366, 0.0),
                    (0.297, 1.041, 1.61),
                    0.077,
                    q=1,
                )
                decal(
                    a,
                    label("1", 0xFFFFE8, 0x173A88, roundel=True),
                    np.array([-1.29, 1.649, 0.837 * j]),
                    X * 0.807 * j,
                    Y * 0.807,
                )
            rounded(a, chart, (-1.32, 2.93, 0.0), (2.23, 0.33, 2.149), 0.129)
            cyl(a, blue, (0.68, 1.738, 0.0), 0.697, 2.39, X, 20)
            for x in [-0.39, 0.57, 1.76]:
                cyl(a, chart, (x, 1.738, 0.0), 0.719, 0.11, X, 20)
            spoke(a, copper, np.array([1.888, 1.738, 0.0]), X, 0.684, 0.128)
            cyl(a, glow, (2.048, 1.76, 0.0), 0.368, 0.198, X, 16)
            a.revolve(
                red,
                (1.304, 2.303, 0.0),
                [
                    (0.0, 0.33),
                    (0.29, 0.26),
                    (0.618, 0.382),
                    (0.72, 0.39),
                    (0.72, 0.22),
                    (0.385, 0.22),
                ],
                Y,
                19,
            )
            cyl(a, ink, (1.304, 2.742, 0.0), 0.24, 0.08, Y, 14)
            a.ball(copper, (0.102, 2.446, 0.0), (0.31, 0.28, 0.31), 16, 8)
        else:
            for j in range(3):
                block(
                    a,
                    np.array([(j - 1) * 1.394, 1.755, 0.0]),
                    1.317,
                    0.06 * (j - 1),
                    [1, 2, 0][j],
                    "ABC"[j],
                )
            for side in [-1, 1]:
                a.box(cream, (0.0, 1.16, side * 0.901), (4.34, 0.184, 0.073))
        save(a, "moving", "puffer" if engine else "letters")
    a = Assembly("Red wheel")
    # Clockwise along +X, outward along local +Z.
    cyl(a, ink, (0.0, 0.0, 0.0), 0.572, 0.201, Z, 20)
    cyl(a, red, (0.0, 0.0, 0.112), 0.491, 0.111, Z, 20)
    band(a, chart, np.array([0.0, 0.0, 0.17]), Z, 0.392, 0.016, 0.053, 20)
    for j in range(4):
        a.box(red, (0.0, 0.0, 0.182), (0.818, 0.055, 0.049), rot_z(j * pi / 4))
    cyl(a, copper, (0.0, 0.0, 0.21), 0.181, 0.119, Z, 12)
    cyl(a, foam, (0.253, 0.16, 0.191), 0.077, 0.083, Z, 9)
    save(a, "moving", "railwheel")


def battlement(a, colour, n):
    # A pair of block turrets flanking the book jump. The flags are painted
    # tiles with dowels through the centre, chisel tips stamped in contrast.
    phi = 0.026 * n
    for j in range(3):
        part(
            a,
            block,
            np.array([0.0, j * 5.61 + 2.81, 0.0]),
            rot_y(phi * j),
            np.zeros(3),
            5.607,
            0.034 * sin(j + n),
            colour + j,
            "FUN"[j],
        )
    cyl(a, paintbox[colour], Y * 17.24, 3.36, 0.97, Y, 14)
    a.revolve(
        paintbox[(colour + 1) % 7],
        (0.0, 0.0, 0.0),
        [(17.68, 0.016), (17.68, 3.62), (23.37, 0.14), (23.48, 0.06)],
        Y,
        14,
    )
    a.bar(timber, Y * 22.08, Y * 26.42, 0.09, 7)
    a.ball(copper, Y * 26.48, (0.236, 0.236, 0.236), 9, 5)
    for face in [-1, 1]:
        cut(
            a,
            chart,
            Y * 25.774,
            [(0.0, 0.39), (3.68 * face, -0.66), (0.0, -1.6)],
            X * face,
            Y,
        )


def tree(a, n):
    cyl(a, timber, Y * 1.939, 0.439, 3.88, Y, 9)
    for j in range(2):
        s = 4.46 - j
        q = Y * (1.747 + j * 2.813)
        a.revolve(
            paintbox[3 if j == 0 else 7],
            q,
            [(0.0, 0.016), (0.0, s * 0.54), (s, 0.053)],
            Y,
            10,
        )


def house(a, n):
    body = paintbox[[0, 2, 6, 3, 7][n % 5]]
    roof = paintbox[[2, 1, 1, 1, 0][n % 5]]
    h = 4.2 + n % 3
    rounded(a, body, Y * h * 0.5, (5.32, h, 4.817), 0.174, q=1)
    for sign in (-1, 1):
        a.box(
            roof,
            np.array([sign * 1.521, h + 0.717, 0.0]),
            (3.567, 0.66, 5.336),
            rot_z(-0.462 * sign),
        )
        cut(
            a,
            timber,
            np.array([0.0, h, 2.4 * sign]),
            [(-2.51, -0.08), (2.51, -0.08), (0.0, 1.4)],
            X * sign,
            Y,
        )
        p = np.array([1.028 * sign, 2.47, 2.431 * sign])
        a.box(ink, p, (1.22, 1.39, 0.09))
        a.box(foam, p, (0.111, 1.447, 0.146))
        a.box(foam, p, (1.312, 0.113, 0.146))
        a.box(cream, (-1.073 * sign, 1.381, 2.43 * sign), (1.4, 2.818, 0.178))
        p = np.array([2.693 * sign, 2.73, 0.0])
        a.box(ink, p, (0.109, 1.628, 2.6))
        a.box(cream, p, (0.144, 1.629, 0.13))
        a.box(cream, p, (0.146, 0.146, 2.69))
    a.box(candy, (1.62, h + 0.69, 0.617), (0.761, 3.14, 0.86))


def town(a, w):
    # A strip of woven loop-pile printed with the classic road map.
    ss = np.linspace(*TOWN, 175)
    height = 0.076 * belt(ss, *TOWN, 2.0)
    lane = np.linspace(-9.24, 9.24, 5)
    pos = np.array([[w.point(s, x, y) for x in lane] for s, y in zip(ss, height)])
    vv, uu = np.meshgrid((lane + 9.24) / 18.48, (ss - ss[0]) / 23.69)
    with lays(a, Coating.CLOTH):
        a.grid(school(3), pos, np.stack([vv, uu], axis=-1))
    for j in [0, -1]:
        line(a, bottle, pos[:, j], 0.114, 5)
        for t in range(4, 170, 3):
            a.bar(foam, pos[t, j] + 0.097 * Y, pos[t + 1, j] + 0.097 * Y, 0.041, 5)
    for j in [0, -1]:
        for dx in np.arange(-8.86, 8.85, 0.221):
            p = w.point(ss[j], dx, 0.075)
            a.bar(
                cream,
                p,
                p
                + w.frame(ss[j])[2]
                * (0.45 + 0.118 * sin(13.0 * dx))
                * (1.0 if j == 0 else -1.0),
                0.067,
                5,
            )
    for sign in [-1, 1]:
        part(
            a,
            battlement,
            w.point(TOWN[0] + 28.0, 13.41 * sign),
            w.frame(TOWN[0] + 28.0, 13.41 * sign),
            1 if sign < 0 else 0,
            sign,
        )
    part(
        a,
        flagline,
        w.point(TOWN[0] + 28.0),
        w.frame(TOWN[0] + 28.0),
        26.97,
        0.0,
        20.72,
        3.8,
        11,
        7,
    )
    for counter, (d, x) in enumerate(
        [
            (507.0, -14.0),
            (521.0, -12.47),
            (551.0, -12.8),
            (562.0, -12.96),
            (569.0, -12.4),
            (559.0, 13.17),
            (548.0, 12.26),
            (571.0, 12.21),
        ]
    ):
        d += TOWN[0] - 505.0
        p = w.point(d, x)
        part(a, house, p, rot_y(-0.797 * np.sign(x)) @ w.frame(d, x), counter)
    for counter, (d, x) in enumerate(
        [
            (515.0, -11.0),
            (541.0, -11.02),
            (541.0, 11.14),
            (555.7, -10.51),
            (553.37, 11.42),
            (574.0, -10.43),
            (566.0, 10.79),
        ]
    ):
        d += TOWN[0] - 505.0
        part(a, tree, w.point(d, x), w.frame(d, x), counter)


def bake_scene(a, w):
    from saturday import alarm, arcade, mixtape, hub

    hub()
    layers = []
    for name, title, fn in [
        ("moon", "Shoebox spaceport", diorama),
        ("alarm", "Snooze", alarm),
        ("arcade", "Player two", arcade),
        ("mixtape", "Side B", mixtape),
        ("station", "Wind it up", station),
        ("town", "Block town", town),
    ]:
        layer = Course(title, layers=True)
        fn(layer, w)
        save(layer, "places", name)
        layers.append(layer)
    a.bake("bedroom", *layers)
    train()
