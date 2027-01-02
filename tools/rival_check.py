"""Check the guests against the source gauges, their moving parts and solver."""

from rival_garage import MODELS
from check_openings import Surface, Swing
from inspect_toys import *
from linkage import describe
from itertools import combinations
import argparse


def swing_test(m, strict):
    a = m.casting()
    fixed = a.frame()
    fixed.join(steering(m.driver[-1]), m.driver[:3], rot_x(-0.55))
    base = Surface(geom(fixed))
    parts = {part.key: Swing(part) for part in a.joints()}
    failures = Counter()
    examples = {}
    n = 0

    def contact(key, phase, mov, name, wall):
        nonlocal n
        n += 1
        for x, y in mov.tree.overlap(wall.tree):
            pair = " / ".join((key, mov.keys[x], name, wall.keys[y]))
            failures[pair] += 1
            if pair not in examples:
                q = mov.v[mov.f[x]].mean(axis=0)
                examples[pair] = [float("%.3f" % v) for v in [phase, *q]]

    wheels = []
    d = m.d
    raw = geom(m.tyre())
    for i in range(4):
        for t in [-d.drop, 0.0, d.up] if strict else [d.up]:
            for lock in [-1, 0, 1] if i < 2 or m.skate else [0]:
                v = d.hub(i)
                angle=m.track(i,lock)
                p = (
                    raw[0] * d.tyre_scale(i) @ rot_y(angle + (pi if i % 2 == 0 else 0))
                    + v
                    + Y * t
                )
                if i>=2 and m.tandem:
                    for theta in [-.232,0,.232]:
                        for step in [-.319,.319]:
                            wheels.append((str(i),Surface(raw,p+Z@rot_x(theta)*step)))
                else:
                    wheels.append((str(i), Surface(raw, p)))
    for key, part in parts.items():
        part.check_mount(base)
        for phase in np.linspace(0, 1, 81 if strict else 15):
            active = part.at(phase)
            contact(key, phase, active, "shell", base)
            for name, w in wheels:
                contact(key, phase, active, "wheel " + name, w)
    phases = np.linspace(0, 1, 13 if strict else 4)
    for (key, p), (other, q) in combinations(parts.items(), 2):
        obstacle = [q.at(t) for t in phases]
        for t in phases:
            active = p.at(t)
            for s in obstacle:
                contact(key, t, active, other, s)
    return dict(
        pairs=n,
        panels=[describe(p) for p in a.joints()],
        intersections=sum(failures.values()),
        by_material=dict(failures),
        examples=examples,
    )


def check(k, strict=False, shape=True):
    m = MODELS[k]
    q, r = rigged(k, model=m, detailed=True)
    stats = dict(
        name=m.title,
        reference_triangles=gauge(k + 6).meta["triangles"],
        articulated=triangle_count(q),
        road=triangle_count(rigged(k, model=m)[0]),
    )
    print(m.key, stats["road"], stats["articulated"], flush=True)
    wheelcheck = clearance(k, r, strict, model=m)
    print(
        "wheel",
        wheelcheck["poses"],
        wheelcheck["by_material"],
        np.array(wheelcheck["examples"][:1], dtype=object).tolist(),
        flush=True,
    )
    panels = swing_test(m, strict)
    print(
        "joints",
        panels["pairs"],
        panels["intersections"],
        dict(list(panels["examples"].items())[:12]),
        flush=True,
    )
    scores = {}
    if shape:
        scores = compare_shape(k + 6, q)
        print("silhouette", [round(s["iou"], 4) for s in scores.values()], flush=True)
    return dict(**stats, shape=scores, clearance=wheelcheck, mechanism=panels)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("models", type=int, nargs="*")
    p.add_argument("--strict", action="store_true")
    p.add_argument("--skip-shape", action="store_true")
    args = p.parse_args()
    data = [
        check(k, args.strict, not args.skip_shape) for k in (args.models or range(len(MODELS)))
    ]
    complete = args.strict and not (args.models or args.skip_shape)
    file = HOME / (
        "evidence/guest-inspection.json"
        if complete
        else f"target/bench/guest-{data[0]['name']}.json"
    )
    file.write_text(json.dumps(data, indent=2) + "\n")
    if args.strict:
        for report in data:
            assert (
                report["clearance"]["intersections"] == 0
                and report["mechanism"]["intersections"] == 0
            ), report["name"]
