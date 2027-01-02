"""Opening ruler across the last bend. Geometry also used for clearance checks."""

from play import *
from paths import smooth
from track_stock import ruler
from thrum_pipeline.asset.fabrication.sweep import basis
from deliver import pack
from atelier import *

# One straight moving ruler, with cubic approaches tangent to both the
# ruler and the main lane. Linear blending of two roads can turn the inside
# edge back on itself even with an apparently gentle centreline.
from functools import lru_cache


# One half-station on either side keeps the sampled tangent on the
# ruler at a join. A wider chord cuts the corner on the innermost edge.
AXIS_STEP = 0.025


@lru_cache(maxsize=1)
def chord(w):
    a = w.bridge + 21.0
    b = w.bridge + 86.0
    l = w.point(a, 3.8)
    r = w.point(b, 3.8)
    d0 = (w.point(a + 0.39, 3.8) - w.point(a - 0.39, 3.8)) / 0.78
    d1 = (w.point(b + 0.39, 3.8) - w.point(b - 0.39, 3.8)) / 0.78
    # Measure the route in the room. A straight, hinged middle and two
    # tangent approaches leave a radius a racing tyre can actually hold.
    # Speeds below are derivatives per scoring station, not speed boosts.
    # l, r and both directions come from the same horizontal gate.
    start = np.array([36.0, 1.17, 43.093])
    axis = np.array([-np.cos(-0.057), 0.0, -np.sin(-0.057)])
    stop = start + axis * 12.425
    return (
        a,
        b,
        l,
        r,
        d0 * 10.019,
        d1 * 36.829,
        start,
        stop,
        axis * 7.735,
        axis * 33.164,
    )


def arc(start, end, start_v, end_v, u):
    return (
        start
        + (
            (end - start) * (3.0 - 2.0 * u) * u
            + (start_v * (1.0 - u) - end_v * u) * (1.0 - u)
        )
        * u
    )


def line_at(w, s, x=3.8):
    a, b, l, r, d0, d1, start, stop, enter, leave = chord(w)
    first, last = w.bridge + 32.0, w.bridge + 48.0
    if s < a or s > b:
        point = w.point(s, 3.8)
    elif s < first:
        point = arc(l, start, d0, enter, (s - a) / (first - a))
    elif s > last:
        point = arc(stop, r, leave, d1, (s - last) / (b - last))
    else:
        point = start + (stop - start) * ((s - first) / (last - first))
    if x == 3.8:
        return point
    right = unit(np.cross(line_at(w, s + AXIS_STEP) - line_at(w, s - AXIS_STEP), Y))
    return point + (x - 3.8) * right


def bake(w):
    a, b, *_ = chord(w)
    row = np.linspace(a, b, round((b - a) * 20) + 1)
    center = np.array([line_at(w, s) for s in row])
    tangent = np.array(
        [unit(line_at(w, s + AXIS_STEP) - line_at(w, s - AXIS_STEP)) for s in row]
    )
    right = np.cross(tangent, Y)
    right /= np.linalg.norm(right, axis=1)[:, None]
    for side in (-3.376, 3.376):
        edge = center + right * side
        ratio = (np.gradient(edge, axis=0) * tangent).sum(axis=1) / 0.05
        assert ratio.min() > 0.23, ("ruler edge folds", side, float(ratio.min()))
        print("ruler inside motion", side, round(ratio.min(), 4))
    # Each bumper may skim the same rim from the floor or from the deck.
    # Measure both profiles at the positions used to lay the visible rails.
    # The second set of stations lives in the floor's coordinate frame.
    gates = row[::10]
    inward = np.array([inner(w, s) for s in gates])
    profiles = [inward]
    for line in (inward, np.full_like(inward, 7.176)):
        stations, offsets = [], []
        for s, x in zip(gates, line):
            at = line_at(w, s, x)
            d = s
            for _ in range(12):
                ds = w.point(d + 0.03) - w.point(d - 0.03)
                step = (at - w.point(d)).dot(ds) * 0.06 / ds.dot(ds)
                if abs(step) < 1e-5:
                    break
                d += step
            stations.append(d)
            offsets.append((at - w.point(d)).dot(w.point(d, 1.0) - w.point(d)))
        assert np.min(np.diff(stations)) > 0.09
        profiles.append(np.interp(gates, stations, offsets))
    (HOME / "src/ruler.bin").write_bytes(
        np.column_stack(profiles).astype("<f4").tobytes()
    )
    (HOME / "src/shortcut.bin").write_bytes(
        np.column_stack([center, tangent]).astype("<f4").tobytes()
    )


