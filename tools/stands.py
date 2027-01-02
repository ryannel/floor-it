"""Scissors, a shoebox lid and the classmates who can't make it to the race.

The paper spectators are all traced from one sheet and batched together.
A folded foot stands on its own or tucks into a box.
"""

from functools import lru_cache

import numpy as np
from PIL import Image

from play import (
    Finish,
    HOME,
    X,
    Y,
    Z,
    cream,
    kraft,
    part,
    rot_z,
    rot_y,
    rot_x,
    sw,
    unit,
    tape,
    rounded,
    decal,
    label,
)

PAPER = HOME / "art/bedroom/mycrowd.png"


@lru_cache(maxsize=1)
def tracings():
    # Keep the original crayon sheet in the GLB and cut the silhouette in
    # geometry. Each of the 16 folded cut-outs gets a small buff margin.
    with Image.open(PAPER) as reference:
        sheet = np.asarray(reference)[:, :, :3]
    height, width = sheet.shape[:2]
    faces = []
    # Each row of the original has different spacing. Leave room for
    # Grandma's hand and the corner of the little chequered flag.
    cuts = [
        (0, 315, 628, 921, width),
        (0, 318, 617, 910, width),
        (0, 324, 608, 917, width),
        (0, 298, 589, 885, width),
    ]
    for i in range(16):
        row, column = divmod(i, 4)
        l, r = cuts[row][column : column + 2]
        t, b = (0, 345, 644, 954, height)[row : row + 2]
        y, x = np.where(sheet[t:b, l:r].min(axis=2) < 144)
        center = np.array([(l + r) * 0.5, (t + b) * 0.5 + 7.0])
        xy = np.column_stack((x + l, y + t)) - center
        sectors = 28 + (i * 3) % 7
        angle = np.arctan2(-xy[:, 1], xy[:, 0]) * (sectors / np.pi / 2.0)
        reach = np.zeros(sectors)
        np.maximum.at(reach, np.rint(angle).astype(int) % sectors, np.hypot(*xy.T))
        reach = np.maximum.reduce([np.roll(reach, -1), reach, np.roll(reach, 1)])
        reach += np.random.default_rng(128 + i).uniform(8, 17, sectors)
        u = np.arange(sectors) * np.pi * 2.0 / sectors
        xy = np.column_stack((np.cos(u), -np.sin(u))) * reach[:, None]
        xy = np.clip(
            np.vstack(([0.0, 0.0], xy)) + center, [l + 1, t + 1], [r - 1, b - 1]
        )
        faces.append(
            ((xy - center) * [1.0 / 310.0, -1.0 / 310.0], xy / [width, height])
        )
    return faces


@lru_cache(maxsize=1)
def plain():
    return sw("Folding paper", 0xF5ECDD, 0.78)


def cutout(a, art, number, at, tilt, size):
    xy, uv = tracings()[number]
    p = at + (xy * size) @ tilt[:2]
    k = np.arange(len(p) - 1)
    tri = np.stack((np.zeros_like(k), k + 1, 1 + (k + 1) % len(k)), axis=1)
    n = np.tile(tilt[2], (len(p), 1))
    a.mesh(art, p, n, uv, tri)
    back = p - 0.058 * tilt[2]
    a.mesh(plain(), back, -n, uv, tri[:, ::-1])
    v = p[1:]
    normal = unit(np.cross(np.roll(v, -1, 0) - np.roll(v, 1, 0), tilt[2]))
    border = np.stack((v, back[1:]), axis=1)
    side = (2 * k[:, None, None] + np.array([[0, 1, 2], [1, 3, 2]])) % (len(k) * 2)
    a.mesh(
        plain(),
        border,
        np.repeat(normal, 2, axis=0),
        np.repeat(uv[1:], 2, axis=0),
        side,
    )


def puppets(a, art, lineup, seed, height=0.0):
    rng = np.random.default_rng(seed)
    for j, number in enumerate(lineup):
        b = rot_y(rng.uniform(-0.24, 0.23))
        pad = (
            (j - (len(lineup) - 1) * 0.5) * 4.51 * X
            + Y * height
            + Z * (0.784 if j % 2 else -0.624)
        )
        size = rng.uniform(4.427, 5.003)
        tilt = (
            rot_z(rng.uniform(-0.112, 0.112))
            @ rot_x(-0.014 + rng.uniform(-0.074, 0.12))
            @ b
        )
        foot = pad + Y * 0.074
        a.box(plain(), foot + 0.49 * b[2], (1.931, 0.091, 1.31), b)
        a.box(plain(), foot + Y * 0.598, (1.93, 1.23, 0.074), b)
        a.box(
            tape, foot + b[2] * 1.111 + Y * 0.047, (2.281, 0.061, 0.543), rot_y(0.1) @ b
        )
        base = pad + Y * (0.466 * size + (0.584 if j % 2 else 0.408)) + 0.142 * b[2]
        cutout(a, art, number, base, tilt, size)


def shoebox(a, art):
    # The lid is on backwards. Two bits of blue tape hold the split corner.
    stock = kraft()
    red = sw("Boot box", 0xAD3522, 0.839)
    rounded(a, stock, (0, 1.894, 0), (19.92, 3.789, 11.38), 0.107, rep=0.143)
    b = rot_y(0.049)
    rounded(a, red, (0, 3.57, 0), (20.36, 1.309, 11.789), 0.11, b)
    for sign in (-1, 1):
        a.box(cream, Y * 3.16 + b[2] * sign * 5.894, (20.197, 0.113, 0.036), b)
        a.box(
            tape,
            b[0] * 9.11 * sign + Y * 1.556 + Z * 5.713,
            (0.913, 2.833, 0.092),
            rot_z(0.141 * sign),
        )
    f = X * 4.961 + Y * 1.423 + Z * 5.711
    b = rot_z(0.017)
    a.box(cream, f, (6.2, 2.448, 0.064), b)
    marker = sw("Size sticker", 0x242440)
    decal(
        a,
        label("6", 0x242440, size=128),
        f - b[0] * 1.881 + Z * 0.04,
        b[0] * 1.443,
        b[1] * 1.738,
    )
    for k in range(25):
        if k % 4 == 1:
            continue
        a.box(
            marker,
            f + b[0] * (0.821 + (k - 12) * 0.147) + Z * 0.051,
            (0.04 + 0.02 * (k % 5), 1.121, 0.021),
            b,
        )
    puppets(a, art, [8, 14, 15, 0], 91, 4.216)
    # Floppy paper packing slip under the heel of the box.
    a.box(cream, (7.0, 0.033, 5.71), (5.82, 0.047, 6.127), rot_y(-0.392))


def crowd(a):
    art = Finish("Crayon supporters", roughness=0.878, diffuse=PAPER.read_bytes())
    # A child's size six trainers. Four supporters on the lid have the
    # best seats in the room. Keep their eyeline to the start clear.
    part(a, shoebox, (28.802, 0., -14.563), rot_y(-1.377), art)
    part(a, puppets, (-11.6, 0.0, 48.769), rot_y(0.87), art, [6, 10], 42)
    part(a, puppets, (-59.261, 0.0, -88.721), rot_y(0.88), art, [1, 5, 3], 26)
    part(a, puppets, (164.96, 7.182, 33.315), rot_y(-2.632), art, [4, 2], 17)
    part(a, puppets, (229.65, 0.0, 17.45), rot_y(-1.879), art, [11, 7, 9], 122)
    part(a, puppets, (83.14, 0.0, 65.98), rot_y(2.58), art, [12, 13], 568)
