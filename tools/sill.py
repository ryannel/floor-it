"""A few things that have permanent addresses in this room.

Give the radio its own stretch of shelf. The corner of the family portrait
lifts away from the backboard and the book at the end holds the others up.
"""

from functools import lru_cache

import numpy as np
from PIL import Image

from storybooks import book
from play import (
    HOME,
    X,
    Y,
    Z,
    Assembly,
    Finish,
    band,
    cream,
    cyl,
    decal,
    label,
    part,
    relief,
    rounded,
    rot_x,
    rot_y,
    rot_z,
    sw,
    tape,
    textile,
)
from sleepover import BRASS, CHALK, DARK, PINE, uv

DRAWINGS = HOME / "art/bedroom/fridge.png"
PALING = sw("Pale varnish", 0xD6A557, 0.435, 0.11)
PAGE = sw("Cut page", 0xE2C998, 0.877)
PAINTINGS = HOME / "art/bedroom/wetpaint.png"
FELT = sw("Felt on the back", 0x37291F, 0.935)
TOP = 17.45
CABINET = np.array([-41.74, 0.0, -123.41])
# The digital display is drawn on the glass in src/clockface.rs.
CLOCK = np.array([-48.79, TOP + 6.396 * 0.773, -117.92])
TURN = 0.178
SCALE = 0.773


@lru_cache(maxsize=2)
def wax(paint=False):
    # Keep the four rough drawings on one sheet. Only the raised strokes
    # and paper tooth should break the highlights, not the ink colour.
    source = PAINTINGS if paint else DRAWINGS
    with Image.open(source) as image:
        grey = np.mean(np.asarray(image.convert("RGB")), axis=2)
    tooth = grey - 0.25 * sum(
        np.roll(grey, k, axis) for k in (-1, 1) for axis in (0, 1)
    )
    return Finish(
        "School pictures",
        roughness=0.838,
        two_sided=True,
        diffuse=source.read_bytes(),
        normal=relief(tooth * 0.012, 0.47),
    )


def picture(a, at, n, size, angle=0.0, framed=False):
    # Bottom corners curl as they lose the fight with the masking tape.
    u, v = np.meshgrid(np.linspace(0.0, 1.0, 25), np.linspace(0.0, 1.0, 23))
    x = (u - 0.5) * size
    aspect = 4.0 / 3.0 if n >= 4 else 1.061
    y = (0.5 - v) * size * aspect
    side = -1.0 if n % 2 else 1.0
    z = (
        0.02
        + 0.003 * np.sin(9.0 * u + 7.0 * v)
        + 0.007 * np.cos(5.0 * v + 2.6 * u)
        + 0.096 * (0.5 + side * (u - 0.5)) ** 4 * v**4
        + 0.009 * np.sin(13.0 * u - 6.0 * v) * v * v
    )
    z *= size * (0.0732 if framed else 0.925)
    b = rot_z(angle)
    pts = np.stack([x, y, z], -1) @ b + at
    coords = (
        uv(n, u, v)
        if n < 4
        else np.stack((0.007 + 0.486 * u + 0.5 * (n - 4), 0.008 + 0.984 * v), -1)
    )
    a.grid(wax(n >= 4), pts, coords, flip=True)
    if not framed:
        for i, k in enumerate([-1.0, 1.0]):
            p = at + b[0] * (0.364 * size * k) + b[1] * ((aspect * 0.5 - 0.0115) * size)
            tab = rot_z(angle + 0.081 * k - 0.111 * (i == 0))
            # The tape peels down over both the wall and the page.
            steps = np.array([0.052, 0.039, 0.013, 0.008, -0.008, -0.019, -0.053])
            h = np.array([0.0015, 0.0015, 0.003, 0.018, 0.042, 0.044, 0.044])
            t = np.linspace(-0.101, 0.101, 9)
            tip = np.random.default_rng(16 * n + i).uniform(
                -0.003, 0.003, (len(steps), 9)
            )
            p = p + size * (
                tab[0] * t[None, :, None]
                + tab[1] * (steps[:, None] + tip)[..., None]
                + Z * h[:, None, None]
            )
            a.grid(tape, p, flip=True)


