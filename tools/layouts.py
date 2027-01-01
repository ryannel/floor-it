"""Interchangeable sections for running the same race with different breathing room.

All distances in the timing sheet come from spline arc length. The cat, bed,
crossing and finishing straight stay in the same part of the room in all three.
"""

from thrum_pipeline.asset.fabrication.path import Path3
from dataclasses import dataclass

ACTIVE = "saturday"
OPTIONS = ("sprint", "saturday", "sleepover")
LANES = (
    [
        (0, -46),
        (11, -68),
    ],
    [
        (-8, -39),
        (-31, -49),
        (-45, -69),
        (-40, -89),
        (-21, -98),
        (0, -94),
        (15, -81),
    ],
    [
        (-8, -39),
        (-31, -49),
        (-54, -44),
        (-71, -27),
        (-92, -25),
        (-108, -41),
        (-106, -68),
        (-85, -88),
        (-47, -97),
        (-21, -98),
        (0, -94),
        (15, -81),
    ],
)
SCREEN = (
    [
        (146, -65),
        (157, -44),
        (150, -28),
    ],
    [
        (146, -77),
        (167, -95),
        (187, -102),
        (207, -94),
        (216, -74),
        (213, -52),
        (201, -32),
        (181, -24),
        (154, -25),
    ],
    [
        (146, -77),
        (167, -95),
        (187, -102),
        (211, -96),
        (232, -76),
        (258, -72),
        (277, -59),
        (277, -36),
        (258, -22),
        (238, -24),
        (217, -36),
        (198, -33),
        (181, -24),
        (154, -25),
    ],
)
REWIND = (
    [
        (149, 25),
        (156, 43),
    ],
    [
        (150, 21),
        (175, 9),
        (195, 8),
        (213, 23),
        (214, 45),
        (198, 62),
        (180, 65),
        (162, 61),
    ],
    [
        (150, 21),
        (175, 9),
        (195, 8),
        (213, 23),
        (214, 45),
        (198, 62),
        (180, 65),
        (162, 61),
    ],
)


@dataclass
class Layout:
    points: list
    start: int
    end: int
    moon: tuple
    rail: float
    town: tuple
    length: float
    tv: tuple
    rewind: tuple


def make(key):
    i = OPTIONS.index(key)
    pts = [
        (0, 13),
        (0, -18),
        *LANES[i],
        (33, -74),
        (60, -74),
        (98, -74),
        (124, -74),
        *SCREEN[i],
        (128, -23),
        (100, -23),
        (76, -23),
        (61, -14),
        (61, 6),
        (76, 19),
        (99, 21),
        (127, 21),
        *REWIND[i],
        (146, 60),
        (125, 66),
        (93, 61),
        (66, 47),
        (43, 46),
        (17, 53),
        (-1, 37),
    ]
    if key == "saturday":
        # Give both grid slots the same sightline down the cardboard.
        # Keep the original lap length so the bedroom set pieces stay on
        # their marks. The first turn starts after the landing.
        pts[1:5] = [
            (0.0183, 3), (-0.0118, -9), (0.0958, -20), (-0.8351, -28),
            (-9.0997, -40.3345), (-32.6149, -50.275), (-46.0547, -67.9638),
        ]
        pts[-2:] = [
            (14.8605, 52), (0.2381, 37), (-0.2363, 29), (-0.0317, 20),
        ]
    path = Path3([(x, 0, z) for x, z in pts], closed=True)
    station = lambda p: float(path.stations[pts.index(p)])
    moon = round(station((100, -23)) - 43.1, 1)
    town = round(station((125, 66)) - 30.8, 1)
    rail = round(station((99, 21)) + 23.2, 1)
    return Layout(
        pts,
        pts.index((33, -74)),
        pts.index((124, -74)),
        (moon, round(moon + 75.0, 1)),
        rail,
        (town, round(town + 72.0, 1)),
        path.length,
        (station((124, -74)), moon),
        (rail, town),
    )


if __name__ == "__main__":
    from scipy.spatial import cKDTree
    import numpy as np

    for name in OPTIONS:
        d = make(name)
        w = Path3([(x, 0, z) for x, z in d.points], closed=True)
        s = np.linspace(0, w.length, 2001, endpoint=False)
        V = w.direction(s)
        a = w.at(s)
        curv = np.linalg.norm(np.gradient(V, axis=0), axis=1) / (s[1] - s[0])
        idx = cKDTree(a).query_pairs(39.0, output_type="ndarray")
        delta = np.abs(s[idx[:, 1]] - s[idx[:, 0]])
        ii = idx[np.minimum(delta, w.length - delta) > 65]
        dist = np.linalg.norm(a[ii[:, 1]] - a[ii[:, 0]], axis=1)
        print(
            name,
            round(d.length, 1),
            "moon",
            d.moon,
            "rail",
            d.rail,
            "town",
            d.town,
            "peak",
            round(float(curv.max()), 3),
            "at",
            a[curv.argmax()].round(1),
            "apart",
            round(float(dist.min()), 1),
            a[ii[dist.argmin()]].round(1).tolist(),
        )
