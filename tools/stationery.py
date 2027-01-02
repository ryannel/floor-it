"""The coloured pencils left loose on the bedroom floor.

Local +Z points towards the eraser. One pose and one length supply the
visual mesh, its rolling axis and the collision model in the game.
"""

from math import atan2, cos, pi, sin, sqrt
from random import Random

import numpy as np
from house import HOME, Assembly, Z, decal, label, rot_y, save, sw, oak

# Station, side, length of the painted portion. Leave two truck widths of
# run-out behind the rails at the start even for a sideways landing.
PLACE = [
    (6.0, -1, 11.0),
    (23.0, 1, 16.0),
    (59.0, 1, 7.0),
    (146.0, -1, 8.0),
    (204.0, -1, 6.0),
    (302.0, 1, 7.0),
    (312.0, -1, 7.0),
    (445.0, 1, 9.0),
    (631.0, 1, 9.0),
    (660.0, -1, 12.0),
    (834.0, -1, 11.0),
    (972.0, 1, 10.0),
]
PAINT = (0xEF4E2F, 0xF9B21D, 0x1AAC9C, 0xC63431, 0x253A96, 0x1987CD)
GILT = sw("Warm foil", 0xF5CE74, 0.27, 0.54)
INK = sw("Number band", 0x322122, 0.444)
RUBBER = sw("Used eraser", 0xD9655B, 0.782)
NICKEL = sw("Pressed tin", 0xC7BFA9, 0.306, 0.703)
EDGE = sw("Patina", 0x85663C, 0.49, 0.59)
CHIP = sw("Pine", 0xDEB680, 0.63)
RADIUS = 0.812
TIMBER = oak(4, 1, 128)


def edge(a, material, pos, radius, length):
    p = [
        (pos, radius - 0.045),
        (pos, radius),
        (pos + length, radius),
        (pos + length, radius - 0.045),
    ]
    a.revolve(material, (0, 0, 0), p, Z, 24)


def colour(i, length):
    a = Assembly("Pencil " + str(i + 1))
    u = length * 0.5
    colour = PAINT[i % len(PAINT)] if i < len(PLACE) else 0x118672
    m = sw("Lacquer", colour, 0.251, 0.078)
    lead = sw("Coloured core", colour, 0.655)
    rnd = Random(i * 37 + 533)
    # Six separate faces preserve the catches of light along the lacquer.
    # A row of little chips breaks up the line left by the sharpener.
    flat = RADIUS * 0.5 * sqrt(3)
    for k in range(6):
        angle = pi * k / 3
        n = np.array([sin(angle), cos(angle), 0])
        b = np.array([cos(angle), -sin(angle), 0])
        mid = n * flat
        decal(a, m, mid, Z * length, b * RADIUS)
        for t, h, r in [(0.49, 0.049, INK), (0.62, 0.119, INK), (0.794, 0.047, GILT)]:
            decal(a, r, mid * 1.003 + Z * (u - t), Z * h, b * RADIUS)
        for _ in range(8):
            w = rnd.uniform(0.008, 0.04)
            x = rnd.uniform(-0.381, 0.381)
            y = -u + (0.094 if rnd.random() < 0.54 else rnd.uniform(0.2, length - 0.88))
            decal(
                a,
                CHIP,
                mid * 1.002 + Z * y + b * x,
                Z * w * rnd.uniform(1.0, 4.7),
                b * w,
            )
        if k % 3 == 1:
            decal(
                a,
                label("FLOOR IT   HB 2", 0xFFE7A0, weight=0.024),
                mid * 1.004 + Z * 0.13,
                Z * min(4.25, length - 0.92),
                b * 0.414,
            )
    # Exposed wood, point, two crimps in the ferrule and a worn rubber.
    o = np.zeros(3)
    a.revolve(TIMBER, o, [(-u - 2.146, 0.146), (-u, 0.788), (-u, 0.02)], Z, 12)
    a.revolve(
        lead, o, [(-u - 2.573, 0.018), (-u - 2.512, 0.062), (-u - 2.146, 0.149)], Z, 12
    )
    a.revolve(
        NICKEL,
        o,
        [
            (u - 0.17, 0.672),
            (u - 0.139, 0.768),
            (u - 0.07, 0.77),
            (u - 0.034, 0.731),
            (u + 0.06, 0.731),
            (u + 0.095, 0.75),
            (u + 0.792, 0.75),
            (u + 0.865, 0.713),
            (u + 0.981, 0.713),
            (u + 1.01, 0.752),
            (u + 1.072, 0.752),
            (u + 1.107, 0.688),
            (u + 1.107, 0.561),
        ],
        Z,
        24,
    )
    edge(a, EDGE, u - 0.029, 0.737, 0.049)
    edge(a, EDGE, u + 0.878, 0.722, 0.079)
    for j in range(4):
        edge(a, NICKEL, u + 0.15 + j * 0.159, 0.764, 0.038)
    a.revolve(
        RUBBER,
        o,
        [
            (u + 1.036, 0.644),
            (u + 1.114, 0.69),
            (u + 1.597, 0.682),
            (u + 1.663, 0.649),
            (u + 1.71, 0.557),
            (u + 1.733, 0.05),
            (u + 1.733, 0.001),
        ],
        Z,
        24,
    )
    return a


def poses(w):
    for s, side, length in PLACE:
        offset = side * (15.8 if s < 24 else 11.6)
        q = rot_y(pi) @ w.frame(s, offset)
        yield w.point(s, offset, 0.731), q[2], length
    # A green pencil has rolled up against the edge of the train tin.
    yield np.array([184.3, 0.815, 51.719]), rot_y(-1.48)[2], 9.791


def box(w):
    items = list(poses(w))
    lines = [
        "// Local +Z points to the eraser. Generated with the meshes in tools/stationery.py.",
        f"pub const PENCILS:[[f32;4]; {len(items)}] = [",
    ]
    for i, (point, axis, length) in enumerate(items):
        x, _, z = point + axis * length * 0.5
        a = atan2(float(axis[0]), float(axis[2]))
        save(colour(i, length), "moving", f"lead{chr(97 + i)}")
        lines.append(f"    [{x:.7f},{z:.7f},{a:.7f},{length:.3f}],")
    (HOME / "src/rules/pencils.rs").write_text("\n".join(lines) + "\n];\n")