def walls(a):
    # The dresser stands against the north wall, beside the door. The toy
    # trunk and the ginger cat are on opposite sides of the room.
    part(a, picture, (197.25, 44.86, -149.464), np.eye(3), np.zeros(3), 1, 24.3, 0.092)
    part(a, picture, (168.65, 56.83, -149.464), np.eye(3), np.zeros(3), 3, 18.3, -0.086)
    part(
        a,
        picture,
        (262.45, 39.16, 19.74),
        rot_y(-np.pi * 0.5),
        np.zeros(3),
        2,
        22.64,
        0.077,
    )

    # The handprints are down by the cassette box. Closer to the desk
    # there's a torn paper study of the model on the fishing line.
    part(
        a,
        picture,
        (210.022, 38.314, 110.462),
        rot_y(np.pi),
        np.zeros(3),
        4,
        25.126,
        -0.094,
    )
    part(a, picture, (10.785, 52.351, -149.464), np.eye(3), np.zeros(3), 5, 16.857, 0.067)


def frame(a):
    # A print saved in an old varnished frame, propped on its card leg.
    rounded(a, DARK, (0.0, 0.0, -0.19), (9.46, 9.98, 0.379), 0.102)
    rounded(a, cream, (0.0, 0.0, 0.04), (8.73, 9.21, 0.13), 0.04)
    picture(a, np.array([0.0, 0.0, 0.111]), 0, 7.88, 0.013, True)
    for k in (-1, 1):
        for mat, dx, w, depth in [
            (PINE, 4.478, 0.623, 0.525),
            (PALING, 4.137, 0.135, 0.41),
        ]:
            rounded(a, mat, (k * dx, 0.0, 0.118), (w, 9.969, depth), 0.092)
            rounded(
                a, mat, (0.0, k * (dx + 0.211), 0.118), (dx * 2.0 - w, w, depth), 0.092
            )
    rounded(a, FELT, (0.0, -2.95, -1.47), (2.62, 3.98, 0.236), 0.1, rot_x(0.493))
    a.bar(BRASS, (-1.28, -1.2, -0.572), (1.28, -1.2, -0.572), 0.191, 9)


def spine(a, width, h, colour, title):
    fabric = textile("Book cloth", colour)
    thick = min(width * 0.2, 0.136)
    d = h * 0.732
    c = np.array([0.0, 0.5 * h, 0.0])
    # Rounded cloth spine, a hint of gilding and a stripe where a school
    # library sticker once was. The tops of the pages are set back.
    rounded(a, PAGE, c, (width - 2.0 * thick, h - 0.52, d - 0.25), 0.095)
    for sign in (-1, 1):
        rounded(a, fabric, c + sign * 0.5 * (width - thick) * X, (thick, h, d), 0.05)
    rounded(a, fabric, c + 0.5 * d * Z, (width, h, 0.426), 0.192)
    for fraction in [-0.443, -0.378, 0.386]:
        rounded(
            a,
            PALING,
            c + Z * (0.5 * d + 0.217) + Y * fraction * h,
            (0.711 * width, 0.096, 0.026),
            0.012,
        )
    decal(
        a,
        label(title, 0xF9D998, size=104),
        c + Z * (0.5 * d + 0.221),
        Y * h * 0.554,
        -X * width * 0.777,
    )


