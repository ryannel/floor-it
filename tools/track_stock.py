"""Close finishes for the tracks the camera looks straight down.

Keep print and wear at the scale of the object. Add the smaller structure
of the material in its own space. The same fibres and grain catch the sun
in the normal and roughness maps as those you see in the base colour.
"""

from functools import lru_cache

import cv2
import numpy as np
from shop import Finish, relief


def field(shape, seed):
    rng = np.random.default_rng(seed)
    y, x = np.indices(shape, dtype=np.float32)
    y /= shape[0]
    x /= shape[1]

    def grain(w, h):
        return cv2.remap(
            rng.standard_normal((h, w), dtype=np.float32),
            x * w,
            y * h,
            cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_WRAP,
        )

    return x, y, grain


def packed_roughness(surface):
    return np.stack((np.full_like(surface, 255), surface, np.zeros_like(surface)), -1)


@lru_cache(maxsize=1)
def ruler():
    # Narrow pores run along the grain. A few dark open ends interrupt
    # the shellac. The same cut supplies the two boards and moving leaf.
    size = 1280
    x, _, grain = field((size, size), 4201)
    flow = x + 0.008 * grain(5, 3) + 0.0019 * grain(13, 9)
    ridges = np.sin(np.pi * 2 * (flow * 41 + 0.4 * grain(30, 7)))
    lines = grain(284, 18)
    fibres = grain(937, 91)
    pores = grain(727, 454)
    pits = np.clip(fibres + pores * 0.55 - 1.28, 0, 2)
    tone = (
        0.49
        + 0.057 * grain(9, 7)
        + 0.061 * grain(14, 3)
        + 0.06 * grain(78, 6)
        + 0.062 * lines
        + 0.044 * ridges
        + 0.041 * pores
        - 0.061 * fibres
        - 0.188 * pits
    )
    colour = np.array([153, 73, 36], np.float32) + np.clip(tone, 0, 1)[
        ..., None
    ] * np.array([102, 147, 133], np.float32)
    height = 0.28 * lines + 0.085 * ridges - 0.33 * pits + 0.08 * pores
    return Finish(
        "School ruler",
        roughness=0.46,
        diffuse=colour,
        normal=relief(height, 0.48),
        orm=packed_roughness(205 - tone * 80 + 17 * pits),
    )


@lru_cache(maxsize=1)
def pressed_board():
    # The long folds in this flattened carton have a much lower contrast
    # than the little fibres embedded in the liner.
    from atelier import scan

    size = 1792
    x, _, grain = field((size, size), 1928)
    base = cv2.resize(scan("home", 0), (size, size), interpolation=cv2.INTER_CUBIC)
    kraft = base * np.array([0.782, 0.781, 0.84], np.float32)
    fibre = grain(1208, 427)
    pulp = grain(842, 1241)
    flute = np.cos(2 * np.pi * (x * 35 + 0.051 * grain(12, 4)))
    spots = np.maximum(0.0, grain(542, 707) + fibre * 0.21 - 1.51)
    tone = 3.9 * fibre + 3.7 * pulp - 29 * spots + 1.86 * flute
    val = base.mean(axis=-1)
    print_relief = (val - cv2.GaussianBlur(val, (0, 0), 5)) / 13
    height = 0.7 * print_relief + 0.44 * fibre + 0.37 * pulp - spots + 0.78 * flute
    return Finish(
        "Pressed board",
        roughness=0.89,
        metal=0.002,
        diffuse=kraft + tone[..., None],
        normal=relief(height, 0.16),
        orm=packed_roughness(222 + 10 * print_relief + 8.5 * fibre),
    )


def rug(printing):
    """Loop pile, with print broken at each turn of a thread."""
    from needlework import yarn_face

    size = 3072
    dye = cv2.resize(printing, (size, size), interpolation=cv2.INTER_CUBIC)
    # A row of tight loops alternating with its neighbour. Warp the
    # fabric under the print, leaving the roads the width a toy needs.
    x, y, grain = field((size, size), 360)
    row = y * 383 + 0.27 * grain(67, 25) + 0.13 * grain(153, 172)
    twist = np.cos(2 * np.pi * row) * np.sin(
        2 * np.pi * (x * 457 + 0.39 * row + 0.37 * grain(90, 43))
    )
    rgb = dye.astype(np.float32) * (1.0 + 0.070 * twist[..., None])
    del x, y, grain, row, twist
    diffuse, normal = yarn_face(rgb, 0.58, 3028, 0.96)
    return Finish(
        "Town rug",
        roughness=0.91,
        diffuse=diffuse,
        normal=normal,
        glow=(0.019, 0.019, 0.019),
    )


def star_paper(printing):
    # The lining of the rocket tunnel is a glow-in-the-dark sheet.
    # Tiny pits scatter light in the navy paper under the embossed stars.
    size = 1536
    dye = cv2.resize(printing, (size, size), interpolation=cv2.INTER_CUBIC)
    _, _, grain = field((size, size), 4106)
    pulp = grain(717, 1231) + 0.52 * grain(1024, 366)
    value = dye.mean(axis=-1, dtype=np.float32)
    wax = np.clip((value - 76) / 80, 0, 1)
    diffuse = dye.astype(np.float32) + (3.77 * pulp)[..., None]
    return Finish(
        "Stars underfoot",
        roughness=0.91,
        diffuse=diffuse,
        normal=relief(pulp * 0.32 + wax * 2.8, 0.27),
        glow=(0.261, 0.261, 0.261),
        emission=dye,
    )
