"""Marmalade's coat. The marks grow with the hair, even on a curved cheek."""

from functools import lru_cache

import cv2
import numpy as np

from shop import Finish, relief


def fade(x):
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def bell(x):
    return np.exp(-x * x)


def field(n, h, k, rng):
    tile = rng.standard_normal((round(h / k), round(n / k)), dtype=np.float32)
    return cv2.resize(tile, (n, h), interpolation=cv2.INTER_CUBIC)


def hair(n, h, angle, seed):
    """Integrate filaments along the local comb. Vary direction by lock."""
    rng = np.random.default_rng(seed)
    y, x = np.indices((h, n), dtype=np.float32)
    sweep = field(n, h, 13, rng)
    direction = angle + sweep * 0.12 + field(n, h, 4, rng) * 0.102
    dx = np.cos(direction)
    dy = np.sin(direction)
    fibre = rng.standard_normal((h, n), dtype=np.float32)
    cloud = np.zeros_like(fibre)
    for k in range(-8, 9):
        # A small bend towards the tip picks up individual guard hairs.
        curve = k * abs(k) * 0.013 * sweep
        xx = x + dx * k + dy * curve
        yy = y + dy * k - dx * curve
        cloud += cv2.remap(
            fibre, xx, yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP
        ) * (1.0 - 0.066 * abs(k))
    locks = field(n, h, 31, rng) * 0.42 + sweep * 0.53
    return cloud / cloud.std() + 0.29 * fibre, locks


def paint(name, strand, locks, dark, white, *, shade=1.0, peach=0.0):
    # Deeper red guard hairs in the stripes. In the pale undercoat, the
    # streaks are finer and catch more of the amber bounce off the boards.
    def tint(values):
        return np.array(values, np.float32)

    root = tint([231, 155, 83])
    warm = root - dark[..., None] * tint([70, 80, 52])
    colour = warm + (tint([255, 239, 213]) - warm) * white[..., None]
    colour += (tint([236, 145, 118]) - colour) * np.asarray(peach)[..., None]
    tips = np.maximum(0.0, strand - 0.77) ** 1.28
    dye = strand * (11.4 - white * 5.2) + locks * 8.6 + tips * (15.8 - white * 10.1)
    colour = colour * np.asarray(shade)[..., None] + dye[..., None]
    height = strand * 0.72 + locks * 1.22
    return Finish(name, diffuse=colour, roughness=0.862, normal=relief(height, 0.29))


def eyes(x):
    """Y on the lash line in head coordinates, first near the nose."""
    f = (np.abs(x) - 1.164) / 2.98
    return 0.149 + 0.441 * f - 0.073 * np.sin(np.pi * f)


def cheeks(s, t):
    """Two soft jowls, a round brow and an underside compressed onto the forefoot."""
    y = 5.31 * np.sin(t)
    band = 6.73 * np.cos(t) * (1 - 0.071 * np.sin(t) + 0.047 * bell((y + 1.72) / 1.74))
    return band * np.sin(s), y


