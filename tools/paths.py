"""Author landmarks once. The meshes, both chase cameras, hazards and tyres use the same metre tape."""

from workshop import *
from thrum_pipeline.asset.fabrication.path import Path3
from thrum_pipeline.asset.fabrication.sweep import basis
from dataclasses import dataclass
from math import ceil

SAMPLES = 1536
# One tape for the school-project orrery, crossing and block town.
from layouts import ACTIVE, make

PLAN = make(ACTIVE)
MOON, RAIL, TOWN = PLAN.moon, PLAN.rail, PLAN.town
SNOOZE = (123.5, -4.23)
TV = round(sum(PLAN.tv) * 0.5 + 6.0, 1)
REWIND = round(
    sum(PLAN.rewind) * 0.5 - min(15.0, (PLAN.rewind[1] - PLAN.rewind[0]) * 0.08), 1
)

Y = np.array([0.0, 1.0, 0.0])
# Each 2D knot is X,Z. A third entry on a knot is height.
ROOMS = [
    (
        "Pillow Fort",
        PLAN.points,
        PLAN.start,
        PLAN.end,
        5.75,
        0.0,
        4.7,
    ),
    (
        "Breakfast Dash",
        [
            (2, 18),
            (1, -12),
            (11, -36),
            (38, -43),
            (64, -38),
            (86, -52),
            (93, -78),
            (115, -94),
            (148, -95),
            (180, -93),
            (202, -77),
            (206, -43),
            (206, -10),
            (206, 23),
            (190, 46),
            (161, 49),
            (137, 30),
            (109, 27),
            (85, 48),
            (54, 62),
            (25, 57),
            (7, 40),
        ],
        10,
        14,
        0.0,
        4.0,
        5.8,
    ),
    (
        "Dandelion Downs",
        [
            (0, 21),
            (0, -15),
            (6, -49),
            (25, -76),
            (54, -84),
            (83, -69),
            (114, -81),
            (157, -108),
            (184, -105),
            (207, -77),
            (203, -35),
            (181, -16),
            (149, -6),
            (133, 17),
            (151, 40),
            (151, 72),
            (117, 88),
            (77, 83),
            (51, 63),
            (20, 58),
        ],
        2,
        6,
        3.8,
        0.0,
        6.5,
    ),
    (
        "Up & Away",
        [
            (0, 12, 22),
            (0, -23, 30),
            (10, -52, 35),
            (35, -74, 31),
            (70, -73, 25),
            (105, -64, 21),
            (139, -74, 25),
            (155, -51, 31),
            (151, -18, 28),
            (118, 10, 19),
            (105, 35, 17),
            (80, 56, 24),
            (41, 58, 33),
            (10, 46, 26),
        ],
        3,
        6,
        10.0,
        -7.0,
        7.3,
    ),
    (
        "Bubble Rapids",
        [
            (0, 17),
            (2, -19),
            (4, -58),
            (21, -83),
            (43, -75),
            (51, -48),
            (46, -21),
            (61, 4),
            (86, 17),
            (94, 43),
            (90, 72),
            (71, 91),
            (40, 90),
            (27, 66),
            (5, 47),
        ],
        5,
        8,
        0.0,
        0.0,
        4.5,
    ),
]


