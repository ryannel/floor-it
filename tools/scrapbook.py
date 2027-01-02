"""Pack the bedroom drawings into linear RGBA view tiles for the club artwork.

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


def drawings(side):
    """18 tooth of manila stock, 19 Marmalade, 20 highlighter, 21..24 drawings."""
    from screenprint import kitten

    with Image.open(ART / "surfaces/home.png") as image:
        sheet = image.convert("RGB")
        w, h = sheet.width // 2, sheet.height // 2
        grain = sheet.crop((13, 13, w - 13, h - 13)).resize(
            (side, side), Image.Resampling.LANCZOS
        )
    pulp = srgb(grain).mean(axis=-1)
    rng = np.random.default_rng(855)
    tooth = (pulp - pulp.mean()) * 0.52 + rng.normal(0.90, 0.027, pulp.shape)
    yield rgba(tooth[..., None], np.ones_like(tooth))
    y, x = (np.indices(pulp.shape) + 0.5) / side
    yield kitten(side)
    # A blunt felt pen, broad strokes with streaks where the ink ran low.
    p = np.minimum(x, 1.0 - x)
    tip = p - 0.017 - 0.022 * y - rng.uniform(-0.005, 0.007, (side, 1))
    v = y + np.sin(x * 5.36) * 0.019 + np.sin(x * 12.01) * 0.011
    ink = np.clip(226 * tip, 0, 1) * np.clip(74 * np.minimum(v - 0.08, 0.918 - v), 0, 1)
    pressure = rng.uniform(0.968, 1.06, (side, 1)) + 0.024 * np.sin(y * 42.1)
    yield rgba(tooth[..., None], ink * pressure)
    yield from cutouts(side)
    yield from clippings(side)


# Little scissors, deliberately long straight cuts. Keep the same contours
# at every resolution so the pasted drawing and its shadow meet.
CARS = (
    "11,307 38,241 136,208 189,136 318,116 368,154 489,126 502,198 444,207 493,304 450,427 313,452 263,394 160,470 83,436 20,402",
    "527,316 578,224 647,164 540,147 655,73 809,54 931,13 995,22 975,80 1000,148 955,161 988,218 964,228 980,385 922,419 885,467 755,446 716,410 647,463 566,431 519,385",
    "1016,339 1039,266 1214,210 1248,183 1299,218 1349,168 1402,172 1421,196 1492,213 1517,342 1461,417 1344,430 1318,385 1223,373 1196,428 1101,416 1069,377",
    "6,690 116,598 192,544 290,517 342,552 316,604 467,604 487,760 435,779 482,841 453,955 307,991 244,955 235,918 171,991 60,980 9,887 51,789 23,764",
    "485,864 551,768 698,679 808,657 1005,619 1002,723 920,737 991,785 965,886 921,920 802,919 771,890 704,884 627,915 547,888",
    "1022,769 1047,692 1172,657 1343,651 1433,623 1492,650 1521,722 1497,860 1443,878 1408,940 1308,949 1265,904 1199,896 1153,948 1062,928 1014,818",
)
CUTS = (
    "43,644 345,627 311,760 376,770 282,936 194,1011 2,819 6,776 75,759",
    "426,642 550,628 737,641 692,764 769,776 577,1013 388,811 398,775 456,768",
    "771,802 863,712 915,769 1088,606 1170,679 1044,816 927,1006 851,929",
    "1138,1020 1150,931 1210,837 1148,862 1169,778 1298,673 1428,582 1518,577 1524,687 1469,823 1432,951 1346,967 1356,893 1307,955 1175,1020",
)


def pasted(sheet, outline, side):
    pts = np.array([list(map(int, pt.split(","))) for pt in outline.split()])
    lo, hi = pts.min(0), pts.max(0)
    size = int(max(hi - lo)) + 42
    delta = (lo + hi - size) // 2
    # The outer paper is continuous through a scissor cut close to an edge.
    rgb = np.asarray(sheet)
    xs = np.arange(size) + delta[0]
    ys = np.arange(size) + delta[1]
    paper = Image.fromarray(
        rgb[np.ix_(ys.clip(0, rgb.shape[0] - 1), xs.clip(0, rgb.shape[1] - 1))]
    )
    mask = Image.new("L", paper.size)
    ImageDraw.Draw(mask).polygon((pts - delta).ravel().tolist(), fill=255)
    tile = paper.resize((side, side), Image.Resampling.LANCZOS)
    a = np.asarray(mask.resize((side, side), Image.Resampling.LANCZOS)) / 255.0
    colour = np.where((a > 0.01)[..., None], srgb(tile), np.array([1.0, 0.88, 0.77]))
    yield rgba(colour, a)


def clippings(side):
    """25..30 cars, 31..34 pins, tick, rocket, 35..37 felt pen, 38..45 tape."""
    with Image.open(ART / "bedroom/pitcrew.png") as original:
        sheet = original.convert("RGB")
        assert sheet.size == (1536, 1024)
        for points in CARS:
            yield from pasted(sheet, points, side)
    with Image.open(ART / "bedroom/clubhouse.png") as original:
        sheet = original.convert("RGB")
        assert sheet.size == (1536, 1024)
        for points in CUTS:
            yield from pasted(sheet, points, side)
    from feltpen import alphabet

    yield from alphabet(side)
    yield from cassette(side)


def cassette(side):
    """Three by two tiles and two independently rotating cream spools."""
    with Image.open(ART / "bedroom/overtape.png") as original:
        sheet = original.convert("RGBA")
    assert sheet.size == (1536, 1024)

    def tile(block):
        block = block.resize((side, side), Image.Resampling.LANCZOS)
        return rgba(
            srgb(block.convert("RGB")), np.asarray(block.getchannel("A")) / 255.0
        )

    for y in range(0, 1024, 512):
        for x in range(0, 1536, 512):
            yield tile(sheet.crop((x - 8, y - 8, x + 520, y + 520)))
    # Cut the toothed brass-coloured rings at their outer races.
    y, x = (np.indices((224, 224)) + 0.5) - 112.0
    for cx in (445, 1092):
        reel = sheet.crop((cx - 112, 367, cx + 112, 591))
        mask = np.clip(94.0 - np.hypot(x, y), 0.0, 1.0)
        reel.putalpha(Image.fromarray((mask * 255).astype("uint8")))
        yield tile(reel)
