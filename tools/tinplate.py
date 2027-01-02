"""An old wind-up railway. The lithographed tin it came in is still in use."""

from functools import lru_cache

import cv2
import numpy as np
from PIL import Image

from shop import (
    HOME,
    X,
    Y,
    Z,
    Finish,
    pi,
    relief,
    rounded,
    sw,
    enamel,
    part,
    rot_y,
    rot_z,
    line,
    cyl,
    band,
)
from atelier import stock
from beech import bare, block
from storybooks import book
from thrum_pipeline.asset.fabrication.bends import bent_section

blue = enamel("Railroad", 0x164477, 0.34, 0.337, 256, 0.44)
verm = enamel("Mail car", 0xB9311D, 0.23, 0.341, 256, 0.65)
cream = stock("Railway ivory", "shop", 3, 0.462, 0.132, colour=0xEED6A4, bump=0.086)
brass = stock("Latch plates", "shop", 3, 0.358, 0.792, colour=0xD6A75F, bump=0.084)
zinc = stock("Rolled tin", "shop", 3, 0.34, 0.803, colour=0xCAC4B2, bump=0.065)
warm = sw("Baked black", 0x2A2521, 0.431, 0.28)
ochre = sw("Engine yellow", 0xEEAE27, 0.347, 0.24)
green = sw("Mail hook", 0x1C6452, 0.466, 0.083)
width, depth, corner = 20.82, 12.41, 4.582


@lru_cache(None)
def litho(lid):
    with Image.open(HOME / "art/bedroom/express.png") as im:
        w, h = im.size
        split = int(h * 0.76)
        top, bottom = (7, split - 5) if lid else (split + 6, h - 6)
        pix = np.array(im.convert("RGB").crop((8, top, w - 8, bottom)), np.float32)
    value = pix.mean(2)
    burr = value - cv2.GaussianBlur(value, (0, 0), 2.28)
    scuff = np.clip(0.919 + 0.0067 * burr, 0.57, 1)
    mat = np.stack([np.ones_like(value), scuff, np.ones_like(value)], axis=-1) * 255
    return Finish(
        "Tin / " + ("The long way home" if lid else "Tea time"),
        diffuse=pix,
        roughness=0.413,
        metal=0.16,
        normal=relief(burr * 0.012, 0.218),
        orm=mat,
    )


def rim():
    t = np.linspace(0, pi / 2, 13)
    # Forty-eight straight panels around the corners, tangent to the spans.
    points = []
    outside = []
    for j, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        q = t + pi * 0.5 * j
        out = np.column_stack([np.cos(q), q * 0.0, np.sin(q)])
        mid = np.array([sx * (width - corner), 0, sz * (depth - corner)])
        points.append(mid + corner * out)
        outside.append(out)

    def close(lst):
        return np.concatenate([*lst, lst[0][:1]])

    return close(points), close(outside)


def pressing(a):
    p, n = rim()
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=-1))]

    def course(m, *profile):
        y, r = np.array(profile).T
        q = p[None] + n[None] * r[:, None, None] + y[:, None, None] * Y
        # A continuous lithograph on the body. Centre the register mark
        # behind the hinges. On the plain parts use a finer scale.
        if m is litho(False):
            uv = np.stack(
                np.meshgrid(0.251 - u * 4 / u[-1], 1 - (y - y.min()) / np.ptp(y)),
                axis=-1,
            )
        else:
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(profile, axis=0), axis=-1))]
            uv = np.stack(np.meshgrid(-u * 0.132, -d * 0.132), axis=-1)
        a.grid(m, q, uv, flip=True)

    def cap(m, y, r, bottom=False):
        border = p[:-1] + n[:-1] * r
        q = np.vstack((0.0 * X, border)) + Y * y
        j = np.arange(1, len(q))
        faces = np.column_stack((j * 0, np.roll(j, -1), j))
        uv = 0.5 + q[:, ::2] / (2 * np.array([width + r, depth + r]))
        a.mesh(
            m,
            q,
            np.tile(Y if not bottom else -Y, (len(q), 1)),
            uv,
            faces[:, ::-1] if bottom else faces,
        )

    cap(zinc, 0.018, -0.217, True)
    course(
        zinc,
        (0.018, -0.217),
        (0.039, -0.103),
        (0.096, -0.034),
        (0.188, 0.0),
        (0.274, -0.042),
        (0.322, -0.157),
    )
    course(blue, (0.322, -0.157), (0.75, -0.157))
    course(cream, (0.75, -0.157), (0.915, -0.157))
    course(litho(False), (0.915, -0.157), (5.347, -0.157))
    course(cream, (5.347, -0.157), (5.514, -0.157))
    course(blue, (5.514, -0.157), (5.759, -0.157))
    course(warm, (5.759, -0.157), (5.818, -0.157))
    course(
        zinc,
        (5.818, -0.157),
        (5.829, -0.037),
        (5.88, 0.059),
        (5.98, 0.084),
        (6.09, 0.052),
        (6.17, -0.027),
    )
    course(
        verm,
        (6.17, -0.027),
        (6.98, -0.027),
        (7.12, -0.082),
        (7.239, -0.215),
        (7.28, -0.427),
        (7.28, -0.726),
    )
    course(cream, (7.28, -0.726), (7.28, -0.879))
    course(blue, (7.28, -0.879), (7.28, -1.167), (7.21, -1.307), (7.17, -1.452))
    cap(litho(True), 7.17, -1.452)