def smooth(t):
    x = np.clip(t, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def belt(s, begin, end, edge):
    return smooth((s - begin) / edge) * smooth((end - s) / edge)


@dataclass(frozen=True)
class Jump:
    lip: float
    x: float
    width: float
    h: float
    ramp: float = 11.0

    def foot(self):
        return self.lip - self.ramp


class Way:
    def __init__(self, k):
        self.k = k
        self.title, points, start, end, self.left, self.right, self.push = ROOMS[k]
        self.path = Path3(
            [(p[0], p[2] if len(p) > 2 else 0.0, p[1]) for p in points], closed=True
        )
        self.length = self.path.length
        self.start, self.end = self.path.stations[[start, end]]
        self.mid = (self.start + self.end) / 2.0
        self.jumps = [
            [
                Jump(28.0, -1.32, 7.72, 1.72),
                Jump(TV, 2.98, 6.71, 2.417, 14.43),
                Jump(RAIL - 6.64, -3.0, 6.93, 2.69),
                Jump(TOWN[0] + 34.0, 2.83, 6.69, 2.16),
            ],
            [
                Jump(54.0, -2.0, 8.0, 1.97),
                Jump(166.0, 2.5, 7.3, 2.66),
                Jump(self.length - 68.0, -2.0, 7.0, 2.14),
            ],
            [
                Jump(self.end + 48.0, 2.0, 8.4, 2.9),
                Jump(self.end + 176.0, -2.6, 7.24, 2.11),
            ],
            [],
            [Jump(54.0, -2.0, 7.68, 1.93), Jump(self.end + 39.0, 2.2, 6.65, 2.27)],
        ][k]
        self.cat = self.mid + 7.0
        self.bridge = self.length - 97.0

    def forks(self, s):
        return belt(s, self.start, self.end, 24.0) * self.push + (
            6.1 * belt(s, *MOON, 21.0) if self.k == 0 else 0.0
        )

    def heights(self, s):
        bend = belt(s, self.start, self.end, 26.0)
        loft = 3.36 * belt(s, *MOON, 23.5) if self.k == 0 else 0.0
        return bend * self.left + loft, bend * self.right

    def point(self, s, x=0.0, height=0.0):
        s = s % self.length
        left, right = self.heights(s)
        offset = x + self.forks(s) * (-1 if x < 0 else 1)
        return (
            self.path.at(s)
            + self.path.frame(s)[0] * offset
            + Y * (height + (left if x < 0 else right))
        )

    def frame(self, s, x=0.0):
        return basis(self.point(s + 0.14, x) - self.point(s - 0.14, x))

    def turn(self, s):
        f = self.path.direction(np.array([s - 7.0, s + 7.0]))
        return float(np.cross(f[1], f[0])[1]) / 14.0

    def export(self):
        s = np.linspace(0, self.length, SAMPLES, endpoint=False)
        return (
            np.column_stack([self.path.at(s), self.forks(s), *self.heights(s)])
            .astype("<f4")
            .tobytes()
        )


WAYS = [Way(i) for i in range(len(ROOMS))]


def write():
    raw = bytearray()
    dest = "// Generated by tools/paths.py\nuse super::{Track, Jump};\n"
    dest += f"pub const SNOOZE:[f32;2]=[{SNOOZE[0]},{SNOOZE[1]}];\n"
    dest += f"pub const TV:f32={TV};\n"
    dest += f"pub const REWIND:f32={REWIND};\n"
    dest += f"pub const MOON:[f32;2]=[{MOON[0]},{MOON[1]}];\n"
    dest += f"pub const RAIL:f32={RAIL};\n"
    dest += f"pub const TOWN:[f32;2]=[{TOWN[0]},{TOWN[1]}];\n"
    dest += f"pub const SAMPLES: usize = {SAMPLES};\npub const TRACKS:[Track;5]=[\n"
    for w in WAYS:
        raw += w.export()
        print(
            w.title,
            "length, split, cat, shortcut",
            np.round([w.length, w.start, w.end, w.cat, w.bridge], 1),
            "tightest bend",
            round(max(abs(w.turn(float(s))) for s in np.linspace(0, w.length, 180)), 3),
        )
        print("knots", np.round(w.path.stations, 1).tolist())
        dest += f'Track{{id:{w.k}, name:"{w.title}",length:{w.length:.6f},fork:{w.start:.5f},merge:{w.end:.5f},paw:{w.cat:.5f},bridge:{w.bridge:.5f},jumps:&['
        for j in w.jumps:
            dest += f"Jump{{lip:{j.lip:.5f},x:{j.x:.5f},half:{0.5 * j.width:.5f},h:{j.h:.5f},ramp:{j.ramp:.5f}}},"
        dest += "]},\n"
    (HOME / "src/routes.bin").write_bytes(raw)
    (HOME / "src/routes.rs").write_text(dest + "];\n")


if __name__ == "__main__":
    write()
