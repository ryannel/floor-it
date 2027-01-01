"""Recognise both racing HUDs on the Mac and reject title, route and results screens.

The checker runs after the window closes, outside the interval under test.
A pad confirmation by itself is insufficient evidence of movement.
"""

import json
from pathlib import Path
import subprocess as sp
import sys


def on_track(picture):
    from PIL import Image

    # Check the two rank stickers and lap panels in pane-height units. Leave the
    # centre text out of the samples. They change after the start and every lap.
    with Image.open(picture) as src:
        im = src.convert("RGB")
    w, h = im.size
    z = min(1.0, max(0.65, (w / 2) / h * 1000 / 775))

    def hits(i, coords, test):
        values = [
            im.getpixel((round(i * w / 2 + x * h / 1000), round(y * h / 1000)))
            for x, y in coords
        ]
        return sum(test(r, g, b) for r, g, b in values)

    def blue(r, g, b):
        return r < 81 and b > 110 and g > r + 27 and b > g + 27

    def red(r, g, b):
        return r > 115 and g < 95 and r > g + 54 and r > b + 61

    def navy(r, g, b):
        return r < 51 and g < 61 and b < 74 and b >= r

    rank = [(21 + x * z, y) for x in range(17, 114, 6) for y in [33, 36, 81, 84]]
    laps = [
        (32 + (126 + x) * z, y) for x in range(13, 162, 6) for y in [36, 40, 77, 80]
    ]
    result = []
    for i, ink in enumerate((blue, red)):
        a, b = hits(i, rank, ink) / len(rank), hits(i, laps, navy) / len(laps)
        if min(a, b) < 0.70:
            raise ValueError(
                f"{picture.name} lacks P{i + 1} racing HUD ({a:.0%} rank, {b:.0%} lap panel)"
            )
        result.append([round(a, 3), round(b, 3)])
    return result


def confirm(pictures, trace, full=False):
    events = [json.loads(row) for row in trace.read_text().splitlines()]
    impacts = [e for e in events if e.get("rumble", {}).get("strength", 0) > 0.3]
    counts = [sum(r["pad"] == p for r in impacts) for p in (1, 2)]
    if not sum(counts) or (full and min(counts) < 2):
        raise ValueError(
            f"Expected driving feedback after the ready pulses. Got {counts}"
        )
    interpreter = (
        Path(__file__).resolve().parents[2].parent
        / "thrum-studio/world-builder/craft/.venv/bin/python"
    )
    ratings = json.loads(sp.check_output([interpreter, __file__, *pictures]))
    return dict(driving_pulses=counts, hud_coverage=ratings)


if __name__ == "__main__":
    print(json.dumps({Path(p).stem: on_track(Path(p)) for p in sys.argv[1:]}))