def lock(a):
    # The clasp spans the rolled edge. Stamped studs hold it to the lid.
    rounded(a, brass, (0, 4.014, 0.06), (1.976, 2.1, 0.473), 0.161, q=3)
    rounded(a, zinc, (0, 6.558, 0.14), (1.949, 0.719, 0.383), 0.172, q=2)
    rounded(a, brass, (0, 5.627, 0.328), (1.162, 1.849, 0.24), 0.108, q=2)
    cyl(a, zinc, (0, 4.941, 0.37), 0.173, 2.215, X, 16)
    for dx in (-0.544, 0.544):
        cyl(a, brass, (dx, 3.456, 0.312), 0.157, 0.112, Z, 18)
        cyl(a, warm, (dx, 3.456, 0.374), 0.046, 0.026, Z, 9)
    rounded(a, brass, (0, 4.574, 0.53), (1.337, 1.81, 0.238), 0.107, q=2)
    rounded(a, zinc, (0, 3.679, 0.615), (1.2, 0.212, 0.31), 0.08, q=3)


def hardware(a):
    for sign in (-1, 1):
        # Split barrels at the hinge line on the opposite side.
        ctr = sign * Z * 6.66 - X * width
        for dy in (-0.66, 0.606):
            rounded(a, zinc, ctr + Y * (5.898 + dy), (0.32, 0.818, 3.712), 0.12)
        for j in range(5):
            cyl(
                a,
                zinc if j % 2 == 0 else brass,
                ctr - X * 0.232 + Y * 5.92 + Z * (j - 2) * 0.747,
                0.246,
                0.709,
                Z,
                16,
            )
        part(a, lock, (width, 0, sign * 6.37), rot_y(pi * 0.5))
        ctr = width * X + Z * sign * 3.939 + Y * 3.602
        rounded(a, zinc, ctr, (0.37, 2.26, 1.16), 0.154)
        for side in (-1, 1):
            cyl(a, brass, ctr + Y * side * 0.769 + X * 0.191, 0.184, 0.236, X, 16)
        cyl(a, zinc, ctr + X * 0.236, 0.386, 0.764, X, 16)
    # Bent wire bail that drops under its own weight. The box is closed.
    d = np.array(
        [
            [0.246, 3.6, -3.94],
            [0.745, 3.6, -3.94],
            [0.881, 3.38, -3.94],
            [1.052, 2.53, -3.94],
            [1.121, 2.31, -3.81],
            [1.18, 2.184, -3.593],
            [1.223, 2.135, -3.31],
        ]
    )
    path = np.vstack([d, d[::-1] * [1, 1, -1]]) + X * width
    pos, nor = bent_section(path, 0.133, 10)
    a.grid(zinc, pos, normal=nor)
    rounded(a, warm, (width + 1.224, 2.13, 0), (0.546, 0.764, 5.89), 0.25, q=4)
    for z in np.arange(-2.39, 2.4, 0.383):
        rounded(a, verm, (width + 1.214, 2.139, z), (0.586, 0.807, 0.145), 0.066)
    # The rolled bead picks up the sun as it rounds the corner.
    for sign in (-1, 1):
        for x in (-width + 5.0, width - 5.0):
            cyl(a, brass, (x, 6.621, sign * depth), 0.149, 0.197, Z, 12)


