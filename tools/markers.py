"""Masking tape stock and the two edges of the child's bedroom circuit.

The pencil line and the tape were laid before the ramp props. Paper stays
close enough to the floor to be crossed at any angle. A bright margin along
its inner edge and a dark one outside read in sun as well as under the fort.
"""

from functools import lru_cache
import numpy as np
from paths import MOON, TOWN, belt
from roadway import Coating, lays, rug_height
from shop import Finish, rgb, relief

BLUE = 0x218AD7
MILK = 0xFFCA5E
WIDTH = 0.816


@lru_cache(None)
def roll(colour):
    n, w = 512, 112
    rng = np.random.default_rng(colour)
    along, across = np.indices((n, w), dtype=np.float32)
    # Torn fibres, small ridges across folds and an uneven felt-tip outline.
    grain = rng.normal(size=(n, w))
    grain = 0.64 * grain + 0.36 * np.roll(grain, 1, axis=0)
    q = (
        across
        + 0.57 * grain
        + np.sin(0.081 * along) * 0.84
        + np.sin(0.024 * along) * 1.12
    )
    paint = np.empty((n, w, 3))
    paint[:] = rgb(colour)
    paint[(q < 4) | (q > w - 4)] *= 0.694
    paint[(q < 10) & (q > 8)] *= 1.236
    paint[grain > 1.92] = rgb(0xF7EFDA)
    crease = along - 449.0 - 0.21 * across + grain
    crease = np.exp(-0.027 * crease**2)
    crease += np.exp(-0.542 * (along - 7.5) ** 2)
    paint += grain[..., None] * 12.0
    paint *= 1 - 0.09 * crease[..., None]
    return Finish(
        "Pit tape %06x" % colour,
        roughness=0.83,
        diffuse=paint,
        normal=relief(0.2 * grain + 0.5 * crease, 0.63),
        glow=(0.085, 0.091, 0.077),
        emission=paint,
    )


@lru_cache(maxsize=1)
def doodle():
    from PIL import Image, ImageDraw

    # A fresh oil-pastel arrow on an old exercise book page. Rough up the
    # strokes using the same grain as the paper, visible even at toy height.
    n = 448
    rng = np.random.default_rng(1702)
    y, x = np.indices((n, n))
    paper = np.zeros((n, n, 3)) + rgb(0xFFEEBD)
    paper[y % 43 < 2] = rgb(0x76AFBB)
    paper[(x > 46) & (x < 49)] = rgb(0xE99458)
    ink = Image.new("L", (n, n))
    brush = ImageDraw.Draw(ink)
    path = np.array(
        [
            (36, 175),
            (213, 175),
            (209, 63),
            (416, 218),
            (216, 381),
            (211, 268),
            (39, 279),
        ]
    )
    for i in range(4):
        brush.polygon(
            [tuple(pt) for pt in path + rng.integers(-6, 7, path.shape)], fill=212
        )
    for i in range(5):
        edge = [tuple(pt) for pt in path + rng.integers(-7, 8, path.shape)]
        brush.line(edge + [edge[0]], 255, 10, "curve")
    mask = np.array(ink)
    grain = rng.normal(size=mask.shape)
    hatch = np.cos(x * 0.61 - y * 0.28 + np.sin(x * 0.191) + grain * 0.37)
    paper[mask > 120] = rgb(0xD4350F)
    paper[mask == 255] = rgb(0x233450)
    colour = (
        paper + ((grain * 8.0 + hatch * 10.0) * (1 + 1.88 * (mask == 212)))[..., None]
    )
    return Finish(
        "Pastel turn",
        roughness=0.91,
        diffuse=colour,
        two_sided=True,
        normal=relief(grain * 0.21, 0.41),
        glow=(0.185, 0.151, 0.093),
        emission=colour,
    )


def strips(a, w):
    # A roll of blue masking tape is the whole marking budget. Leave the
    # floorboards bare between scrappy runs, especially on the straights.
    # A child broke the strip into shorter pieces to get round tight bends.
    rng = np.random.default_rng(815)
    length = w.length
    count = round(length / 5.38)
    stride = length / count
    with lays(a, Coating.TAPE):
        for i in range(count):
            start = 1.56 + i * stride
            middle = start + stride * 0.5
            fork = w.start - 2 < middle < w.end or MOON[0] - 2 < middle < MOON[1]
            bend = w.turn(middle + 2.0)
            for side in (-1, 1):
                inside = side * bend > 0.018 and not fork
                pieces = 2 if inside else 1
                for j in range(pieces):
                    colour = MILK if inside else BLUE
                    width = WIDTH * rng.uniform(0.91, 1.04) * (1.12 if inside else 1.0)
                    s = start + j * stride / pieces
                    u = np.linspace(0, 1, 5)
                    span = stride / pieces - (
                        0.49
                        if inside
                        else (
                            0.39
                            if fork
                            else (
                                0.673 if abs(bend) > 0.016 else rng.uniform(1.128, 2.24)
                            )
                        )
                    )
                    lane = side * (7.41 + (0.096 if inside else 0.0))
                    lean = rng.uniform(-0.231, 0.231)
                    wander = rng.uniform(-0.143, 0.143) + (u - 0.5) * lean
                    station = s + np.outer(u, np.full(2, span))
                    station += np.array([-0.5, 0.5])[None, :] * rng.uniform(
                        -0.264, 0.264
                    )
                    x = lane + wander[:, None] + width * np.array([-0.5, 0.5])[None, :]
                    edge = 0.013 + 0.076 * belt(station, *TOWN, 2.0)
                    if side > 0:
                        edge += rug_height(station, x)
                    pos = np.array(
                        [
                            [
                                w.point(t % length, d, h)
                                for t, d, h in zip(row, offset, height)
                            ]
                            for row, offset, height in zip(station, x, edge)
                        ]
                    )
                    uv = np.empty((len(u), 2, 2))
                    uv[:, :, 0] = [0.005, 0.995] if side > 0 else [0.995, 0.005]
                    uv[:, :, 1] = u[:, None]
                    a.grid(roll(colour), pos, uv)
