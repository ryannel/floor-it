"""Visible edge hardware. The only hard edges in a car race are on solid objects.

The strip shapes come from the same world positions in the course writer and
the bumper bake. The rest of the scenery is sectioned from the finished GLBs.
"""

import numpy as np
from math import ceil
from paths import MOON, Y
from thrum_pipeline.asset.fabrication.sweep import ribbon

BOARD, LIP, SHORTCUT = 1, 2, 3


def pieces(w):
    # At floor level the tape is just tape. A raised plank has snapped-on rails.
    spans = [(w.start, w.end, 1 if w.k == 1 else -1, 7.79)]
    if w.k == 0:
        spans += [(*MOON, -1, 7.60)]
    for start, end, upper, width in spans:
        n = ceil((end - start) / 0.66)
        ss = np.linspace(start, end, n + 1)
        for side in (-1, 1):
            # Two posts separate where the fork opens. A common nose sits
            # below their front edges, so a car can favour either route.
            for x in [0.174, width - 0.058] if side == upper else [0.174]:
                u = np.minimum(ss - start, end - ss)
                lane = (
                    x * np.clip(u / 3.0, 0.0, 1.0) if x < 1.0 else np.full(len(ss), x)
                )
                edge = np.stack([w.point(s, dx * side) for s, dx in zip(ss, lane)])
                yield BOARD, ss, edge, side * (1 if x < 1.0 else -1)
    for j in w.jumps:
        ss = np.linspace(j.foot(), j.lip, 21)
        h = j.h * ((ss - j.foot()) / j.ramp) ** 1.39
        for sign in (-1, 1):
            edge = np.stack(
                [
                    w.point(s, j.x + j.width * 0.5 * sign, y + 0.021)
                    for s, y in zip(ss, h)
                ]
            )
            yield LIP, ss, edge, -sign


def guard(a, s, edge, kind, homemade=False):
    from house import sw, cream
    from play import foam, amber, teal, pen

    # A folded side wall with a rolled edge. Alternate short lengths of
    # white and vermilion insulation so the inside of a corner reads at speed.
    lamp = sw("Baked enamel", 0xED3D1A, 0.386, 0.092)
    high = 0.434 if kind == LIP else 0.523
    bottom = edge - 0.017 * Y
    if kind == LIP:
        bottom = bottom.copy()
        bottom[:, 1] = 0.003
    top = edge + Y * high
    ribbon(a, teal if kind != LIP else lamp, s, bottom, top)
    ribbon(a, teal if kind != LIP else lamp, s, bottom, top, reverse=True)
    mid = edge + Y * (high * 0.47)
    a.hose(cream if kind != LIP else pen, mid, 0.056, 6)
    r = 0.121 if kind == LIP else 0.145
    if homemade:
        # A bent length of orange slot track or the rolled edge of a ruler.
        # The two bright end caps tell drivers exactly where it starts.
        a.hose(amber if kind == LIP else cream, top, r, 8)
        for i in (0,-1):
            a.ball(amber, top[i], (r*1.41,)*3, 10, 7)
        return
    n = max(1, round((s[-1] - s[0]) / 2.71))
    idx = np.round(np.linspace(0, len(s) - 1, n + 1)).astype(int)
    for j, (i, k) in enumerate(zip(idx, idx[1:])):
        if k <= i:
            continue
        material = foam if j % 2 == 1 else (amber if kind == SHORTCUT else lamp)
        a.hose(material, top[i : k + 1], r, 8)
    for i in [*idx[1:-1:2], 0, len(s) - 1]:
        a.bar(teal if kind != LIP else lamp, edge[i], top[i], 0.088, 8)
        a.ball(
            foam if i not in (0, len(s) - 1) else amber, top[i], (r * 1.14,) * 3, 8, 6
        )


def rails(a, w):
    from paths import TV
    for kind, s, edge, _ in pieces(w):
        if w.k == 0 and kind == LIP and abs(s[-1] - TV) > 0.05:
            # The cardboard flap follows the same edge in box_ramp.ramp.
            continue
        guard(a, s, edge, kind, homemade=w.k==0)