def buffer(a, p, side, b):
    # A railway terminus. The crossing is a real tunnel and the train
    # stops several car lengths inside, behind the sight line of the shed.
    n = b[0] * side
    q = p + n * 5.012
    rounded(a, blue, q + Y * 2.085, (0.561, 4.173, 4.232), 0.136, b)
    for i in range(7):
        a.box(green, q + n * 0.291 + Y * (0.37 + 0.526 * i), (0.061, 0.471, 3.98), b)
    rubber = sw("Padded / Buffer", 0x33262A, 0.716, 0.03)
    rounded(a, verm, q + Y * 0.941 - n * 0.472, (0.534, 1.51, 3.645), 0.137, b)
    rounded(a, cream, q + Y * 1.336 - n * 0.701, (0.093, 0.215, 3.37), 0.038, b)
    for k in (-1, 1):
        m = q + b[2] * (k * 0.763) + Y * 0.818
        cyl(a, brass, m - n * 0.799, 0.228, 0.416, n, 16)
        cyl(a, rubber, m - n * 1.031, 0.382, 0.398, n, 22)
        cyl(a, brass, m + n * 0.372, 0.19, 0.16, n, 12)
        # Tiny red reflectors and the tow ring on the outside.
        cyl(a, zinc, q + b[2] * k * 1.463 + n * 0.374 + Y * 2.939, 0.384, 0.176, n, 18)
        cyl(a, verm, q + b[2] * k * 1.463 + n * 0.462 + Y * 2.939, 0.291, 0.113, n, 18)
    for t in (1, -1):
        for dx in (-0.6, 0.6):
            # Two raised strips on the outer shutter, with a central brace.
            rounded(
                a,
                brass,
                q + Y * (2.1 + t * 1.301) + n * 0.379 + b[2] * dx * 1.451,
                (0.14, 0.097, 1.344),
                0.046,
                b,
            )


def engine_driver(a, bunny):
    # Little wooden passengers on pins, with a painted smile and stitched
    # cap. The opposite window comes into view on the return lap.
    m = stock(
        "Maple" if not bunny else "Bunny",
        "home",
        1,
        0.595,
        0.0,
        colour=0xAB622B if not bunny else 0xD5A986,
        bump=0.062,
    )
    fur = sw("Snout", 0xECC58A, 0.624)
    overalls = green if bunny else blue
    dots = sw("Pepper", 0x231813, 0.42, 0.092)
    a.ball(overalls, (0, -0.309, -0.052), (0.285, 0.327, 0.296), 19, 11)
    a.ball(m, (0, 0, 0), (0.349, 0.315, 0.291), 26, 14)
    for sign in (-1, 1):
        if bunny:
            ear = np.array([0.176 * sign, 0.278, -0.014])
            a.ball(m, ear, (0.099, 0.192, 0.088), 16, 10)
            a.ball(fur, ear + 0.031 * Z, (0.069, 0.177, 0.067), 12, 8)
        else:
            ear = np.array([0.288 * sign, 0.183, -0.057])
            a.ball(m, ear, (0.14, 0.138, 0.101), 16, 10)
            a.ball(fur, ear + 0.058 * Z, (0.085, 0.087, 0.054), 12, 8)
        eye = np.array([0.138 * sign, 0.029, 0.264])
        a.ball(dots, eye, (0.042, 0.057, 0.044), 15, 9)
        a.ball(
            cream, eye + Y * 0.022 - X * 0.008 + Z * 0.038, (0.011, 0.011, 0.009), 8, 5
        )
    a.ball(fur, (0, -0.084, 0.269), (0.155, 0.116, 0.064), 21, 13)
    a.ball(dots, (0, -0.046, 0.322), (0.064, 0.046, 0.026), 16, 9)
    # Stitch the smile into the broad part of the muzzle.
    for sign in (-1, 1):
        t = np.linspace(0, 1, 7)
        p = np.stack(
            [
                t * 0.076 * sign,
                -0.084 - 0.036 * np.sin(t * pi * 0.83),
                0.336 - 0.012 * t,
            ],
            -1,
        )
        line(a, dots, p, 0.0085, 5)
    if not bunny:
        # A little peaked cap. The stem of the bill tucks under a brass band.
        a.ball(overalls, (0, 0.264, 0.039), (0.325, 0.129, 0.277), 21, 11)
        cyl(a, blue, (0, 0.248, 0.041), 0.286, 0.073, Y, 26)
        a.ball(blue, (0, 0.224, 0.252), (0.282, 0.036, 0.172), 22, 8)
        cyl(a, ochre, (0, 0.277, 0.323), 0.039, 0.02, Z, 13)
        for k in range(5):
            phi = 0.42 * k - 0.84
            p = np.array(
                [
                    [0.236 * np.sin(phi), 0.275, 0.033 + 0.273 * np.cos(phi)],
                    [0.21 * np.sin(phi), 0.358, 0.028 + 0.167 * np.cos(phi)],
                    [0.0, 0.39, 0.031],
                ]
            )
            line(a, cream, p, 0.008, 5)
    a.ball(m, (0.168, -0.318, 0.383), (0.111, 0.103, 0.119), 14, 8)
    a.ball(overalls, (-0.295, -0.265, 0.21), (0.136, 0.138, 0.23), 16, 9)
    a.ball(m, (-0.314, -0.117, 0.391), (0.096, 0.128, 0.088), 17, 10)


