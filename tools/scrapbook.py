"""Pack the bedroom drawings into linear RGBA view tiles for the 2D paper props.

All cut lines are in the original sheet's pixel coordinates. Extend the
paper white through the transparent margin for mipmapped paper edges.
"""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ART = Path("art")
# A medal, a little smiling cup, Button, a flag. Each fits on one tile.
SHAPES = (
    (
        (954, 802),
        (1046, 787),
        (1147, 824),
        (1204, 890),
        (1210, 995),
        (1173, 1052),
        (1118, 1094),
        (1178, 1225),
        (1100, 1183),
        (1072, 1245),
        (1030, 1117),
        (979, 1240),
        (938, 1176),
        (839, 1208),
        (909, 1060),
        (855, 995),
        (867, 896),
    ),
    (
        (829, 493),
        (855, 452),
        (920, 452),
        (932, 410),
        (1196, 419),
        (1194, 461),
        (1231, 465),
        (1251, 515),
        (1246, 580),
        (1187, 631),
        (1134, 635),
        (1087, 676),
        (1108, 699),
        (1142, 705),
        (1157, 780),
        (919, 779),
        (937, 694),
        (997, 676),
        (954, 628),
        (878, 612),
        (833, 555),
    ),
    (
        (354, 681),
        (375, 576),
        (473, 536),
        (535, 465),
        (706, 477),
        (766, 452),
        (833, 455),
        (794, 551),
        (843, 600),
        (791, 716),
        (734, 775),
        (647, 759),
        (627, 706),
        (525, 720),
        (497, 765),
        (396, 769),
        (382, 703),
    ),
    (
        (31, 419),
        (126, 405),
        (214, 451),
        (350, 416),
        (369, 580),
        (362, 639),
        (253, 693),
        (161, 654),
        (105, 641),
        (72, 778),
        (0, 796),
        (12, 546),
    ),
)


def srgb(tile):
    v = np.asarray(tile, np.float32) / 255
    return np.where(v < 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def rgba(light, opacity):
    v = np.broadcast_to(light, (*opacity.shape, 3))
    return (
        np.round(np.clip(np.dstack((v, opacity)), 0, 1) * 255)
        .astype(np.uint8)
        .tobytes()
    )


def cutouts(side):
    with Image.open(ART / "bedroom/shoebox.png") as original:
        sheet = original.convert("RGB")
    assert sheet.size == (1254, 1254)
    for outline in SHAPES:
        # Keep a generous empty band for downsampling the tilted corners.
        xy = np.array(outline)
        low, high = xy.min(0), xy.max(0)
        size = int((high - low).max()) + 48
        start = (low + high - size) // 2
        box = (*start, *(start + size))
        tile = sheet.crop(box).resize((side, side), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size))
        ImageDraw.Draw(mask).polygon((xy - start).ravel().tolist(), fill=255)
        alpha = np.asarray(mask.resize((side, side), Image.Resampling.LANCZOS)) / 255.0
        colour = np.where(
            (alpha > 0.02)[..., None], srgb(tile), np.array([1.0, 0.87, 0.72])
        )
        yield rgba(colour, alpha)


def paper_stock(side):
    """18 tooth of manila stock, 19 crepe tape, 20 highlighter, 21..24 drawings."""
    with Image.open(ART / "surfaces/home.png") as image:
        sheet = image.convert("RGB")
        w, h = sheet.width // 2, sheet.height // 2
        grain = sheet.crop((13, 13, w - 13, h - 13)).resize(
            (side, side), Image.Resampling.LANCZOS
        )
        tape = sheet.crop((w + 9, h + 9, w * 2 - 9, h * 2 - 9)).resize(
            (side, side), Image.Resampling.LANCZOS
        )
    pulp = srgb(grain).mean(axis=-1)
    rng = np.random.default_rng(855)
    tooth = (pulp - pulp.mean()) * 0.52 + rng.normal(0.90, 0.027, pulp.shape)
    yield rgba(tooth[..., None], np.ones_like(tooth))
    y, x = (np.indices(pulp.shape) + 0.5) / side
    # Tear at either end of the strip, with a couple of long fibres hanging on.
    jag = rng.normal(0.027, 0.009, (2, side)) + np.sin(np.arange(side) * 0.71) * 0.008
    mask = (
        (x > jag[0, :, None]) & (x < 1.0 - jag[1, :, None]) & (y > 0.041) & (y < 0.959)
    )
    yield rgba(srgb(tape), mask.astype(float) * 0.939)
    # A blunt felt pen, broad strokes with streaks where the ink ran low.
    p = np.minimum(x, 1.0 - x)
    tip = p - 0.017 - 0.022 * y - rng.uniform(-0.005, 0.007, (side, 1))
    v = y + np.sin(x * 5.36) * 0.019 + np.sin(x * 12.01) * 0.011
    ink = np.clip(226 * tip, 0, 1) * np.clip(74 * np.minimum(v - 0.08, 0.918 - v), 0, 1)
    pressure = rng.uniform(0.968, 1.06, (side, 1)) + 0.024 * np.sin(y * 42.1)
    yield rgba(tooth[..., None], ink * pressure)
    yield from cutouts(side)
