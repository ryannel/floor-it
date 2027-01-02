"""Audit what moves, what stays behind and where it is safe to open.

The reference meshes do not participate. Every probe uses the same source
triangles and signed transforms exported to each of the playable rigs.
"""

import argparse
from collections import Counter
import json
from itertools import combinations
from foundry import clear
from inspect_toys import (
    Assembly,
    Clearance,
    DESIGNS,
    DRIVER,
    HOME,
    LIFT,
    NAMES,
    PIVOT,
    TITLES,
    X,
    Y,
    clementine,
    geom,
    np,
    pane,
    popup,
    rot_x,
    rot_y,
    scarlet,
    shop,
    steering,
    suspension,
    wheel,
)
from linkage import describe


class Surface:
    def __init__(self, geometry, points=None):
        p, self.f, self.keys = geometry
        self.v = p if points is None else points
        self.tree = Clearance(self.v, self.f).tree

    def ray(self, at, direction, distance):
        return self.tree.ray_cast(at, direction, distance)[2]


class Swing:
    def __init__(self, part):
        self.leaf = part
        self.h = part.hinge
        a = Assembly(part.key)
        a.join(part)
        a.join(part.inside)
        self.mesh = geom(a)

    def at(self, f):
        return Surface(self.mesh, self.h.apply(self.mesh[0], f))

    def check_mount(self, base):
        """A panel that drifts away can pass every intersection test."""
        if getattr(self.leaf, "ratio", 0):
            return  # Driven shafts are tested with the gear train.
        # Look near the pivot, so a nearby latch or wing cannot stand in
        # for a missing mount. Ball sockets and ladder eyes are larger.
        radius, play = {
            "flag": (0.05, 0.004),
            "aerial": (0.045, 0.003),
            "ladder": (0.06, 0.0015),
        }.get(self.leaf.key, (0.01, 0.001))
        p = self.mesh[0]
        offset = np.cross(p - self.h.pivot, self.h.turns[0].axis)
        bearing = p[np.linalg.norm(offset, axis=1) < radius]
        for phase in (0.0, 0.5, 1.0):
            assert any(
                base.tree.find_nearest(v)[3] <= play
                for v in self.h.apply(bearing, phase)
            ), (self.leaf.key, "detached at pivot", phase)


# Short test segments through the intended void, centred on a real piece of
# bodywork when latched. Coordinates use the car's own frame. Stop short of
# seats, release levers, engine details and the opposite side.
def witness(k, key):
    if key in ["left", "right"]:
        s = -1 if key == "left" else 1
        y, z, inner = {
            0: (0.704, 0.155, 0.551),
            1: (0.628, -0.094, 0.506),
            3: (1.399, 0.04, 0.529),
            4: (0.461, 0.18, 0.52),
        }[k]
        return (s * 0.853, y, z), (-s, 0, 0), 0.853 - inner
    if key == "boot":
        return (0, 0.621, 1.386), (0, 0, -1), 0.213
    if key == "tailgate":
        return (0, 1.486, 1.543), (0, 0, -1), 0.264
    if key.startswith("rear_"):
        return (
            ((-0.179 if key.endswith("left") else 0.179), 0.666, 1.399),
            (0, 0, -1),
            0.241,
        )
    if key == "engine":
        return (0.096, 0.861, 0.961), (0, -1, 0), 0.119
    y, z, h = [
        (1.03, -0.991, 0.17),
        (0.97, -1.136, 0.178),
        (1.004, -0.78, 0.212),
        (1.758, -0.983, 0.192),
        (0.561, -1.022, 0.18),
        (1.306, -0.324, 0.211),
    ][k]
    return (0.053, y, z), (0, -1, 0), h


def gear_train(a, steps, frame):
    # Nine tooth pitches go by per input revolution on this train.
    if not a.drives:
        return 0
    body = a.frame()
    for part in a.leaves.values():
        body.join(part)
        body.join(part.inside)
    base = Surface(geom(body))
    wheels = {key: Swing(part) for key, part in a.drives.items()}
    for t in np.linspace(0, 2 * np.pi / 9, steps):
        fixed = {"case": base}
        for key, d in wheels.items():
            current = d.at(d.leaf.phase(t))
            for name, obj in fixed.items():
                assert not current.tree.overlap(obj.tree), (key, name, t)
            fixed[key] = current
    return steps


