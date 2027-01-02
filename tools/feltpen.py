"""An original fat-felt-tip hand for car names and headings.

Plot the centre of each stroke on squared paper with cap height ten.
The fibres run along the stroke, so a curved letter has the marks of a pen
turning a corner. Keep numerals unambiguous. Labels below use the print hand.
"""

import numpy as np
from PIL import Image, ImageDraw

# The first number is the width in squares. A is ten, B eleven.
DRAWINGS = (
    "8 0A 40 8A / 16 75",  # A
    "7 1A 10 40 61 62 54 35 15 45 66 78 69 4A 0A",
    "7 72 60 30 11 04 07 29 4A 6A 79",
    "7 10 1A / 00 30 61 73 76 69 4A 0A",
    "6 60 10 0A 6A / 15 55",
    "6 60 10 0A / 15 55",
    "8 72 60 30 11 04 07 29 4A 69 87 85 45",
    "7 10 0A / 70 7A / 05 75",
    "3 00 30 / 20 1A / 0A 3A",
    "6 20 60 / 50 58 49 3A 1A 08",
    "7 10 0A / 70 06 / 34 7A",
    "6 10 0A 6A",
    "9 0A 10 46 80 9A",
    "8 0A 10 7A 80",
    "8 50 30 11 04 07 19 3A 5A 79 86 83 71 50 40",
    "7 0A 10 40 61 73 55 16",
    "8 50 30 11 04 07 19 3A 5A 79 86 83 71 50 40 / 56 8A",
    "7 0A 10 40 61 73 55 15 / 35 7A",
    "7 71 50 20 01 03 14 55 76 78 59 3A 19 09",
    "8 00 80 / 40 3A",
    "7 10 07 19 3A 5A 69 77 70",
    "8 00 3A 4A 80",
    "A 00 2A 54 7A A0",
    "7 00 7A / 70 0A",
    "8 00 45 80 / 45 3A",
    "7 00 70 0A 7A",
    "7 40 20 02 07 19 3A 59 77 73 61 40 30",
    "5 03 30 3A / 0A 5A",
    "7 02 11 30 51 62 64 56 0A 7A",
    "6 00 60 34 56 68 59 3A 09",
    "7 40 07 77 / 60 5A",
    "6 60 10 05 24 44 66 68 49 2A 09",
    "7 60 30 12 06 08 2A 5A 79 77 65 34 05",
    "7 00 70 2A",
    "7 54 66 78 69 4A 2A 09 07 14 43 61 50 20 01 03 15 54",
    "7 5A 73 61 40 20 01 03 15 45 74",
    "2 20 16 / 0A 0.3,9.7",
    "5 07 55",
    "2 20 12",
    "6 01 20 50 62 54 35 26 / 2A 29",
    "3 00 1A 3A",
    "3 00 30 3A",
    "8 04 25 37 81",
    "6 05 65 / 32 38",
    "3 2A 39",
    "3 08 18",
    "3 26 37",
    "3 04 14",
)


def number(n):
    return int(n, 16)


def alphabet(side):
    rng = np.random.default_rng(8149)
    tile = side // 4
    ss = 4
    span = tile * ss
    for layer in range(3):
        data = np.full((side, side, 4), 255, dtype=np.uint8)
        data[:, :, 3] = 0
        for j in range(16):
            parts = DRAWINGS[layer * 16 + j].split(" ", 1)
            width = number(parts[0])
            mask = Image.new("L", (span, span))
            pen = ImageDraw.Draw(mask)

            def point(p):
                return (
                    list(map(float, p.split(",")))
                    if "," in p
                    else [number(v) for v in p]
                )

            for stroke in parts[1].split(" / "):
                pts = np.array([point(p) for p in stroke.split()], float)
                pts += rng.normal(0, 0.096, pts.shape)
                pts[:, 0] += 0.036 * (5 - pts[:, 1])
                pts = (pts - [width / 2, 5]) * span / 14.0 + span * 0.5
                pressure = rng.uniform(0.885, 1.055)
                for a, b in zip(pts, pts[1:]):
                    t = np.linspace(0, 1, int(np.linalg.norm(b - a)) + 2)
                    path = (1 - t[:, None]) * a + t[:, None] * b
                    path += np.sin(t[:, None] * np.pi) * rng.normal(0, 1.14, (1, 2))
                    for f, (x, y) in zip(t, path):
                        r = (
                            (
                                pressure
                                + 0.082 * np.sin(f * 3.1)
                                + rng.uniform(-0.041, 0.041)
                            )
                            * span
                            * 0.0574
                        )
                        pen.ellipse(
                            (x - r, y - r * 0.88, x + r, y + r * 0.88), fill=255
                        )
            ink = np.asarray(mask.resize((tile, tile), Image.Resampling.LANCZOS))
            x = (j % 4) * tile
            y = (j // 4) * tile
            data[y : y + tile, x : x + tile, 3] = ink
        yield data.tobytes()