@lru_cache(maxsize=1)
def mask():
    n, h = 3072, 1536
    v, u = np.indices((h, n), dtype=np.float32) + 0.5
    s = np.pi * (2 * u / n - 1)
    t = np.pi * (0.5 - v / h)
    x, y = cheeks(s, t)
    # Part the fur either side of the nose. On the cheeks it sweeps down and
    # out towards the ears. Shorter hairs on the muzzle follow the whiskers.
    a = np.abs(x)
    slope = np.arctan2(-y * 0.78 - 1.79 + 1.11 * bell((y + 1.03) / 1.2), x * 0.83)
    slope += 0.29 * np.sin(2.3 * y) * bell((a - 3.91) / 1.83)
    strand, locks = hair(n, h, slope, 382)
    # The tips spill across pigment boundaries. Even the blaze has a fringe.
    wisp = 0.052 * strand + 0.056 * locks
    x = x + 0.041 * strand
    a = np.abs(x)
    y = y + 0.042 * locks
    front = fade((np.cos(s) - 0.018) * 5.1)
    rim = 0.12 * np.cos(y * 3.47 + x * 0.34)
    # Tabby M, inner forks and two longer temples.
    start = 1.267 + 0.186 * (x < 0)
    runs = [
        (0.096 + 0.227 * (y - 1.36), 0.302, 1.58),
        (1.303 + 0.083 * y + rim, 0.407, start),
        (2.066 + 0.186 * y - rim, 0.344, 1.957),
        (4.177 + 0.148 * y + rim, 0.541, 1.699),
    ]
    dark = np.zeros_like(x)
    for arc, radius, bottom in runs:
        taper = fade((y - bottom) / 1.74)
        mark = bell((a - arc + wisp) / (radius * (0.57 + 0.93 * taper)))
        dark = np.maximum(dark, mark * fade((y - bottom) * 2.25))
    # A paler line around each eye separates the two face stripes.
    stripe = -0.07 + (a - 3.0) * 0.305 + 0.17 * np.cos(x * 1.36)
    bars = bell((y - stripe + wisp * 1.46) / 0.283) + bell(
        (y - stripe + 1.3 + wisp + 0.25 * np.sin(y * 2)) / 0.342
    )
    dark = np.maximum(dark, bars * fade((a - 2.34) * 0.63))
    dark = np.maximum(
        dark, bell((y - 1.65 + wisp - 0.35 * (a - 4.65)) / 0.31) * fade(a - 3.24)
    )
    # Continue the markings around the back of the ears.
    nape = bell(np.sin(s * 7.0 + y * 0.21 + wisp) / 0.48)
    dark = dark * front + nape * (1 - front) * 0.87
    lid = y - eyes(x)
    socket = bell(lid / 0.71) * bell((a - 2.57) / 1.73)
    bridge = (0.703 - 0.196 * y) - np.abs(x - 0.11 * np.sin(y) + wisp)
    blaze = fade((bridge + 0.15) / 0.39) * fade((2.61 - y + wisp) * 1.18)
    muzzle = 1.05 - ((a - 1.01) / 1.49) ** 2 - ((y + 2.94) / 1.581) ** 2
    ivory = np.maximum(fade((muzzle + 0.309 + 2 * wisp) / 0.724), blaze)
    ivory = np.maximum(ivory, fade((-y - 2.93 + wisp + 0.23 * np.sin(a * 2.1)) / 1.37))
    ivory = np.maximum(ivory, 0.797 * socket)
    ivory = np.maximum(
        ivory, 0.523 * bell((y - stripe + 0.699) / 0.36) * fade(a - 2.368)
    )
    ivory = np.maximum(
        ivory, 0.33 * bell((lid - 0.876) / 0.279) * bell((a - 2.42) / 1.93)
    )
    white = ivory * front + (1 - front) * fade((-y - 3.48) / 1.257)
    inner = bell((a - 1.196) / 0.28) * bell((y + 0.146) / 0.55)
    shade = 1 - (0.17 * socket + 0.24 * inner) * front
    shade -= 0.089 * fade((-y - 2.74) * 0.51)
    blush = 0.551 * bell(x / 0.98) * bell((y + 1.7) / 0.73) * front
    return paint("Ginger blaze", strand, locks, dark, white, shade=shade, peach=blush)


@lru_cache(maxsize=None)
def tiger(kind):
    n, h = (1536, 1536) if kind == "haunch" else (1024, 1024)
    v, u = np.indices((h, n), dtype=np.float32) + 0.5
    s, t = u / n, v / h
    angle = np.pi * 0.5 + 0.25 * np.sin(s * 2 * np.pi) + 0.15 * np.cos(t * 11.46 + s)
    strand, locks = hair(n, h, angle, 307 + n)
    twist = np.cos(2 * np.pi * s)
    phase = 0.35 * np.cos(4 * np.pi * s) + 0.061 * strand + 0.12 * locks
    if kind == "haunch":
        waves = t * 10.443 + twist * 0.567 + 0.093 * np.sin(s * 12 * np.pi)
        stripes = bell(np.cos(np.pi * waves + phase) / 0.514)
        dark = stripes * (0.89 - 0.32 * np.maximum(-twist, 0))
        white = fade((-twist - 0.46) * 2.36) * 0.93
    elif kind == "toes":
        dark = np.zeros_like(t)
        white = np.ones_like(t)
    else:
        waves = t * 7.4 + twist * 0.277 + 0.24 * np.cos(t * 8.174)
        dark = bell(np.cos(np.pi * waves + phase) / 0.514) * 0.938
        white = fade((t - 0.63 + 0.067 * twist + locks * 0.012 + strand * 0.014) * 19)
    return paint("Ringed " + kind, strand, locks, dark, white)


@lru_cache(maxsize=1)
def ear():
    n, h = 512, 640
    v, u = np.indices((h, n), dtype=np.float32)
    x = u / (n - 1) * 2 - 1
    t = v / (h - 1)
    strands, locks = hair(n, h, 0.619 * x - 0.306, 103)
    edge = fade((0.801 - np.abs(x + 0.011 * strands)) * 11) * fade((t - 0.087) * 9)
    light = np.maximum(0, -x) * 0.21 - t * 0.27
    return paint(
        "Peach ear",
        strands,
        locks,
        0.19 + t * 0.246,
        0.57 * bell((np.abs(x) - 0.82) / 0.177),
        shade=1.179 + light,
        peach=edge * 0.914,
    )
