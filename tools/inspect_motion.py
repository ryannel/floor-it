"""Convert the real solver's poses to body-local space and sweep assembled tyres.
The extra check catches clashes when a tilted body moves relative to its wheels.
"""

import json, csv, sys
from collections import Counter
import numpy as np
from inspect_toys import (
    HOME,
    rigged,
    geom,
    wheel,
    Mounts,
    Clearance,
    DESIGNS,
    TITLES,
    rot_x,
    rot_y,
    rot_z,
    pi,
)


def audit(k, samples, *, guest=None):
    spec = DESIGNS[k] if guest is None else guest.d
    # The bench also carries engine wells, hinge cheeks and inner liners.
    # Its latched geometry is a superset of the closed race car.
    _, model = rigged(k, detailed=True, model=guest)
    points, faces, keys = geom(model)
    chassis = Clearance(points, faces).tree
    ty, tf, _ = geom(wheel(k) if guest is None else guest.tyre())
    mounts = Mounts(k, guest)
    summary = Counter()
    examples = []
    bad = 0
    worst = 0
    tests = 0
    angles = []
    for row in samples:
        if int(row["car"]) != k:
            continue
        heave, pitch, roll = [row[key] for key in ("ride", "pitch", "roll")]
        body = rot_z(roll) @ rot_x(pitch)
        angles.append([pitch, roll])
        for j in range(4):
            x, r, z = spec.hub(j)
            ry = row["t" + str(j)]
            rx = row["r" + str(j)]
            yaw = rot_y(0.0 if j % 2 else pi) @ rot_x(-rx) @ rot_y(ry)
            spindle = rot_z(row["front" if j < 2 else "rear"])
            height = row["h" + str(j)] - heave
            pivot = np.array([0.0, spec.r, 0.0])
            carrier = (np.array([x, height, z]) - pivot) @ body.T + pivot
            if guest is not None and guest.parallel:
                import rival_links
                links = rival_links.layout(spec, j)
                carrier = spec.hub(j) + links.offset(height, pitch, roll, spec.r)
                spindle = body
            corners = mounts.placed(j, carrier, np.asarray, body.T, spindle)
            offsets = [np.zeros(3)]
            if guest is not None and guest.tandem and j >= 2:
                beam = rot_x(row["beam_" + str(j)]) @ spindle @ body.T
                offsets = [-0.319 * beam[2], 0.319 * beam[2]]
            transformed = ty * spec.tyre_scale(j) @ yaw @ spindle @ body.T + carrier
            for shift in offsets:
                tyre = Clearance(transformed + shift, tf).tree
                overlap = chassis.overlap(tyre)
                strikes = Counter(
                    {name: len(piece.overlap(tyre)) for name, piece in corners.items()}
                )
                tests += 1
                if overlap or +strikes:
                    bad += 1
                    materials = Counter(keys[i] for i, _ in overlap)
                    materials.update(+strikes)
                    summary.update(materials)
                    if len(overlap) + sum(strikes.values()) > worst or len(examples) < 2:
                        worst = max(worst, len(overlap) + sum(strikes.values()))
                        xyz = np.array([points[faces[i]].mean(axis=0) for i, _ in overlap])
                        examples.append(
                            dict(
                                case=int(row["case"]),
                                tick=int(row["tick"]),
                                wheel=j,
                                travel=row["c" + str(j)],
                                pitch=pitch,
                                roll=roll,
                                rack=row["rack"],
                                materials=dict(materials),
                                at=np.median(xyz, axis=0).round(3).tolist()
                                if overlap
                                else None,
                            )
                        )
    data = dict(
        toy=TITLES[k] if guest is None else guest.title,
        poses=tests,
        detailed=True,
        peak_pitch_and_roll=np.max(np.abs(angles), axis=0).tolist(),
        failed=bad,
        materials=dict(summary),
        examples=examples,
    )
    print(
        k,
        bad,
        tests,
        {k: v for k, v in summary.most_common(5)},
        data["peak_pitch_and_roll"],
        flush=True,
    )
    return data


if __name__ == "__main__":
    guests = "--guests" in sys.argv
    if guests:
        sys.argv.remove("--guests")
        from rival_garage import MODELS
    with (
        HOME
        / ("target/bench/guest-travel.csv" if guests else "target/bench/travel.csv")
    ).open() as f:
        samples = [{a: float(b) for a, b in r.items()} for r in csv.DictReader(f)]
    indices = [int(j) for j in sys.argv[1:]]
    checks = [
        audit(k, samples, guest=MODELS[k] if guests else None)
        for k in (indices or (range(len(MODELS)) if guests else range(6)))
    ]
    target = HOME / (
        "target/bench/partial-motion.json"
        if indices
        else "evidence/guest-motion.json"
        if guests
        else "evidence/motion.json"
    )
    target.write_text(json.dumps(checks, indent=2) + "\n")
    if any(c["failed"] for c in checks):
        sys.exit(1)
