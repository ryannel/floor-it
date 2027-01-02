"""What a child would reach for first on a Saturday morning."""

from functools import lru_cache

import numpy as np
from atelier import box_paper, indigo
from beech import bare
from shop import X, Y, Z, cyl, enamel, rot_y, rot_x, sw, rounded, part
from storybooks import book
from upholstery import squab


@lru_cache(None)
def key(i):
    return enamel(
        "Music box " + str(i),
        (
            0xC03221,
            0xF76022,
            0xE69912,
            0xD5B927,
            0x4E9839,
            0x107868,
            0x257DAC,
            0x243F86,
            0x5D3673,
        )[i],
        0.256,
        0.246,
        144,
        0.682,
    )


def xylophone(a):
    # The rail narrows as the notes rise. Each key sits on two tiny felt
    # discs held loosely in place by the head of the nail.
    felt = sw("Felt hammer", 0x33262A, 0.811)
    gold = sw("Brass tacks", 0xD9AA52, 0.319, 0.684)
    for s in (-1, 1):
        p = Z * s * 2.311
        b = rot_y(0.063 * s)
        rounded(a, bare(), p + Y * 0.693, (28.796, 1.392, 1.116), 0.311, b, 4, 0.13)
        rounded(a, bare(1), p + Y * 1.272, (28.522, 0.244, 1.164), 0.092, b, 3, 0.087)
        rounded(
            a,
            bare(),
            X * s * 13.913 + Y * 0.677,
            (0.923, 1.36, 4.838 - s * 1.84),
            0.178,
            q=3,
            rep=0.135,
        )
    for i, x in enumerate(np.linspace(-12.293, 12.293, 9)):
        m = key(i)
        for side in (-1, 1):
            p = X * x + side * Z * (2.311 - 0.063 * x)
            cyl(a, felt, p + Y * 1.476, 0.399, 0.169, Y, 16)
            cyl(a, gold, p + Y * 1.875, 0.121, 0.976, Y, 17)
            cyl(a, felt, p + Y * 2.021, 0.32, 0.117, Y, 16)
            a.ball(gold, p + 2.123 * Y, (0.246, 0.129, 0.246), 16, 8)
        width = 8.342 - x * 0.259
        rounded(a, m, (x, 1.763, 0.0), (2.766, 0.427, width), 0.185, q=4)
    for i, (x, z, yaw) in enumerate(((0.86, -1.47, 0.115), (-2.51, 0.71, -0.098))):
        b = rot_y(yaw)
        c = X * x + Z * z
        side = 1 - i * 2
        head = c + side * b[0] * 9.72 + Y * 3.108
        end = c - side * b[0] * 9.81 + Y * 2.294
        a.bar(bare(1), head, end, 0.238, 20)
        a.ball(key(1 if i else 0), head, (1.084, 1.084, 1.084), 24, 13)
        a.ball(bare(1), end, (0.248, 0.248, 0.248), 16, 8)
        a.bar(gold, end + (head - end) * 0.057, end + (head - end) * 0.076, 0.267, 16)


def window(a):
    # Propped on the reading cushion, cover up and facing the family in
    # the cut-outs. The little plane on the jacket hangs above this bend.
    p = np.array([-2.352, 6.081, 1.94])
    b = rot_x(0.223) @ rot_y(-1.169)
    extent = (12.818, 1.876, 16.144)
    squab(a, 15.892, 12.689, 7.386, 2, 0.017, 9, (p, b, extent))
    part(a, book, p, b, np.zeros(3), extent, 0)
    # A corner of the bookmark has come out between the pages.
    rounded(
        a, indigo, p + 8.229 * b[2] + 3.147 * b[0], (1.256, 0.092, 2.966), 0.037, b, q=2
    )


def flap(a, start, end, height):
    q = np.array(end) - np.array(start)
    d = np.linalg.norm(q)
    axis = q / d
    b = np.stack([axis, Y, np.cross(axis, Y)])
    p = np.array(start) + 0.5 * q + Y * 0.5 * height
    rounded(a, box_paper, p, (d, height, 0.406), 0.123, b, 3, 0.117)
    for sign in (-1.0, 1.0):
        x = p + b[0] * sign * (0.5 * d - 0.242)
        rounded(
            a,
            indigo,
            x + Y * height * 0.199,
            (0.476, height * 0.52, 0.451),
            0.09,
            b,
            3,
            0.106,
        )


def nook(a):
    part(a, window, (-15.829, 0.0, -72.137), rot_y(0.315) * 1.046)
    book(a, (5.26, 1.254, -60.26), (11.012, 2.511, 10.691), 2, 0.053)
    part(a, xylophone, (24.876, 0.0, -53.05), rot_y(-0.351) * 0.953)
    # These are folded returns of the space diorama. Both have backing
    # tape just where it meets a foot of the bed.
    flap(a, (45.005, 0.0, -39.92), (42.254, 0.0, -47.015), 14.753)
    flap(a, (45.04, 0.0, 3.167), (43.051, 0.0, 4.51), 12.138)
