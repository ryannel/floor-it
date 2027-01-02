"""Try to bypass a stretch of the bedroom using the actual bumper cuts.

Use the shortest flat path on an open floor and compare it with the
shortest one on the tape, including both forks. Ignore steering, grip,
loose objects and reaction time. Each experiment starts and ends at the
same two marks. This optimistic bound on a little car is deliberately
tougher than the driving test in cutlines.rs.
"""

import argparse
from pathlib import Path

import cv2
import numpy as np
from obstacles import FORMAT
from paths import WAYS
from scipy.sparse import diags
from scipy.sparse.csgraph import dijkstra
from shortway import chord, line_at


def plan(edges, *, pitch=3.0, radius=0.638, shapes=(), plot=None):
    w = WAYS[0]
    # Keep every corner of the actual skirting in play, including the
    # outside of the toy chest and the gap under the desk.
    origin = np.array([-82.0, -154.0])
    shape = tuple(np.ceil(np.array([269.0, 349.0]) * pitch).astype(int))

    def grid(p):
        return np.rint((p - origin) * pitch).astype(np.int32)

    def xz(p):
        return np.asarray(p) / pitch + origin

    s = np.arange(0.0, w.length, 0.12)
    centre = w.path.at(s)[:, ::2]
    delta = np.gradient(centre, axis=0)
    r = np.stack([-delta[:, 1], delta[:, 0]], -1)
    r /= np.linalg.norm(r, axis=1)[:, None]

    blocked = np.zeros(shape, np.uint8)
    # Sections intersecting a bumper on the floor, including the book
    # piers but excluding hardware on the upper side of a ramp or ruler.
    section = np.isin(edges["tag"], [4, 5, 9, 10, 14, 15])
    cv2.polylines(blocked, list(grid(edges["points"][section])), False, 1, 1)
    for outline in shapes:
        cv2.fillPoly(blocked, [grid(outline)], 1)
    radius_px = radius * pitch
    u = np.arange(-np.ceil(radius_px), np.ceil(radius_px) + 1)
    stencil = np.hypot(u[None, :], u[:, None]) <= radius_px
    closed = cv2.dilate(blocked, stencil.astype(np.uint8))

    # Include the banked shortcut in the reference line, even with its
    # hinge down. Give the painted edge to the car rather than the centre.
    lane = np.zeros(shape, np.uint8)

    def ribbon(l, r):
        cv2.fillPoly(lane, [grid(np.concatenate((l, r[::-1])))], 1)

    for side in (-1, 1):
        near = centre + r * (w.forks(s) * side)[:, None]
        ribbon(near, near + r * side * 7.33)
    a, b = chord(w)[:2]
    t = np.linspace(a, b, 141)
    ribbon(*[np.array([line_at(w, i, x)[::2] for i in t]) for x in (0.47, 7.23)])
    steps = [
        (i, j) for i in range(-2, 3) for j in range(-2, 3) if i * i + j * j in (1, 2, 5)
    ]

    def solve(wall):
        # Sixteen headings. No stride can clear a blocked cell's halo.
        clear = wall == 0
        clear[:2] = clear[-2:] = False
        clear[:, :2] = clear[:, -2:] = False
        data, offsets = [], []
        for i, j in steps:
            delta = i * shape[1] + j
            if delta < 0:
                continue
            edge = clear.flat[:-delta] & clear.flat[delta:]
            d = edge * np.hypot(i, j)
            data.extend([d, d])
            offsets.extend([-delta, delta])
        return diags(data, offsets, shape=(clear.size, clear.size), format="csr")

    via = solve((lane == 0) | (closed > 0))
    free = solve(closed)
    if plot is not None:
        plot(lane, closed, xz)
    return w, grid, xz, via, free, closed


def routes(edges, spacing=30.0, span=245.0, *, pairs=None, **config):
    w, grid, xz, via, free, closed = plan(edges, **config)
    t = np.arange(0.0, w.length, spacing)
    gates = t[w.forks(t) < 0.08]
    if pairs:
        gates = np.asarray(sorted({d for pair in pairs for d in pair}), float)
    pts = grid(w.path.at(gates)[:, ::2])[:, ::-1]
    if np.any(closed[tuple(pts.T)]):
        raise ValueError(f"obstacle over mark {gates[closed[tuple(pts.T)] > 0]}")

    def trips(graph, i, d, test):
        seed = np.ravel_multi_index(pts[i], closed.shape)
        cost, prev = dijkstra(graph, indices=seed, return_predecessors=True)
        paths = []
        for j in test:
            last = np.ravel_multi_index(pts[j], closed.shape)
            if not np.isfinite(cost[last]):
                raise ValueError(f"unreachable from {d:.1f} to {gates[j]:.1f}")
            ids = [last]
            while ids[-1] != seed:
                ids.append(prev[ids[-1]])
            p = xz(
                np.column_stack(np.unravel_index(ids[::-1], closed.shape))[..., ::-1]
            )
            length = np.linalg.norm(np.diff(p, axis=0), axis=-1).sum()
            paths.append((length, p))
        return paths

    for i, d in enumerate(gates):
        advance = (gates - d) % w.length
        test = np.where((advance >= 40.0) & (advance <= span))[0]
        if pairs:
            test = [j for j in test if (d, gates[j]) in pairs]
        if len(test) == 0:
            continue

        for j, (fair, route), (direct, line) in zip(
            test, trips(via, i, d, test), trips(free, i, d, test)
        ):
            yield d, gates[j], fair, direct, line


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--edges",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "src/bedroom.edges",
    )
    parser.add_argument("--spacing", type=float, default=30.0)
    parser.add_argument("--span", type=float, default=245.0)
    parser.add_argument("--pitch", type=float, default=3.0)
    parser.add_argument("--paths", type=Path)
    opt = parser.parse_args()
    saved = {}
    print("start,end,tape,open,saving")
    for d, e, tape, free, path in routes(
        np.fromfile(opt.edges, FORMAT), opt.spacing, span=opt.span, pitch=opt.pitch
    ):
        saved[f"{int(d)}-{int(e)}"] = path
        print(f"{d:.2f},{e:.2f},{tape:.2f},{free:.2f},{tape - free:.2f}", flush=True)
    if opt.paths is not None:
        np.savez_compressed(opt.paths, **saved)


if __name__ == "__main__":
    run()
