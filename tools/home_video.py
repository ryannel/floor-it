"""Print the parts of a video you can see from a toy car.

Each set of labels shares a press sheet. The long back edges and the
short ends read upright when the cassette is lying on the floor.
"""

from functools import lru_cache

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shop import STUDIO, X, Y, Z, rgb
from storybooks import print_stock

TYPE = STUDIO / "engine/tests/crowd-2d-status/assets/type/Roboto-Regular.ttf"
NAVY, CREAM, RED = 0x142444, 0xFFEAC1, 0xC93427
SLIPS = (
    ("CARTOONS", "DO NOT ERASE", 0x176772),
    ("HOLIDAY", "PORTHCOVE '99", 0xA43722),
    ("SAT AM", "7.00 - 10.00", 0x483163),
    ("MOON EXPRESS", "ROCKET KIDS   3", 0xAC3020),
    ("THE LOST STAR", "ROCKET KIDS   2", 0x234C84),
    ("LIFT OFF!", "ROCKET KIDS   1", 0xBF491A),
    ("DAD'S RACE", "MAY  1999", 0x273953),
    ("SPORTS DAY", "JUNE  2000", 0x273953),
)


def lettering(im, words, bounds, ink, *, bold=False, italic=False):
    x, y, w, h = bounds
    face = ImageFont.truetype(str(TYPE), 146)
    stroke = 7 if bold else 1
    l, t, r, b = face.getbbox(words, stroke_width=stroke)
    die = Image.new("L", (r - l + 36, b - t + 6))
    ImageDraw.Draw(die).text(
        (18 - l, 3 - t), words, font=face, fill=255, stroke_width=stroke
    )
    if italic:
        die = die.transform(
            die.size,
            Image.Transform.AFFINE,
            (1, 0.18, -die.height * 0.09, 0, 1, 0),
            Image.Resampling.BICUBIC,
        )
    im.paste(
        rgb(ink), (x, y, x + w, y + h), die.resize((w, h), Image.Resampling.LANCZOS)
    )


@lru_cache(None)
def hand():
    # The same pen the child used to write the names of the cars.
    from feltpen import alphabet

    return tuple(
        Image.frombytes("RGBA", (512, 512), layer).getchannel("A")
        for layer in alphabet(512)
    )


def written_title(im, title, centre, seed):
    rng = np.random.default_rng(seed)
    row = []
    for c in title:
        if c == " ":
            row.append(Image.new("L", (45, 128)))
            continue
        i = 38 if c == "'" else ord(c) - ord("A")
        page, tile = divmod(i, 16)
        x, y = tile % 4 * 128, tile // 4 * 128
        glyph = hand()[page].crop((x, y, x + 128, y + 128))
        l, _, r, _ = glyph.point(lambda v: 255 if v > 32 else 0).getbbox()
        row.append(glyph.crop((l - 6, 0, r + 6, 128)))
    text = Image.new("L", (sum(c.width for c in row), 150))
    x = 0
    for glyph in row:
        text.paste(
            glyph.rotate(rng.uniform(-4, 4), Image.Resampling.BICUBIC),
            (x, int(rng.integers(5, 16))),
        )
        x += glyph.width
    size = min(text.width, 791)
    x = centre - size // 2
    im.paste(
        rgb(0x153968),
        (x, 21, x + size, 171),
        text.resize((size, 150), Image.Resampling.LANCZOS),
    )