def inner(w, s):
    # A flared mouth leaves room for a driver on the ordinary inside line.
    # Only veering to the right of that first orange cap selects the deck.
    t = np.clip((s - (w.bridge + 21.0)) / 19.5, 0.0, 1.0)
    return 2.98 + (0.424 - 2.98) * t * t * (3.0 - 2.0 * t)


def board(a, w, begin, end, cover=False):
    s = np.linspace(begin, end, round((end - begin) * 2.0) + 1)
    corners = np.array(
        [
            [line_at(w, j, 7.176 if right else inner(w, j)) + Y * 0.026 for j in s]
            for right in [False, True]
        ]
    )
    low, high = corners
    paint = sw("Painted bevel", 0x034E58, 0.285)
    rim = sw("Measuring edge", 0xFFC72A, 0.4)
    with lays(a, Coating.CUT):
        ribbon(a, ruler(), s, low, high, (5.8, 8.8))
    ribbon(a, paint, s, low - Y * 0.32, high - Y * 0.32, (7.0, 17.0), reverse=True)
    for i, edge in enumerate(corners):
        ribbon(a, paint, s, edge - Y * 0.31, edge, reverse=bool(i))
        a.hose(rim, edge, 0.048, 6)
        from kerbs import guard, SHORTCUT

        guard(a, s, edge, SHORTCUT, homemade=True)
    for j in range(len(s)):
        if j == len(s) - 1:
            break
        u = 0.477 if j % 2 else (0.926 if j % 10 else 1.416)
        q = basis(line_at(w, s[j] + AXIS_STEP) - line_at(w, s[j] - AXIS_STEP))
        with lays(a, Coating.CUT):
            a.box(
                pen, low[j] + q[0] * (0.086 + u * 0.5) + Y * 0.034, (u, 0.038, 0.071), q
            )
        if j % 10 == 0:
            decal(
                a,
                label(str(j // 10 + 1)),
                low[j] + q[0] * 2.05 + Y * 0.061,
                q[0] * 0.822,
                -q[2] * 1.12,
            )
    if cover:
        for j in [5, 12, 19, 26]:
            u = s[j]
            q = basis(line_at(w, u + AXIS_STEP) - line_at(w, u - AXIS_STEP))
            chevron(a, teal, line_at(w, u) + Y * 0.072, -q[2] * 2.0, -q[0] * 3.0)
        a.bar(chrome, low[0], high[0], 0.115, 16)
    else:
        edge = (low + high) * 0.5
        for j in (0.44, 0.59):
            pos = edge[round(j * (len(s) - 1))]
            if pos[1] > 0.6:
                cyl(
                    a,
                    paint,
                    (pos[0], pos[1] * 0.45, pos[2]),
                    0.398,
                    pos[1] * 0.91,
                    Y,
                    9,
                )


def domino():
    a = Assembly("Toppling tile")
    rounded(a, porcelain, (0.0, 1.62, 0.0), (1.63, 3.24, 0.519), 0.143, q=2)
    a.box(pen, (0.0, 1.62, 0.259), (1.524, 0.043, 0.046))
    for x, y in [
        (-0.416, 0.498),
        (0.397, 0.516),
        (-0.391, 1.119),
        (0.396, 1.131),
        (-0.433, 1.942),
        (0.0, 2.452),
        (0.43, 2.973),
    ]:
        cyl(a, pen, (x, y, 0.256), 0.128, 0.036, Z, 10)
    return a


def make():
    w = WAYS[0]
    bake(w)
    a = Course("Stationery cut")
    b = Course("Bridge")
    board(a, w, w.bridge + 21.0, w.bridge + 32.0)
    board(a, w, w.bridge + 48.0, w.bridge + 86.0)
    board(b, w, w.bridge + 32.0, w.bridge + 48.0, True)
    at = line_at(w, w.bridge + 32.0)
    right = basis(line_at(w, w.bridge + 48.0) - at)
    # Convert the middle piece into hinge-local space.
    part0 = Assembly("Hinged ruler")
    part0.join(b, -at @ right.T, right.T)
    a.bake("shortcut", b)
    save(pack(a), "places", "shortcut")
    save(pack(part0), "moving", "bridge")
    save(pack(domino()), "moving", "domino")
    print("pivot", at, right)


if __name__ == "__main__":
    make()