def running_gear(k, body):
    d = DESIGNS[k]
    v, f, m = geom(wheel(k))
    coil = geom(suspension(k))
    wheels, springs = [], []
    for j in range(4):
        s = -1 if j % 2 == 0 else 1
        for ride in (-d.drop, 0.0, d.up):
            # The spring cap can emerge through a low lid even when the
            # tyre clears it. Include the strut at both stops and at rest.
            foot = d.hub(j) + Y * ride - s * X * d.pin
            spring = Surface(coil, coil[0] * [1, d.top - foot[1], 1] + foot)
            springs.append((f"spring {j}", spring))
            if k == 4:
                for i, _ in body.tree.overlap(spring.tree):
                    assert body.keys[i] != clementine.name, ("strut through wing", j, ride)
            for rack in [-1.0, 0.0, 1.0] if j < 2 else [0.0]:
                a = np.tan(rack * d.lock)
                angle = np.arctan2(a, 1 + s * d.x * a / (d.b - d.f))
                yaw = rot_y((0 if j % 2 else np.pi) + angle)
                points = v * d.tyre_scale(j) @ yaw + d.hub(j) + Y * ride
                wheels.append((str(j), Surface((points, f, m))))
    return wheels, springs


def check_popups(frame):
    """Look at both lids from above, then at the lenses from in front.

    A second white reflector on the lid, or glass visible through its
    front seam, can clear every collision check while still looking wrong.
    """
    count = 0
    for angle in (0, LIFT):
        car = Assembly("Headlights")
        car.join(frame)
        car.join(popup(), PIVOT, rot_x(angle))
        p, f, materials = geom(car)
        keys = np.asarray(materials)
        a, b, c = p[f].transpose(1, 0, 2)
        normals = np.cross(b - a, c - a)

        def seen(origins, direction):
            # Only the outside of the pressing can hide a lens.
            mask = normals @ direction < -1e-10
            surface = Surface((p, f[mask], keys[mask]))
            for origin in origins:
                hit = surface.ray(origin, direction, 1.52)
                assert hit is not None, ("open lamp well", origin, angle)
                yield surface.keys[hit]

        front = [(s * x, y, -1.65) for s in (-1, 1)
                 for x in np.linspace(.316, .47, 7) for y in np.linspace(.451, .494, 5)]
        expected = clear.name if angle else clementine.name
        assert set(seen(front, (0, 0, 1))) == {expected}, ("lamp face", angle)
        count += len(front)
        if angle:
            continue
        top = [(s * x, .91, z) for s in (-1, 1)
               for x in np.linspace(.281, .5, 13) for z in np.linspace(-1.265, -1.02, 13)]
        assert set(seen(top, (0, -1, 0))) == {clementine.name}, "unpainted lid"
        count += len(top)
        # Sight along the leading edge, including the shallow angle at
        # which the glass used to glint through the shut lid.
        lenses = (keys == clear.name) & (a[:, 1] > .25) & (a[:, 2] < -1.2)
        glass = p[np.unique(f[lenses])]
        assert len(glass)
        for tilt in (.38, .56, .74, .89, 1.02, 1.18):
            direction = np.array([0, -np.sin(tilt), np.cos(tilt)])
            hits = set(seen(glass - 1.42 * direction, direction))
            assert clear.name not in hits, ("exposed stowed lens", tilt)
            count += len(glass)
    return count


