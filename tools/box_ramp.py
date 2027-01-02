"""An opened packing box, bent into a jump with a stack of comics.

The long flaps form physical edges exactly where the wheel sees a lip.
Leave the fluted core open at both the fold and the cut end.
"""

from functools import lru_cache
from dataclasses import replace
import numpy as np

from atelier import box_paper, indigo, stock
from house import Y, sw, line, part
from storybooks import book
from track_stock import pressed_board
from roadway import lays, Coating
from thrum_pipeline.asset.fabrication.sweep import ribbon

EDGE = sw("Torn liners", 0xECC48F, 0.91)
CORE = sw("Fluting", 0xAC7347, 0.938, two_sided=True)
DARK = sw("Flute shade", 0x552D15, 0.93, two_sided=True)
PRESS = sw("Folded kraft", 0xB28D61, 0.94)


# The top is smooth paper pressed over the corrugation. The torn edges
# have a coarser finish. Avoid a field of highlights on the steep slope.
PAPER = stock(
    "Pressed board",
    "home",
    0,
    0.89,
    0.002,
    gain=(0.782, 0.781, 0.84),
    bump=0.053,
    micro=0.032,
)


@lru_cache(maxsize=1)
def underside():
    return replace(box_paper, rgb=(174, 157, 140))


def cut_edge(a, edge, out, thickness, inside=-Y):
    # Both faces have a liner. The raw waves in the middle catch light
    # looking into the edge even when a racer goes the wrong way.
    n = int(np.sum(np.linalg.norm(np.diff(edge, axis=0), axis=1)) / 0.352)
    t = np.linspace(0, len(edge) - 1, n * 9 + 1)

    def interpolate(q):
        return np.stack([np.interp(t, np.arange(len(q)), v) for v in q.T], -1)

    root = interpolate(edge)
    outward = interpolate(out)
    face = 0.434 * thickness * np.cos(t * 2 * np.pi * n / (len(edge) - 1))
    wave = root + outward * face[:, None]
    a.grid(CORE, np.stack([wave + 0.101 * inside, wave + 0.009 * inside]))
    a.grid(
        DARK,
        np.stack(
            [
                root + 0.14 * inside - 0.526 * thickness * outward,
                root + 0.14 * inside + 0.526 * thickness * outward,
            ]
        ),
    )
    # The two liners follow the edge, never the corrugation. Their
    # silhouette only changes where the board bends.
    for side in (-1, 1):
        p = edge + side * thickness * 0.454 * out
        line(a, EDGE, p, 0.019, 5)


def tape(a, w, j, side, h):
    rng = np.random.default_rng(int(j.lip) * 13 + side)
    for k in (0, 1):
        span = 2.74 if not k else 1.97
        width = rng.uniform(1.09, 1.38)
        x = j.x + side * (j.width * 0.5 - width * 0.5 - 0.26)
        s = j.lip - span - 0.55 if k else j.foot() - 1.6
        angle = side * rng.uniform(-0.183, 0.149)
        v = np.linspace(-0.5, 0.5, 17)
        u = np.linspace(0.0, 1.0, 16)
        p, q = np.meshgrid(v, u)
        d = s + q * span + angle * p
        # The torn patch is pressed firmly down at the seam.
        d[0] += rng.uniform(-0.083, 0.067, len(v))
        d[-1] += rng.uniform(-0.075, 0.079, len(v))
        lanes = x + p * width - angle * q
        wrinkle = np.exp(-(((p + 0.26 + 0.107 * np.sin(q * 7.0 + k)) / 0.063) ** 2))
        y = 0.035 + h(d) + 0.017 * wrinkle
        pos = np.array(
            [
                [w.point(t, l, b) for t, l, b in zip(m, r, e)]
                for m, r, e in zip(d, lanes, y)
            ]
        )
        a.grid(indigo, pos, np.stack([p + 0.5, q], axis=-1))
        if k:
            # One strip wraps the torn top, down the back, and underneath.
            edge = np.stack([w.point(j.lip, lane, j.h + 0.038) for lane in lanes[-1]])
            out = -w.frame(j.lip, j.x)[2]
            curl = np.stack(
                [
                    pos[-1],
                    edge,
                    edge + 0.042 * out - 0.027 * Y,
                    edge + 0.042 * out - 0.219 * Y,
                    edge - 0.241 * Y,
                    edge - 0.334 * out - 0.287 * Y,
                ]
            )
            uv = np.stack(
                np.meshgrid(v + 0.5, [0.0, 0.31, 0.41, 0.69, 0.76, 0.98]), axis=-1
            )
            a.grid(indigo, curl, uv)


def ramp(a, w, j):
    from play import chevron

    s = np.linspace(j.foot(), j.lip, 21)

    def height(t):
        return j.h * np.maximum(0, (t - j.foot()) / j.ramp) ** 1.39

    h = height(s)
    left, right = [
        np.array(
            [w.point(t, j.x + side * j.width * 0.5, y + 0.021) for t, y in zip(s, h)]
        )
        for side in (-1, 1)
    ]
    with lays(a, Coating.RAMP):
        ribbon(
            a, pressed_board(), s, left, right, metres=(j.width * 1.12, j.ramp * 1.11)
        )
        ribbon(
            a,
            underside(),
            s,
            left - 0.209 * Y,
            right - 0.209 * Y,
            metres=(6.0, 6.0),
            reverse=True,
        )
    along = np.array([w.frame(t, j.x)[0] for t in s])
    for side, edge in zip((-1, 1), (left, right)):
        lateral = side * along
        base = edge - Y * 0.221
        top = (
            edge
            + (0.407 + 0.039 * np.sin(s * 3.0 + side) + 0.025 * np.sin(7.0 * s))[
                :, None
            ]
            * Y
        )
        # Thicker at the top. A crushed curve brings the end down to the
        # floor. Cars can still brush it on the way on and carry their speed.
        top[0] = edge[0] + Y * 0.242
        for sign in (-1, 1):
            ribbon(
                a,
                box_paper,
                s,
                base + sign * 0.079 * lateral,
                top + sign * 0.084 * lateral,
                metres=(2.65, 7.64),
                reverse=sign * side > 0,
            )
        line(a, PRESS, edge - 0.09 * lateral + Y * 0.018, 0.034, 6)
        cut_edge(a, top, lateral, 0.18)
        for i in [0, -1]:
            a.bar(EDGE, base[i], top[i], 0.091, 9)
        tape(a, w, j, side, height)
    edge = np.linspace(left[-1], right[-1], int(j.width * 11) + 1)
    cut_edge(
        a,
        edge - Y * 0.107,
        np.broadcast_to(Y, edge.shape),
        0.208,
        w.frame(j.lip, j.x)[2],
    )
    toe = j.lip - 0.973
    b = w.frame(toe, j.x)
    base = w.point(toe, j.x)
    level = (height(toe - 1.11) - 0.157) * 0.5
    for i in (0, 1):
        part(
            a,
            book,
            base,
            b,
            Y * ((i + 0.5) * level),
            (j.width - 0.195, level, 2.218),
            i,
            0.027 * i,
        )
    for t in (j.lip - 4.95, j.lip - 3.114):
        slope = j.h / j.ramp * 1.39 * ((t - j.foot()) / j.ramp) ** 0.39
        b = w.frame(t, j.x)
        chevron(
            a,
            indigo,
            w.point(t, j.x, height(t) + 0.051),
            (-b[2] + Y * slope) * 1.62,
            -b[0] * 3.67,
        )
