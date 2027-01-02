"""An arch made from two pencils planted in putty and letters cut from card."""

import numpy as np
from beech import block
from play import (
    Assembly,
    X,
    Y,
    Z,
    kraft,
    part,
    pencil,
    rounded,
    save,
    sw,
    decal,
    label,
    line,
    pen,
    foam,
    cream,
    rot_z,
    chesnut,
    pale_blue,
    glue,
    note,
)


def blocks():
    # Keep one origin at the centre of each block for tumbling.
    for i, letter in enumerate("niw"):
        a = Assembly("Alphabet " + letter.upper())
        block(a, np.zeros(3), 3.0, 0.0, [0, 3, 5][i], letter.upper())
        save(a, "moving", "cube" + letter)


def gate(a):
    # The pencil ferrules sink into little balls of modelling clay.
    radius, span = 0.531, 14.66
    for side in (-1, 1):
        turn = rot_z(-0.027 * side)
        at = np.array([side * span, 14.25, 0.0])
        part(
            a,
            pencil,
            at,
            np.stack([X, Z, -Y]) @ turn,
            radius,
            13.16,
            0 if side < 0 else 2,
        )
        c = at - turn[1] * 13.91
        clay = sw("Finger rolled putty", 0x417EB3, 0.842)
        for j in range(4):
            q = c + X * ((j - 1.5) * 0.53) + Z * (0.193 * (1 - 2 * (j % 2)))
            rounded(a, clay, q, (1.32, 0.948, 1.84), 0.446, q=3)
        for high in (8.18, 11.0, 14.07):
            for i in range(-1, 2):
                k = at + turn[1] * (high - 14.25 + 0.127 * i)
                points = [
                    k + turn[0] * np.cos(u) * 0.56 + Z * np.sin(u) * 0.56
                    for u in np.linspace(0.0, 2.0 * np.pi, 16)
                ]
                line(a, chesnut if i < 0 else glue, points, 0.082, 6)
    from pennants import hang

    hang(a, Y * 14.14 - X * span, Y * 14.14 + X * span, 17, 0.82, 1.91, 7)
    a.box(kraft(), (0.0, 9.507, 0.0), (28.774, 3.057, 0.158))
    a.box(kraft(1), (0.0, 7.966, 0.0), (28.774, 0.097, 0.17))
    # A paper fringe down the sides, big hand-cut checks around the name.
    for side in (-1, 1):
        for j in range(5):
            for i in range(3):
                xy = np.array(
                    [side * (9.534 + j * 0.964), 9.506 + (i - 1) * 0.968, 0.0]
                )
                a.box(cream if (j + i) % 2 else pen, xy, (0.967, 0.974, 0.216))
        for t in (8.19, 10.74):
            a.box(
                pale_blue,
                (13.86 * side, t, 0.0),
                (1.37, 0.463, 0.258),
                rot_z(0.13 * side),
            )
    ink = [0x102F4A, 0xC74329, 0x11666D]
    sheets = [foam, note, foam, cream]
    for face in (-1.0, 1.0):
        for j, ch in enumerate("FLOOR IT!"):
            if ch == " ":
                continue
            x = [-7.63, -5.69, -3.48, -1.32, 0.86, 2.85, 4.12, 5.85, 7.52][j]
            angle = [0.07, -0.05, 0.12, -0.02, 0.10, 0.0, -0.09, 0.06, -0.17][j] * face
            b = rot_z(angle)
            w = [1.777, 1.746, 2.035, 2.0, 2.0, 2.0, 1.02, 1.88, 1.08][j]
            c = X * x * face + Y * (9.5 + 0.052 * ((j * 31) % 3 - 1)) + Z * face * 0.119
            a.box(sheets[j % 4], c, (w, 2.34, 0.079), b)
            decal(
                a,
                label(ch, ink[j % 3], weight=0.046, size=192),
                c + Z * face * 0.049,
                b[0] * w * 0.942 * face,
                b[1] * 2.179,
            )
