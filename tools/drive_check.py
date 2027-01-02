"""Recognise the racing HUDs on the Mac and reject title, route and results screens.

The checker runs after the window closes, outside the interval under test.
A pad confirmation by itself is insufficient evidence of movement.
"""

import json
import subprocess as sp
import sys
from pathlib import Path


def on_track(picture, *, solo=False):
    from PIL import Image

    # Sample the round racing numbers and lap lettering relative to the
    # height of each real pane, at the same scale as display::race_hud.
    with Image.open(picture) as src:
        im = src.convert("RGB")
    w, h = im.size
    z = min(1.0, max(0.65, (w if solo else w / 2) / h * 1000 / 775))

    def hits(i, coords, test):
        values = [
            im.getpixel((round(i * w / 2 + x * h / 1000), round(y * h / 1000)))
            for x, y in coords
        ]
        return sum(test(r, g, b) for r, g, b in values)

    def blue(r, g, b):
        return r < 74 and 42 < b < 146 and g > r + 7 and b > g + 16

    def red(r, g, b):
        return r > 115 and g < 95 and r > g + 54 and r > b + 61

    def paper(r, g, b):
        return r > 184 and g > 162 and b > 119 and r > g + 6 and g > b + 13

    def text(r, g, b):
        return r < 142 and g < 140 and b < 136

    # Stay a few texels inside both rims and avoid the suffix on 2nd.
    rank = [
        (22 + z * (41 + x), 17 + z * (43 + y))
        for x in range(-27, 28, 2)
        for y in range(-35, 36, 2)
        if 23 <= abs(y) and 25**2 <= x * x + y * y <= 35**2
    ]
    laps = [
        (22 + z * x, 17 + z * y) for x in range(97, 219, 3) for y in (22, 24, 61, 63)
    ]
    label = [
        (22 + z * x, 17 + z * y) for x in range(96, 219, 2) for y in range(31, 56, 2)
    ]
    result = []
    for i, ink in enumerate((blue,) if solo else (blue, red)):
        a = hits(i, rank, ink) / len(rank)
        b = hits(i, laps, paper) / len(laps)
        c = hits(i, label, text) / len(label)
        if min(a, b) < 0.70 or not 0.06 < c < 0.5:
            raise ValueError(
                f"{picture.name} lacks P{i + 1} racing HUD "
                f"({a:.0%} rank, {b:.0%} enamel, {c:.0%} lap ink)"
            )
        result.append([round(a, 3), round(b, 3)])
    return result


def confirm(pictures, trace, full=False, *, solo=False):
    events = [json.loads(row) for row in trace.read_text().splitlines()]
    impacts = [e for e in events if e.get("rumble", {}).get("strength", 0) > 0.3]
    counts = [sum(r["pad"] == p for r in impacts) for p in ((1,) if solo else (1, 2))]
    if not sum(counts) or (full and min(counts) < 2):
        raise ValueError(
            f"Expected driving feedback after the ready pulses. Got {counts}"
        )
    interpreter = (
        Path(__file__).resolve().parents[2].parent
        / "thrum-studio/world-builder/craft/.venv/bin/python"
    )
    mode = ["--solo"] if solo else []
    ratings = json.loads(sp.check_output([interpreter, __file__, *mode, *pictures]))
    return {"driving_pulses": counts, "hud_coverage": ratings}


if __name__ == "__main__":
    solo = sys.argv[1:2] == ["--solo"]
    paths = sys.argv[2:] if solo else sys.argv[1:]
    print(json.dumps({Path(p).stem: on_track(Path(p), solo=solo) for p in paths}))
