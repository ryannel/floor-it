"""Old wood type. Coordinates measure the tools on a ten-unit letterpress em."""

from functools import lru_cache

import cv2
import numpy as np


@lru_cache(None)
def alphabet(glyph, size=384):
    """Signed distance to a rounded slab letter, in widths of the stock."""
    stroke = np.zeros((size, size), np.uint8)

    def cut(*points, w=1.86):
        # Butt ends for wood type. Stepped dots leave the outside of curves
        # plump and keep the counters open even on the smallest blocks.
        pts = (np.array(points, float) - 5) * size * 0.048 + size * 0.5
        width = size * 0.024 * w
        for p, q in zip(pts, pts[1:]):
            d = q - p
            v = width * np.array([-d[1], d[0]]) / np.linalg.norm(d)
            cv2.fillConvexPoly(
                stroke, np.round([p - v, p + v, q + v, q - v]).astype(np.int32), 1
            )
        for p in pts[1:-1]:
            cv2.circle(stroke, np.round(p).astype(int), round(width), 1, -1)

    def arc(x, y, a, b, start=0, end=360, w=1.86):
        t = np.deg2rad(np.linspace(start, end, round((end - start) / 6) + 1))
        cut(*np.column_stack((x + a * np.cos(t), y + b * np.sin(t))), w=w)

    def slab(x, y, span=1.9):
        cut((x - span, y), (x + span, y), w=1.08)

    def pillar(x=1.85):
        cut((x, 0), (x, 10))
        for y in (0, 10):
            slab(x + 0.15, y, 2.0)

    if glyph == "A":
        cut((1, 10), (4.5, 0), (5.5, 0), (9, 10), w=1.75)
        slab(5, 6.53, 2.38)
        slab(1, 10)
        slab(9, 10)
    elif glyph == "D":
        pillar()
        cut((2, 0.35), (4.5, 0.35), w=1.69)
        cut((2, 9.65), (4.5, 9.65), w=1.69)
        arc(4.41, 5, 4.38, 4.65, -90, 90)
    elif glyph in "BPR":
        pillar()
        cut((2, 0.40), (5.25, 0.40))
        cut((2, 4.90), (5.25, 4.90))
        arc(5.15, 2.65, 3.2, 2.25, -90, 90, w=1.74)
        if glyph == "B":
            cut((2, 9.60), (5.5, 9.60))
            arc(5.1, 7.23, 3.52, 2.35, -90, 90, w=1.74)
        if glyph == "R":
            cut((5.05, 4.9), (8.56, 10.12), w=1.88)
            slab(8.46, 10, 1.58)
    elif glyph in "CGO":
        arc(5, 5, 4.05, 4.7, *((0, 360) if glyph == "O" else (28, 315)))
        if glyph != "O":
            cut((8.09, -0.36), (8.09, 3.11), w=1.28)
        if glyph == "G":
            cut((8.30, 5.25), (8.30, 9.74))
            cut((5.24, 5.2), (9.8, 5.2), w=1.3)
    elif glyph in "EFL":
        pillar()
        if glyph != "F":
            cut((2, 9.795), (9.34, 9.795), w=1.53)
            cut((8.7, 7.17), (8.7, 10), w=1.39)
        if glyph != "L":
            cut((2, 0.205), (9.34, 0.205), w=1.53)
            cut((8.7, 0), (8.7, 2.83), w=1.39)
            cut((2, 4.99), (6.92, 4.99), w=1.48)
            cut((6.45, 3.28), (6.45, 6.61), w=1.09)
    elif glyph == "I":
        pillar(5)
        for y in (0, 10):
            slab(5, y, 3.42)
    elif glyph == "T":
        slab(5, 10, 2.45)
        cut((5, 0), (5, 10), w=2.04)
        cut((0.12, 0.20), (9.88, 0.20), w=1.56)
        for x in (0.84, 9.16):
            cut((x, 0.2), (x, 3.11), w=1.44)
    elif glyph == "N":
        cut(
            (1.37, 10),
            (1.37, 0.1),
            (2.17, 0.1),
            (8.02, 9.92),
            (8.59, 9.92),
            (8.59, 0.1),
            w=1.53,
        )
        for x, y in ((1.38, 0), (1.38, 10), (8.59, 0)):
            slab(x, y)
    elif glyph == "U":
        for x in (1.29, 8.71):
            cut((x, 0), (x, 6.33))
            slab(x, 0)
        arc(5, 6.30, 3.71, 3.46, 0, 180)
    elif glyph in "VW":
        if glyph == "W":
            cut(
                (-1, 0),
                (1.63, 9.93),
                (2.1, 9.93),
                (5, 1.46),
                (7.87, 9.93),
                (8.4, 9.93),
                (11, 0),
                w=1.65,
            )
            slab(-1, 0, 1.68)
            slab(11, 0, 1.68)
        else:
            cut((1, 0), (4.75, 9.96), (5.25, 9.96), (9, 0))
            slab(1, 0)
            slab(9, 0)
    elif glyph == "X":
        cut((1, 0), (9, 10))
        cut((9, 0), (1, 10))
        for x in (1, 9):
            for y in (0, 10):
                slab(x, y, 1.72)
    elif glyph == "M":
        cut(
            (0.3, 10),
            (0.3, 0),
            (1.2, 0),
            (5, 7.53),
            (8.8, 0),
            (9.7, 0),
            (9.7, 10),
            w=1.61,
        )
        for x in (0.3, 9.7):
            slab(x, 10, 1.71)
            slab(x, 0, 1.49)
    elif glyph == "H":
        pillar(1.37)
        pillar(8.63)
        cut((1.37, 5), (8.63, 5), w=1.71)
    elif glyph == "Y":
        for x in (0.57, 9.43):
            slab(x, 0, 1.91)
            cut((x, 0), (5, 5.64))
        cut((5, 5.32), (5, 10))
        slab(5, 10, 2.4)
    elif glyph == "K":
        pillar()
        cut((8.49, 0), (1.36, 6.51))
        cut((4.36, 3.8), (8.78, 10))
        slab(8.19, 0)
        slab(8.78, 10)
    elif glyph == "J":
        slab(7.71, 0, 2.52)
        cut((7.71, 0), (7.71, 6.91))
        arc(4.41, 6.9, 3.29, 2.76, 0, 187)
    elif glyph == "Q":
        arc(5, 4.84, 4.05, 4.48)
        cut((5.06, 5.46), (9.34, 11.06), w=1.48)
    elif glyph == "Z":
        cut(
            (1.3, 2.96),
            (1.3, 0.27),
            (8.72, 0.27),
            (1.38, 9.81),
            (8.77, 9.81),
            (8.77, 7.08),
            w=1.63,
        )
    elif glyph == "S":
        arc(5, 2.7, 3.52, 2.37, 86, 348)
        arc(5, 7.35, 3.58, 2.35, -94, 169)
        cut((8.35, -0.19), (8.35, 2.93), w=1.27)
        cut((1.57, 7.2), (1.57, 10.31), w=1.27)
    elif glyph == "!":
        cut((5, -0.35), (5, 2.27), (5, 6.41), w=2.34)
        arc(5, 9.31, 0.51, 0.51)
    elif glyph == "1":
        cut((1.91, 2.38), (5.15, 0.06), (5.39, 0.06), (5.39, 10), w=1.96)
        slab(5.39, 9.78, 3.54)
    elif glyph == "2":
        arc(4.96, 2.71, 3.43, 2.53, 185, 396, w=1.89)
        cut(
            (7.94, 3.96), (6.98, 5.19), (1.51, 9.79), (8.64, 9.79), (8.64, 7.24), w=1.85
        )
        cut((1.66, 3.43), (1.66, 1.77), w=1.66)
    elif glyph == "3":
        arc(4.88, 2.63, 3.33, 2.51, -166, 90, w=1.94)
        arc(4.94, 7.47, 3.61, 2.46, -90, 163, w=1.94)
        cut((3.45, 5.04), (5.28, 5.04), w=1.62)
    elif glyph == "8":
        arc(5, 2.61, 3.29, 2.39)
        arc(5, 7.36, 3.61, 2.41)
    else:
        raise ValueError(f"No die for {glyph}")
    sdf = cv2.distanceTransform(stroke, cv2.DIST_L2, 5) - cv2.distanceTransform(
        1 - stroke, cv2.DIST_L2, 5
    )
    return cv2.GaussianBlur(sdf, (0, 0), 0.0056 * size) / size
