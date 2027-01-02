"""Print the club badge, scuffed enamel and speed dial at their largest screen sizes."""

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from scrapbook import rgba, srgb

NAVY = (17, 41, 90)
CREAM = (255, 232, 184)
RED = (206, 47, 28)


def enamel(side):
    """Nine-sliced in the game. The exposed flecks reveal the metal underneath."""
    rng = np.random.default_rng(864)
    y, x = np.indices((side, side), dtype=np.float32) + 0.5
    # Distance from a round pressed edge. Light streams in from the window.
    u = np.maximum(0, abs(x - side / 2) - side / 2 + 72)
    v = np.maximum(0, abs(y - side / 2) - side / 2 + 72)
    r = np.hypot(u, v)
    lip = 68.0 - r
    light = ((x < side / 2) * 2 - 1) * u + ((y < side / 2) * 2 - 1) * v
    light = light / np.maximum(r, 1)
    noise = rng.normal(0.0, 1.0, size=(side, side))
    broad = np.asarray(
        Image.fromarray(rng.standard_normal((62, 62), dtype=np.float32)).resize(
            (side, side), Image.Resampling.BICUBIC
        )
    )
    # A thin band of chipped paint where the lid rubs against the box.
    worn = 1.65 * np.exp(-(((lip - 6.29) / 4.77) ** 2)) + 0.27 * np.maximum(broad, 0)
    flecks = np.clip((noise + 0.838 * broad + worn - 3.84) * 2.1, 0.0, 1.0)
    press = 0.835 + 0.078 * (1 - y / side) + 0.021 * noise + 0.009 * broad
    press += (0.32 * light - 0.097) * np.exp(-(((lip - 4.7) / 3.6) ** 2))
    press += (0.109 - 0.109 * light) * np.exp(-(((lip - 10.1) / 2.8) ** 2))
    press -= 0.119 * flecks + 0.369 * np.exp(-((lip / 2.9) ** 2))
    return rgba(press[..., None], np.clip(lip + 0.5, 0, 1) * (1 - 0.87 * flecks))