def reel(a, p, radius, turn=0.0):
    """Fourteen little colour slides on a stamped cardboard disc."""
    black = sw("Slide mount", 0x1C130E, 0.616)
    sky = (0x467A9D, 0xF99245, 0x3D8681, 0xE6522E)
    dusk = (0x272D3D, 0x852F28, 0x3C5734, 0x743C2D)
    size = radius / 3.253
    band(a, PAGE, p, Z, radius, 0.089, radius - 0.143, 56)
    band(a, CHALK, p + Z * 0.088, Z, radius - 0.018, 0.019, radius - 0.161, 56)
    for k in range(14):
        b = rot_z(np.pi * k / 7 + turn)
        # Their longer edge points across the viewing slots in the toy.
        centre = p + b[1] * 2.492 * size
        rounded(
            a, black, centre + Z * 0.108, (0.892 * size, 0.785 * size, 0.018), 0.008, b
        )
        c = centre + Z * 0.122
        rounded(
            a,
            sw("Sky in a slide", sky[k % 4], 0.268),
            c,
            (0.759 * size, 0.663 * size, 0.012),
            0.005,
            b,
        )
        base = c + Z * 0.011 - b[1] * 0.162 * size
        paper = sw("Foreground in a slide", dusk[k % 4])
        rounded(a, paper, base, (0.765 * size, 0.332 * size, 0.012), 0.005, b)
        a.ball(
            paper,
            base + (0.176 if k % 2 else -0.15) * size * b[0],
            (0.146 * size, 0.265 * size, 0.014),
            7,
            4,
        )
        cyl(a, black, p + Z * 0.111 + b[1] * 1.784 * size, 0.096 * size, 0.011, Z, 8)
    band(
        a,
        sw("Slide wheel stamp", 0xD24B25, 0.753),
        p + 0.11 * Z,
        Z,
        1.568 * size,
        0.008,
        0.064,
        32,
    )


def viewer(a):
    # The paper reel slips between two halves of the moulding. A worn
    # yellow lever advances it one picture with every clack.
    from shop import enamel

    shell = enamel("Saturday slides", 0xED4833, 0.013, 0.308, wear=0.372)
    seal = sw("Slide viewer rubber", 0x30292A, 0.716)
    glass = sw("Slide viewer lens", 0x2F5160, 0.106, 0.535)
    snap = enamel("Yellow thumb lever", 0xFFBB23, 0.054, 0.299, wear=0.58)
    for i, c in enumerate([-0.88, 0.792]):
        rounded(a, shell, (0.0, 2.073, c), (8.344, 4.146, 1.424), 0.524, q=4)
        for k in (-1, 1):
            rounded(a, shell, (3.234 * k, 2.067, c), (2.936, 3.719, 1.363), 0.551, q=4)
    rounded(a, seal, (0.0, 1.937, -0.018), (8.644, 3.658, 0.731), 0.311, q=4)
    reel(a, np.array([0.0, 3.575, -0.136]), 3.278, 0.124)
    for sign in (-1, 1):
        p = np.array([2.916 * sign, 2.151, 1.366])
        a.revolve(
            shell,
            p,
            [(0.0, 1.536), (0.179, 1.46), (0.659, 1.275), (0.953, 1.274)],
            Z,
            32,
        )
        band(a, seal, p + 0.778 * Z, Z, 1.341, 0.494, 0.34, 32)
        band(a, CHALK, p + Z * 1.123, Z, 1.372, 0.083, 0.061, 32)
        band(a, DARK, p + Z * 0.818, Z, 1.026, 0.359, 0.176, 32)
        a.ball(glass, p + Z * 0.976, (0.913, 0.913, 0.154), 28, 10)
        rounded(a, CHALK, (2.931 * sign, 2.158, -1.597), (1.603, 1.26, 0.092), 0.04)
    cyl(a, BRASS, (0.0, 2.245, 1.509), 0.623, 0.148, Z, 22)
    band(a, seal, (0.0, 2.245, 1.526), Z, 0.538, 0.526, 0.338, 22)
    cyl(a, shell, (0.0, 2.245, 2.052), 0.234, 0.069, Z, 17)
    for k in range(5):
        rounded(a, shell, (0.0, 0.511 + k * 0.147, 1.517), (1.799, 0.083, 0.094), 0.033)
    a.bar(snap, (4.051, 2.213, 0.0), (5.516, 4.075, 0.026), 0.216, 8)
    rounded(
        a, snap, (5.459, 4.042, 0.053), (1.174, 0.592, 1.038), 0.179, rot_z(-0.212), 3
    )


