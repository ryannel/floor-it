"""What the two children sat on in front of the television.

The flannel was pulled from the end of the bed. The two pads compress
the filling. The fabric changes the shape of the room well behind the
race line. Leave the low rugs between the loose edge and the tape.
"""

from functools import lru_cache

import cv2
import numpy as np
from scipy.interpolate import PchipInterpolator

from atelier import scan
from shop import Finish, relief, sw
from thrum_pipeline.asset.fabrication.bends import bent_section

# X, back hem, front hem. The narrow end tucks behind the foot of the bed.
SPAN = np.array(
    [
        (122.12, -45.78, -40.08),
        (124.65, -45.98, -40.33),
        (129.65, -46.05, -42.48),
        (131.48, -53.06, -41.43),
        (132.72, -56.31, -41.90),
        (140.22, -55.89, -43.13),
        (152.28, -59.76, -40.78),
        # Pulled towards the console where the leads leave the floor.
        # Keep the hem inside the corner, at least three units off the
        # tape. The exposed floor is wide enough to catch a slide.
        (159.24, -69.75, -38.41),
        (166.21, -77.06, -37.87),
        (172.46, -83.72, -36.81),
        (181.57, -88.96, -36.55),
        (191.65, -89.81, -39.35),
        (197.87, -85.18, -46.63),
        (200.89, -79.47, -52.54),
        (202.51, -72.44, -58.93),
        (203.21, -66.17, -63.24),
    ]
)
EDGE = PchipInterpolator(SPAN[:, 0], SPAN[:, 1:])
HANDSETS = ((166.03, -55.63, -0.176), (187.86, -60.796, 0.27))
MOVIE = (143.62, -49.11, 1.458)
PAD_TILT = -1.417
VHS_TILT = -1.509
UP = np.array([0.0, 1.0, 0.0])