def whistle(a):
    # In the illustration the bell hangs from a bent metal bracket.
    path = np.array(
        [
            [-0.165, 2.38, 0],
            [-0.165, 2.839, 0],
            [-0.153, 2.897, 0],
            [-0.083, 2.945, 0],
            [0.328, 2.945, 0],
            [0.386, 2.916, 0],
            [0.41, 2.841, 0],
            [0.41, 2.439, 0],
        ]
    )
    q, n = bent_section(path, 0.035, 9)
    a.grid(verm, q, normal=n)
    a.revolve(
        brass,
        (0.119, 2.473, 0.0),
        [
            (0.0, 0.152),
            (0.018, 0.182),
            (0.062, 0.179),
            (0.069, 0.137),
            (0.189, 0.104),
            (0.256, 0.096),
            (0.288, 0.054),
            (0.307, 0.045),
            (0.465, 0.047),
        ],
        Y,
        23,
    )
    a.ball(brass, (0.119, 2.471, 0.0), (0.071, 0.061, 0.071), 14, 8)
    for k in (-1, 1):
        part(
            a,
            engine_driver,
            (-1.32, 2.219, k * 0.469),
            rot_y(0.0 if k == 1 else pi),
            k < 0,
        )
        # Window sill under the resting paws.
        rounded(a, ochre, (-1.312, 1.819, 0.826 * k), (1.36, 0.083, 0.176), 0.039, q=2)
        rounded(a, ochre, (0.744, 1.318, 0.882 * k), (2.21, 0.096, 0.167), 0.042, q=2)
    a.revolve(
        ochre,
        (1.304, 2.303, 0),
        [(0.633, 0.379), (0.641, 0.394), (0.717, 0.405), (0.735, 0.37), (0.735, 0.213)],
        Y,
        25,
    )
    for i in range(-4, 5):
        a.box(verm, (2.267, 0.64, i * 0.177), (0.198, 0.667, 0.128), rot_z(0.236))
    rounded(a, verm, (2.332, 0.359, 0), (0.239, 0.124, 1.689), 0.056, q=3)
    # Openwork handrail below the front lamp.
    for k in (-1, 1):
        a.bar(brass, (1.82, 1.071, 0.704 * k), (2.282, 1.144, 0.704 * k), 0.039, 8)
    cyl(a, brass, (2.282, 1.144, 0), 0.043, 1.492, Z, 12)


def box(a):
    pressing(a)
    hardware(a)