def survey(k, count=81, detail=False):
    a = getattr(shop, NAMES[k])().mechanism
    frame = a.frame()
    frame.join(steering(DRIVER[k][-1]), DRIVER[k][:3], rot_x(-0.55))
    for p in a.drives.values():
        frame.join(p)
    base = Surface(geom(frame))
    points = base.v[base.f[np.array(base.keys) == scarlet.name]]
    assert len(points) > 0 and points[:, :, 2].min() > 1.0, (
        k,
        "only rear lenses should light on braking",
    )
    parts = {name: Swing(p) for name, p in a.leaves.items()}
    wheels, springs = running_gear(k, base)
    poses = [("shell", base)] + wheels + springs
    lamp_views = 0
    if k == 4:
        lamp_views = check_popups(frame)
        pop = geom(popup())
        for angle in np.linspace(0, LIFT, 141):
            light = Surface(pop, pop[0] @ rot_x(angle) + PIVOT)
            assert not light.tree.overlap(base.tree), ("stationary lamp contact", angle)
            if angle in (0.0, LIFT) or abs(angle - 0.5 * LIFT) < 1e-6:
                poses.append(("lamp", light))
    errors = Counter()
    example = {}

    def contact(key, phase, mov, name, wall):
        hits = mov.tree.overlap(wall.tree)
        if hits:
            for x, y in hits:
                pair = key, mov.keys[x], name, wall.keys[y]
                errors[pair] += 1
                if pair not in example:
                    example[pair] = (phase, mov.v[mov.f[x]].mean(axis=0).round(3))

    records = []
    # Distinct temporal samples guard against a pin briefly cutting a rail,
    # even when neither endpoint nor the halfway station touches it.
    for key, m in parts.items():
        m.check_mount(base)
        raw = m.mesh[0].astype(float)
        for f in np.linspace(0.0, 1.0, count):
            mov = m.at(float(f))
            pos = m.h.apply(m.h.pivot, f)
            np.testing.assert_allclose(pos, m.h.pivot, atol=1.0e-10)
            recon = (mov.v - m.h.pivot) @ m.h.rotation(f) + m.h.pivot
            np.testing.assert_allclose(recon, raw, atol=1.0e-9)
            for name, wall in poses:
                contact(key, round(float(f), 3), mov, name, wall)
        ray = witness(k, key)
        closed = m.at(0.0).ray(*ray)
        opened = m.at(1.0).ray(*ray)
        backing = base.ray(*ray)
        if closed is None or opened is not None or backing is not None:
            errors[(key, "aperture")] = 1
            example[(key, "aperture")] = (
                closed,
                opened,
                None if backing is None else base.keys[backing],
            )
        glass = m.mesh[2].count(pane.name)
        assert bool(glass) == (key in ("left", "right", "rear_left", "rear_right")), (
            k,
            key,
            glass,
        )
        records.append(
            dict(
                **describe(m.leaf),
                glass_triangles=glass,
                triangles=len(m.mesh[1]),
                witness=ray,
            )
        )
        if detail:
            print(
                TITLES[k],
                key,
                records[-1]["triangles"],
                "faces",
                glass,
                "glass",
                flush=True,
            )
    # A player can stop one door halfway and move another. Test all pairs
    # independently, including simultaneous intermediate poses.
    samples = 13
    matrix = {
        key: [m.at(x) for x in np.linspace(0, 1, samples)] for key, m in parts.items()
    }
    checks = 0
    for left, right in combinations(matrix, 2):
        for i, u in enumerate(matrix[left]):
            for j, v in enumerate(matrix[right]):
                contact(left, (i, j), u, right, v)
                checks += 1
    if errors:
        for key, hits in errors.items():
            print(TITLES[k], key, hits, example[key], flush=True)
    gear = gear_train(a, count, frame)
    print(
        TITLES[k],
        len(records),
        "panels",
        checks,
        "independent poses",
        gear,
        "gear positions",
        sum(errors.values()),
        "faults",
        flush=True,
    )
    return dict(
        name=TITLES[k],
        panels=records,
        drives=[describe(p) for p in a.drives.values()],
        steps=count,
        wheel_poses=len(wheels),
        spring_poses=len(springs),
        pair_checks=checks,
        gear_checks=gear,
        lamp_poses=141 if k == 4 else 0,
        lamp_sightlines=lamp_views,
        faults=sum(errors.values()),
    )


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("toys", type=int, nargs="*")
    arg.add_argument("--steps", type=int, default=81)
    arg.add_argument("--detail", action="store_true")
    args = arg.parse_args()
    report = [survey(k, args.steps, args.detail) for k in args.toys or range(6)]
    assert not sum(c["faults"] for c in report)
    if not args.toys and args.steps == 81:
        (HOME / "evidence/openings.json").write_text(
            json.dumps(report, indent=2) + "\n"
        )