def spine(index):
    title, sub, colour = SLIPS[index]
    home = index < 3 or index >= 6
    bg, letters = (CREAM, NAVY) if home else (colour, CREAM)
    im = Image.new("RGB", (1536, 192), rgb(bg))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 178, 191), rgb(colour))
    d.rectangle((0, 0, 1536, 10), rgb(NAVY))
    d.rectangle((0, 181, 1536, 192), rgb(NAVY))
    d.rounded_rectangle((24, 58, 158, 132), 7, outline=rgb(CREAM), width=4)
    for x in (61, 121):
        d.ellipse((x - 20, 75, x + 20, 115), outline=rgb(CREAM), width=8)
    d.line((61, 78, 121, 78), fill=rgb(CREAM), width=5)
    for j, tint in enumerate((0x00ABAC, 0xFAB531, 0xE94A2E)):
        x = 186 + j * 24
        d.polygon([(x, 180), (x + 21, 180), (x + 75, 12), (x + 54, 12)], rgb(tint))
    width = min(len(title) * 102, 827)
    x = 322 + (827 - width) // 2
    if not home:
        lettering(im, title, (x + 5, 48, width, 107), NAVY, bold=True, italic=True)
    else:
        d.line((311, 158, 1114, 158), (166, 170, 170), width=2)
    if home:
        written_title(im, title, 716, index + 47)
    else:
        lettering(im, title, (x, 41, width, 107), letters, bold=True, italic=True)
    d.rectangle((1168, 15, 1529, 176), rgb(NAVY))
    lettering(im, sub, (1189, 35, 321, 40), CREAM, bold=True)
    lettering(
        im, "E-180" if home else "VIDEO", (1193, 109, 133, 34), 0xF9BD42, bold=True
    )
    # A small price-code sticker. Vary the bars with each issue.
    rng = np.random.default_rng(index)
    d.rectangle((1357, 86, 1501, 159), rgb(CREAM))
    x = 1369
    while x < 1489:
        w = int(rng.integers(1, 5))
        d.rectangle((x, 92, x + w, 153), rgb(NAVY))
        x += w + int(rng.integers(2, 6))
    return np.asarray(im)


@lru_cache(None)
def sheet(group):
    press = []
    for i in range(group * 3, min(len(SLIPS), group * 3 + 3)):
        press.append(cv2.copyMakeBorder(spine(i), 16, 16, 0, 0, cv2.BORDER_REPLICATE))
    return print_stock(
        "Home videos / " + SLIPS[group * 3][0],
        np.vstack(press).astype("float32"),
        0.52,
        group + 121,
    )


def label(a, index, at, right, width, height):
    group, row = divmod(index, 3)
    count = 2 if group == 2 else 3
    v = (row + 0.5) / count
    half = 96 / (224 * count)
    x, y = right * (width * 0.5), Z * (height * 0.5)
    a.mesh(
        sheet(group),
        np.array([at - x + y, at + x + y, at + x - y, at - x - y]),
        np.tile(np.cross(right, Z), (4, 1)),
        [[0, v - half], [1, v - half], [1, v + half], [0, v + half]],
        [[0, 2, 1], [2, 0, 3]],
    )


def sleeve(a, index, binding):
    for sign in (-1, 1):
        a.box(binding, sign * X * 5.506 + Z * 1.09, (0.094, 17.45, 0.075))
        label(a, index, sign * X * 5.589, sign * Y, 17.22, 2.101)
        # Both ends poke out of stacks at different angles.
        label(a, index, sign * Y * 9.078, -sign * X, 10.064, 1.821)


def cassette(a, index, seam, highlight):
    # The long lid covers the magnetic tape. Ribs in the plastic are
    # large enough to catch sunlight, even in a passing reflection.
    for sign in (-1, 1):
        a.box(seam, sign * X * 5.205, (0.099, 17.58, 0.089))
        a.box(highlight, sign * Y * 8.982, (10.08, 0.087, 0.055))
        for end in (-1, 1):
            for i in range(7):
                p = sign * Y * 9.029 + X * end * (3.321 + i * 0.21)
                a.box(highlight, p, (0.097, 0.127, 1.753))
        label(a, 6 + index % 2, sign * X * 5.301, sign * Y, 15.894, 1.93)
        label(a, 6 + index % 2, sign * Y * 9.066, -sign * X, 6.121, 1.25)
