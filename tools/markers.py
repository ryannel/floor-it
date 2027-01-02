"""Masking tape stock and the two edges of the child's bedroom circuit.

The pencil line and the tape were laid before the ramp props. Paper stays
close enough to the floor to be crossed at any angle. A bright margin along
its inner edge and a dark one outside read in sun as well as under the fort.
"""

from functools import lru_cache
import numpy as np
from paths import Y, MOON, TOWN, belt
from roadway import Coating, lays, rug_height
from shop import Finish, rgb, relief

BLUE = 0x129DEB
MILK = 0xFFEBBC
RED = 0xF34118
BINDING = 0x103554
WIDTH = 0.862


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
    paint[q < 24] = rgb(MILK)
    paint[(q < 4) | (q > w - 8)] = rgb(BINDING)
    paint[(q > w - 19) & (q < w - 15)] = rgb(MILK)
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
        glow=(0.153, 0.163, 0.164),
        emission=paint,
    )


def strips(a, w):
    # Short, slightly wonky lengths, like laying out a real circuit without
    # taking your finger off the roll. Red and cream mark inside kerbs.
    rng = np.random.default_rng(815)
    length = w.length
    count = round(length / 4.64)
    stride = length / count
    with lays(a, Coating.TAPE):
        for i in range(count):
            start = 1.36 + i * stride
            middle = start + stride * 0.5
            fork = w.start - 1 < middle < w.end or MOON[0] - 1 < middle < MOON[1]
            bend = w.turn(middle + 1.6)
            for side in (-1, 1):
                inside = side * bend > 0.015 and not fork
                pieces = 2 if inside else 1
                for j in range(pieces):
                    colour = (MILK if j else RED) if inside else BLUE
                    width = WIDTH * (1.36 if inside else 1.0)
                    s = start + j * stride / pieces
                    u = np.linspace(0, 1, 4)
                    span = stride / pieces - 0.028
                    lane = side * (7.41 + (0.076 if inside else 0.0))
                    lean = rng.uniform(-0.079, 0.079)
                    wander = rng.uniform(-0.067, 0.067) + (u - 0.5) * lean
                    station = s + np.outer(u, np.full(2, span))
                    station += np.array([-0.5, 0.5])[None, :] * rng.uniform(
                        -0.121, 0.121
                    )
                    x = lane + wander[:, None] + width * np.array([-0.5, 0.5])[None, :]
                    edge = 0.009 + 0.076 * belt(station, *TOWN, 2.0)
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
