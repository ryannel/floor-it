"""The same box of old building blocks, from the little train up to the ramp."""

from functools import lru_cache

import cv2
import numpy as np
from PIL import Image

from shop import HOME, Assembly, Finish, relief, rgb, rot_y, scatter
from thrum_pipeline.asset.fabrication.pressing import pressing
from woodtype import alphabet

# Faded printer's inks. The dark blue, the red and the green were
# pulled from the same jar as the wooden houses and the locomotive.
INKS = (0x195597, 0xCE3521, 0xE99410, 0x0D8067, 0xB9312E, 0x4156A5, 0x117489, 0x7B9236)


@lru_cache(None)
def board(which, n=384):
    with Image.open(HOME / "art/bedroom/beech.png") as sheet:
        w, h = sheet.size
        x, y = which % 2 * (w // 2), which // 2 * (h // 2)
        crop = (x + 10, y + 10, x + w // 2 - 10, y + h // 2 - 10)
        return np.array(
            sheet.convert("RGB").crop(crop).resize((n, n), Image.Resampling.LANCZOS),
            np.float32,
        )


def shade(v, colour):
    return v[..., None] * np.array(rgb(colour), np.float32)


def finish(tag, wood, paint, coverage, *, dirt=1.0, dent=0.0):
    # The ink mostly closes the pores but the grain is still legible
    # beneath it. A pass of bare fingers wears the high spots smoother.
    grain = wood.mean(-1)
    detail = grain - cv2.GaussianBlur(grain, (0, 0), 2.23)
    tinted = shade(
        1
        + (grain - grain.mean()) * 0.00245
        + (board(2, len(wood)).mean(-1) - 85) * 0.002,
        paint,
    )
    ink = np.asarray(coverage, dtype=np.float32)
    albedo = (wood + (tinted - wood) * ink[..., None]) * np.asarray(dirt)[..., None]
    rough = np.clip(0.753 - 0.246 * ink + 0.0033 * detail, 0.38, 0.841)
    orm = 255 * np.stack((np.ones_like(rough), rough, np.zeros_like(rough)), -1)
    height = (1.0 - 0.55 * ink) * detail * 0.023 + ink * 0.31 + dent
    return Finish(
        tag, roughness=0.924, diffuse=albedo, normal=relief(height, 0.796), orm=orm
    )


@lru_cache(None)
def bare(which=0):
    return finish(
        ("Beech", "End grain", "Varnish", "Crayon marks")[which], board(which), 0, 0
    )


@lru_cache(None)
def die(letter, index):
    n = 320
    seed = ord(letter) * 63 + index
    y, x = (np.indices((n, n), np.float32) + 0.5) / n - 0.5
    noise = scatter(n, seed, (17, 53, 98, 315))
    jitter = scatter(n, seed + 641, (111, 245, 306))
    # A single shallow pocket cut around the letter leaves a continuous
    # frame. The paint roller skipped the floor and the foot of the cut.
    a, b = np.abs(x) - 0.306, np.abs(y) - 0.306
    square = np.minimum(np.maximum(a, b), 0) + np.hypot(
        np.maximum(a, 0), np.maximum(b, 0)
    )
    field = np.maximum(square - 0.043, alphabet(letter, n))
    # Keep the more fragile corners clear of ink.
    u, v = np.maximum(0, np.abs(x) - 0.386), np.maximum(0, np.abs(y) - 0.386)
    band = np.minimum(field, 0.063 - np.hypot(u, v))
    wood = board((index + ord(letter)) % 2 * 3, n)
    wood = np.flip(wood, axis=seed % 2)
    weather = 4.5 * np.maximum(0, noise - 1.10) + 1.15 * jitter
    dry = (wood.mean(-1) - 174) * 0.051
    paint = np.clip(0.48 + 0.56 * (n * band - weather - dry), 0, 1)
    # A few isolated paint flecks have been knocked out down to the wood.
    paint *= 1 - np.clip((noise * 0.8 + jitter - 3.18) * 1.61, 0, 1)
    shadow = (
        1
        - 0.174 * np.exp(-(((field + 0.014) / 0.016) ** 2))
        - 0.067 * np.clip(-field * 50, 0, 1)
    )
    surface = finish(
        f"Wood type {letter} {index}",
        wood,
        INKS[index],
        paint,
        dirt=shadow,
        dent=-0.51 * np.exp(-(((field + 0.017) / 0.009) ** 2)),
    )
    t = np.linspace(0.048, 0.952, 73, dtype=np.float32)
    q = cv2.remap(field, *np.meshgrid(t * n - 0.5, t * n - 0.5), cv2.INTER_LINEAR)
    h = np.clip((0.004 - q) / 0.029, 0.0, 1.0)
    return surface, -0.0185 * h * h * (3 - 2 * h)


@lru_cache(None)
def brick(letter, index):
    ink, recess = die(letter, index)
    a = Assembly("Letter " + letter)
    pressing(
        a,
        bare(),
        (0.0, 0.0, 0.0),
        (1.0, 1.0, 1.0),
        0.048,
        prints={
            "top": bare(1),
            "bottom": bare(1),
            "left": bare(3),
            "front": ink,
            "back": ink,
        },
        heights={"front": recess, "back": recess},
        steps=4,
    )
    return a


def block(a, c, sz, turn=0.0, col=1, letter="B"):
    a.join(brick(letter, col % len(INKS)), c, rot_y(turn) * sz)