def ease(t):
    x = np.clip(t, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


@lru_cache(None)
def weave(i=0):
    label = [
        "Padded / School flannel",
        "Padded / Cotton lining",
        "Padded / Corduroy",
        "Padded / Denim",
    ][i]
    tile = scan("../bedroom/camping", i)
    value = tile.mean(axis=2)
    nap = value - cv2.GaussianBlur(value, (0, 0), 1.82)
    rough = np.clip(0.943 + nap * 0.0025, 0.65, 1.0)
    coat = np.stack((np.ones_like(rough), rough, 0.0 * rough), axis=2)
    return Finish(
        label,
        diffuse=tile,
        roughness=0.93,
        orm=coat * 255.0,
        normal=relief(nap * 0.029, 0.65),
    )


def tuck(x, z):
    a, b = SPAN[0, 0], SPAN[-1, 0]
    limits = EDGE(np.clip(x, a, b))
    return np.minimum.reduce(
        [np.minimum(x - a, b - x), z - limits[..., 0], limits[..., 1] - z]
    )


def crest(x, z):
    # A trough at the foot of the bed, two long creases radiating
    # from one grip and the little dry folds by the turned-over hem.
    s = tuck(x, z)
    q = z + 50.0 + 1.39 * np.cos(x * 0.167) + np.sin(z * 0.53 + x * 0.3) * 0.51
    ridge = np.exp(-(((q + 3.3 - 0.18 * (x - 148.0)) / 2.31) ** 2))
    ripple = (
        0.356 * np.cos(0.93 * z + 0.431 * x + 0.71 * np.sin(0.717 * x))
        + 0.217 * np.cos(1.48 * x - 0.64 * z - 0.591 * np.sin(z))
        + 0.103 * np.sin(1.64 * z + 0.63 * x)
        + 0.092 * np.sin(0.462 * x - 2.316 * z)
    )
    puff = (
        2.38
        + 2.18 * ridge
        + 1.34 * np.cos(0.34 * x - 0.17 * z)
        + 0.834 * np.sin(0.41 * q + 0.17 * x)
        + ripple
    )
    high = 1.12 + 0.891 * np.sin(0.201 * x + 0.171 * z)
    puff += high * np.exp(-(((s - 2.37) / 1.83) ** 2))
    rim = (
        0.431
        + 0.163 * np.sin(0.45 * x + 0.233 * z) ** 2
        + 0.183 * np.cos(0.65 * z - 0.31 * x) ** 2
    )
    apron = (
        2.84
        + 0.66 * np.cos(x * 0.76 + z * 0.296)
        + 0.43 * np.sin(0.452 * x - 0.371 * z)
    )
    loft = rim + (puff * 0.882 + 0.306) * np.sqrt(ease(s / apron))
    # The tucked-in end thins below the corner of the bed frame.
    loft = 0.4 + (loft - 0.4) * (0.57 + 0.43 * ease((x - 125.0) / 7.0))
    # Weight spreads out into the cloth around the grips.
    for i, (cx, cz, yaw) in enumerate((*HANDSETS, MOVIE)):
        dx, dz = x - cx, z - cz
        u = dx * np.cos(yaw) - dz * np.sin(yaw)
        v = dx * np.sin(yaw) + dz * np.cos(yaw)
        # The plane of the underside slopes towards the cable. The
        # cloth indents under the handles and puffs out around them.
        pad = i < 2
        wide, long = (10.23, 7.99) if pad else (6.14, 9.79)
        r = ((u / wide) ** 8 + (v / long) ** 8) ** 0.125
        slope = 1.0 / np.tan(PAD_TILT if pad else VHS_TILT)
        support = (2.18 if pad else 1.862) + slope * v
        if pad:
            support += 0.132 * np.exp(-((u / 4.61) ** 2))
        t = ease((1.335 - r) / 0.352) * ease(s / 0.883)
        lip = 0.635 * np.exp(-(((r - 1.177) / 0.127) ** 2)) * ease(s / 1.26)
        loft += (support - loft) * t + lip * (1.0 - t)
    return np.maximum(loft, 0.272) * ease((s + 0.34) / 0.34)


def flannel(a):
    x = np.linspace(SPAN[0, 0], SPAN[-1, 0], 313)
    u, v = np.meshgrid(x, np.linspace(0, 1, 191))
    lo, hi = EDGE(x).T
    z = lo + (hi - lo) * v
    upper = crest(u, z)
    p = np.stack([u, upper, z], axis=-1)
    # Let the check curve around the folds, including a gathered part
    # running diagonally down the cover. The cotton underneath is plain.
    warp = u + 0.318 * np.sin(0.48 * z + 0.17 * u) + 0.285 * np.sin(0.57 * u)
    weft = z + 0.55 * np.sin(0.4 * u + 0.214 * z) + 1.2 * np.cos(0.19 * u + 0.08 * z)
    uv = np.stack([warp, weft], -1) / 13.8
    a.grid(weave(), p, uv, flip=True, crease=1.42)
    # Join the upper layer back to itself under the turned edge. The hem
    # crimps the filling. The opening faces downwards into the boards.
    rim = np.concatenate([p[0], p[1:, -1], p[-1, -2::-1], p[-2:0:-1, 0]])
    tangent = np.roll(rim, -1, axis=0) - np.roll(rim, 1, axis=0)
    out = np.cross(UP, tangent)
    out /= np.linalg.norm(out, axis=-1)[:, None]
    edge = np.vstack([rim, rim[0]])
    out = np.vstack([out, out[0]])
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=-1))]
    a0 = edge[:, 1:2]
    base = edge - a0 * UP
    low = 0.016
    # Narrow piping runs around an otherwise soft, low lip.
    levels = np.linspace(0, 1, 11)[:, None, None]
    turn = 0.5 * (1 + np.cos(np.pi * levels))
    g = base + UP * (low + (a0 - low) * turn) + 0.241 * np.sin(np.pi * levels) * out
    m = np.stack(np.meshgrid(length / 5.15, np.linspace(0, 0.229, len(levels))), axis=2)
    a.grid(weave(1), g, m, crease=1.37)
    for material, path, radius in [
        (sw("French seam", 0xDDD49F, 0.89), g[3], 0.063),
        (sw("Double welt", 0x445C72, 0.93), g[5], 0.102),
    ]:
        section, normals = bent_section(path, radius, 8)
        a.grid(material, section, normal=normals)