def kitten(side):
    """A tiny wax drawing from memory, like the cars on the lid."""
    w = side * 4
    src = Image.new("RGBA", (w, w), (255, 226, 161, 0))
    pen = ImageDraw.Draw(src)
    rng = np.random.default_rng(61)

    def line(points):
        path = []
        for a, b in zip(points, points[1:]):
            for x, y in np.linspace(
                a, b, max(2, int(np.linalg.norm(np.subtract(a, b)) / 3))
            ):
                path.append(
                    (
                        w * (x + rng.uniform(-0.49, 0.49)) * 0.01,
                        w * (y + rng.uniform(-0.49, 0.49)) * 0.01,
                    )
                )
        pen.line(path, fill=(255, 236, 177, 253), width=w // 32, joint="curve")

    line(
        [
            (19, 53),
            (15, 23),
            (34, 36),
            (43, 33),
            (59, 34),
            (66, 36),
            (82, 19),
            (83, 49),
            (82, 67),
            (73, 78),
            (61, 82),
            (46, 83),
            (31, 78),
            (21, 65),
            (19, 53),
        ]
    )
    for xx in (36, 64):
        line([(xx - 6, 53), (xx, 49), (xx + 4, 53)])
    line([(46, 57), (54, 57), (50, 61), (46, 57)])
    line([(40, 65), (45, 68), (50, 62), (55, 67), (59, 64)])
    for d in (-1, 1):
        for h in (56, 63, 70):
            line([(50 + d * 17, 63 + (h - 63) * 0.45), (50 + d * 45, h)])
    for k in (43, 51, 57):
        line([(k, 36), (k - 1, 42)])
    small = src.resize((side, side), Image.Resampling.LANCZOS)
    return rgba(np.ones((side, side, 3)), np.array(small.getchannel("A")) / 255.0)


def badge(font_path):
    """Stacked, forward-raked club lettering. Two overlapping tiles avoid a join."""
    scale = 3
    w, h = 1008, 504
    art = Image.new("RGBA", (w * scale, h * scale), (*CREAM, 0))
    mask = Image.new("L", art.size)
    pen = ImageDraw.Draw(mask)

    def shape(points, colour):
        xy = [(int(x * scale), int(y * scale)) for x, y in points]
        if colour is None:
            pen.polygon(xy, fill=255)
        else:
            ImageDraw.Draw(art).polygon(xy, fill=colour)

    font = ImageFont.truetype(str(font_path), 292 * scale)

    def word(text, tone, x, y, width, height):
        line = Image.new("L", (1500 * scale, 348 * scale))
        d = ImageDraw.Draw(line)
        u = 34 * scale
        for char in text:
            d.text(
                (u, 36 * scale),
                char,
                font=font,
                anchor="lt",
                fill=255,
                stroke_width=16 * scale,
            )
            u += font.getlength(char) + 22 * scale
        glyphs = line.crop(line.getbbox()).resize(
            (width * scale, height * scale), Image.Resampling.LANCZOS
        )
        ink = glyphs.transform(
            ((width + 79) * scale, height * scale),
            Image.Transform.AFFINE,
            (1, 0.264, -height * scale * 0.264, 0, 1, 0),
            Image.Resampling.BICUBIC,
        )
        art.paste((*tone, 255), (x * scale, y * scale), ink)
        mask.paste(255, (x * scale, y * scale), ink)

    shape([(191, 59), (887, 56), (842, 228), (152, 230)], None)
    shape([(123, 228), (647, 223), (651, 442), (66, 442)], None)
    shape([(655, 295), (910, 306), (881, 390), (632, 378)], None)
    shape([(669, 230), (872, 218), (818, 354), (666, 340)], None)
    word("FLOOR", NAVY, 131, 43, 730, 200)
    word("IT!", RED, 359, 262, 324, 196)
    shape([(607, 396), (714, 396), (710, 408), (603, 408)], CREAM)
    for k in range(3):
        y = 271 + k * 68
        x = 388 - k * 18
        shape([(x - 270, y + 3), (x, y), (x - 12, y + 43), (x - 294, y + 41)], RED)
    for j in range(2):
        for i in range(4):
            if (i + j) % 2 == 0:
                x = 758 + i * 48 - j * 14
                y = 308 + j * 51
                pts = [(x, y), (x + 50, y), (x + 36, y + 52), (x - 14, y + 52)]
                shape(pts, NAVY)
                shape(pts, None)
    # The ivory overprint follows the outside contour of the racing strokes.
    from PIL import ImageFilter

    alpha = mask.resize((w // 2, h // 2), Image.Resampling.BOX)
    alpha = (
        alpha.filter(ImageFilter.MaxFilter(23))
        .filter(ImageFilter.GaussianBlur(0.65))
        .resize((w, h), Image.Resampling.LANCZOS)
    )
    paper = Image.new("RGBA", (w, h), (*CREAM, 255))
    art = art.resize((w, h), Image.Resampling.LANCZOS)
    paper.alpha_composite(art)
    rng = np.random.default_rng(349)
    worn = rng.normal(0.0, 1.0, (h, w)) + np.asarray(
        Image.fromarray(rng.standard_normal((124, 252), dtype=np.float32)).resize(
            (w, h)
        )
    )
    ink = np.asarray(paper.convert("RGB"), np.float32)
    chip = (np.clip(1.4 * (worn - 3.34), 0, 1) * 0.42)[..., None]
    ink = ink * (1.0 - chip) + CREAM * chip + 4.1 * worn[..., None]
    paper = Image.fromarray(np.uint8(np.clip(ink, 0, 255)))
    alpha = Image.fromarray(
        np.maximum(np.asarray(alpha), np.asarray(art.getchannel("A")))
    )
    source = Image.new("RGBA", (1024, 512), (*CREAM, 0))
    paper.putalpha(alpha)
    source.paste(paper, (8, 4))
    for k in range(2):
        tile = source.crop((k * 504 + 4, 0, k * 504 + 516, 512))
        yield rgba(srgb(tile.convert("RGB")), np.asarray(tile.getchannel("A")) / 255.0)


def gauge(font_path):
    """Printed dial from 0 to 160. The needle and number are live."""
    s = 3
    n = 512 * s
    dial = Image.new("RGBA", (n, n), (*NAVY, 0))
    pen = ImageDraw.Draw(dial)
    cx = cy = n / 2
    for r, color in [(252, NAVY), (242, CREAM), (236, NAVY), (229, (255, 232, 185))]:
        pen.ellipse(
            ((256 - r) * s, (256 - r) * s, (256 + r) * s, (256 + r) * s), fill=color
        )
    for i in range(33):
        a = np.deg2rad(144 + i * 252 / 32)
        major = i % 4 == 0

        def at(r):
            return cx + r * s * np.cos(a), cy + r * s * np.sin(a)

        paint = NAVY if i < 26 else RED
        pen.line(
            [at(229), at(196 if major else 212)],
            fill=paint,
            width=(9 if major else 5) * s,
        )
        if major:
            pen.text(
                at(157),
                str(i * 5),
                font=ImageFont.truetype(str(font_path), 34 * s),
                fill=paint,
                anchor="mm",
                stroke_width=2 * s,
            )
    small = dial.resize((512, 512), Image.Resampling.LANCZOS)
    return rgba(srgb(small.convert("RGB")), np.asarray(small.getchannel("A")) / 255.0)