def piece(a, length):
    # Sawn profiles. Two parallel grooves separated by the raised strip on
    # which the old peg couplers sit, tiny thumbprint dents at either end.
    y = 0.738
    rounded(a, bare(), (0, y * 0.5, 0), (length, y, 2.88), 0.104, q=3, rep=0.132)
    for sign in (-1, 1):
        p = Z * sign * 0.77
        rounded(a, warm, p + Y * 0.736, (length - 0.044, 0.046, 0.342), 0.017)
        rounded(a, zinc, p + Y * 0.78, (length - 0.021, 0.126, 0.097), 0.044)
        for t in (-1, 1):
            cyl(
                a,
                brass,
                p * 0.45 + X * (length * 0.5 - 0.631) * t + Y * 0.741,
                0.092,
                0.032,
                Y,
                11,
            )


def van(a, i):
    # Loose carriages wait in a siding off the far station. Release
    # the hook and swap the load just as on the wind-up train.
    for sign in (-1, 1):
        p = X * sign * 1.35 + Y * 0.573
        cyl(a, warm, p, 0.108, 1.79, Z, 14)
        for r in (-1, 1):
            o = p + Z * r * 0.77
            cyl(a, verm, o, 0.573, 0.32, Z, 22)
            band(a, ochre, o + r * Z * 0.151, Z * r, 0.473, 0.054, 0.096, 24)
            cyl(a, verm, o + Z * r * 0.199, 0.292, 0.071, Z, 14)
            cyl(a, zinc, o + Z * r * 0.232, 0.114, 0.091, Z, 13)
        p = X * sign * 2.114 + Y * 0.843
        cyl(a, warm, p, 0.121, 0.524, X, 16)
        cyl(a, zinc, p + 0.31 * sign * X, 0.227, 0.162, X, 18)
    rounded(a, bare(1), (0, 0.826, 0), (4.342, 0.441, 1.154), 0.105, q=2)
    rounded(a, green, (0, 1.153, 0), (4.463, 0.325, 1.961), 0.099, q=2)
    if i == 0:
        rounded(a, verm, (0, 1.948, 0), (3.951, 1.318, 1.796), 0.147)
        for sign in (-1, 1):
            for x in (-1.213, 0.0, 1.213):
                q = Z * sign * 0.891 + Y * 1.989 + x * X
                rounded(a, ochre, q, (0.938, 0.923, 0.121), 0.048)
                rounded(a, blue, q + sign * 0.063 * Z, (0.727, 0.691, 0.082), 0.038)
                rounded(a, cream, q + sign * 0.109 * Z, (0.072, 0.718, 0.049), 0.022)
        rounded(a, blue, (0, 2.661, 0), (4.233, 0.35, 1.994), 0.147, q=3)
    elif i == 1:
        for sign in (-1, 1):
            rounded(a, green, (0, 1.46, sign * 0.937), (4.462, 0.37, 0.09), 0.041)
        for n in range(3):
            block(a, (1.382 * (n - 1), 1.959, 0), 1.319, np.sin(n) * 0.142, n, "ABC"[n])
    else:
        for dy, dz in ((1.662, -0.426), (1.663, 0.426), (2.342, 0.012)):
            cyl(a, bare(), (0.135 * np.sin(dy + dz), dy, dz), 0.389, 4.198, X, 21)
            for x in (-1.031, 1.092):
                band(a, brass, (x, dy, dz), X, 0.407, 0.132, 0.047, 21)
        for t in (-1, 1):
            for z in (-0.914, 0.914):
                cyl(a, green, (t * 1.083, 1.971, z), 0.094, 1.426, Y, 11)


def siding(a):
    dx = 8.732
    for i in range(4):
        part(a, piece, (dx * (i - 1.5), 0, 0), np.eye(3), dx - 0.064)
    for i in range(3):
        part(a, van, (i * 5.152 - 7.9, 0.844, 0.0), np.eye(3), i)
    # A couple of track pieces waiting to be added to the layout.
    part(a, piece, (11.327, 0, -3.583), rot_y(-0.037), 10.052)
    part(a, piece, (11.314, 0.837, -3.546), rot_y(0.099), 9.851)


def railway(a):
    part(a, box, (180.672, 0.0, 36.443), rot_y(0.114))
    part(a, siding, (142.187, 0.0, 39.139), rot_y(0.068))
    # Under the station window a haphazard pile topped by the railway story.
    book(a, (101.325, 1.011, 38.276), (19.552, 2.026, 10.36), 4, -0.067)
    book(a, (102.663, 2.997, 38.688), (16.592, 1.948, 11.284), 8, 0.119)