def shelf(a):
    # A solid quarter-round edge on a low pine picture-book shelf. Seat it
    # on four felt pads with a little strip of daylight between the feet.
    for sign in (-1, 1):
        for back in [-1, 1]:
            x = sign * 17.73
            z = back * 7.923
            cyl(a, FELT, (x, 0.124, z), 1.158, 0.248, Y, 18)
            rounded(a, DARK, (x, 1.08, z), (2.73, 1.744, 2.4), 0.287)
    rounded(a, DARK, (0.0, 9.26, -9.327), (37.983, 14.4, 0.569), 0.125, rep=0.044)
    rounded(a, PINE, (0.0, 2.394, 0.0), (39.16, 1.3, 19.326), 0.199, rep=0.035)
    for x in [-18.918, 0.25, 18.918]:
        rounded(a, PINE, (x, 9.179, 0.0), (1.203, 14.559, 19.264), 0.166, rep=0.047)
        for y in [3.847, 15.123]:
            cyl(a, BRASS, (x, y, 9.622), 0.193, 0.104, Z, 14)
            a.bar(
                FELT,
                (x - 0.113, y - 0.057, 9.676),
                (x + 0.113, y + 0.057, 9.676),
                0.019,
                5,
            )
    rounded(
        a, PINE, (0.0, TOP - 0.762, 0.0), (40.9, 1.524, 20.713), 0.34, q=3, rep=0.036
    )
    rounded(a, DARK, (0.0, TOP - 1.566, 0.0), (39.74, 0.312, 19.715), 0.116, rep=0.023)
    # A run of four slightly mismatched cloth-bound books.
    x = -18.246
    for i, (w, h, colour, title) in enumerate(
        [
            (2.37, 11.947, 0x216E7C, "MOON"),
            (1.846, 9.273, 0xEEAF2E, "WHEELS"),
            (3.53, 11.694, 0x97393C, "ANIMALS"),
            (1.78, 10.45, 0x9CC2B5, "CAMP"),
        ]
    ):
        x += 0.5 * w + 0.057
        part(
            a,
            spine,
            (x, 3.049, 4.42 + 0.4 * np.sin(i * 2.6)),
            np.eye(3),
            w,
            h,
            colour,
            title,
        )
        x += 0.5 * w
    angle = 0.351
    w = 2.131
    part(
        a,
        spine,
        (-3.526, 3.05 + 0.5 * w * np.sin(angle), 4.16),
        rot_z(angle),
        w,
        11.58,
        0x2F455F,
        "DINOS",
    )
    # A game put away crooked under the clock, with room above for a scrap of map.
    for j in [0, 1]:
        p = np.array([9.552 + 0.115 * j, 4.369 + 2.651 * j, 3.543 - 1.2 * j])
        b = rot_y(0.053 - 0.19 * j)
        book(a, p, (15.8, 2.64, 11.58), j + 3, 0.053 - 0.19 * j)
        for k in range(2):
            rounded(
                a,
                CHALK,
                p + b[2] * 5.674 + b[0] * (k - 0.5) * 11.76,
                (0.394, 1.9, 0.127),
                0.054,
                b,
            )
    # Let the viewer lean into the remaining width of the shelf, not
    # through the book jacket. Its feet sit on the upper cover.
    part(a, viewer, (8.26, 8.340, 5.612), rot_y(-0.147))
    part(
        a,
        lambda plate: reel(plate, np.zeros(3), 2.896, 0.33),
        (14.384, 8.343, 1.804),
        rot_x(-np.pi * 0.5),
    )
    # Tilt as a unit and plant the actual lowest vertex on the shelf.
    b = Assembly("Proudly displayed")
    frame(b)
    basis = rot_x(-0.142) @ rot_y(-0.283)
    low = min((data[0] @ basis)[:, 1].min() for _, data in b.batches())
    a.join(b, (12.21, TOP - low, 6.233), basis)


def nook(a, clock):
    part(a, shelf, CABINET, np.eye(3))
    part(a, clock, CLOCK, rot_y(TURN) * SCALE)
