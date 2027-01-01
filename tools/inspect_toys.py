"""Offline proof of shape, pivots, budgets and mechanical clearance."""

from bench import Gauge, silhouette_scores
from thrum_pipeline.asset.fabrication.clearance import Clearance
import castings as shop
from castings import *
import json, sys
from itertools import product
from collections import Counter
from scipy.spatial.transform import Rotation


def geom(a):
    verts = []
    indices = []
    ids = []
    offset = 0
    for m, (v, n, t, f) in a.batches():
        verts.append(v)
        indices.append(f + offset)
        ids.extend([m.name] * len(f))
        offset += len(v)
    return np.vstack(verts), np.vstack(indices), ids


def triangle_count(a):
    return sum(len(g[-1]) for m, g in a.batches())


def rigged(k, *, detailed=False, model=None):
    if model is not None:
        mechanism = model.casting()
        body = mechanism.sample(details=False)
        # Unlike the enclosed gearbox, an exposed winding key is present at race detail.
        for drive in mechanism.drives.values():
            body.join(drive)
        body.mechanism = mechanism
        title = model.title
        driver = model.driver
        d = model.d
        tyre, coil, bearing, link = model.rolling_gear()
    else:
        body = getattr(shop, NAMES[k])()
        title = TITLES[k]
        driver = DRIVER[k]
        d = DESIGNS[k]
        tyre, coil, bearing, link = wheel(k), suspension(k), hub(k), arm(k)
    static = Assembly(title)
    static.join(body.mechanism.sample() if detailed else body)
    static.mechanism = body.mechanism
    rim = steering(driver[-1])
    static.join(rim, driver[:3], rot_x(-0.55))
    if k == 4 and model is None:
        static.join(popup(), PIVOT)
    assembly = Assembly(title + " rigged")
    assembly.join(static)
    inner = 0.083 if k in (2, 3, 5) else 0.123
    span = d.x - d.pin + 0.017 - inner
    for j in range(4):
        pos = d.hub(j)
        b = rot_y(0.0 if j % 2 else pi)
        if j>=2 and model is not None and model.tandem:
            assembly.join(model.rocker(),pos,b)
            for offset in (-.319,.319):
                assembly.join(tyre,pos+offset*Z,np.diag(d.tyre_scale(j)) @ b)
        else:
            assembly.join(tyre, pos, np.diag(d.tyre_scale(j)) @ b)
        if model is not None and k==8 and j>=2:
            assembly.join(model.whitewall(),pos,np.diag(d.tyre_scale(j))@b)
        if model is not None and model.parallel:
            import rival_links
            pieces={"coil":coil,"hub":bearing,"arm":link,**rival_links.parts(d)}
            for key,(p,mat) in rival_links.mechanism(d,j,np.zeros(3)).items():
                assembly.join(pieces[key],p,mat)
            continue
        assembly.join(bearing, pos, b)
        assembly.join(
            coil,
            pos - X @ b * d.pin,
            np.diag([1, d.top - d.radius(j), 1.0]) @ b,
        )
        assembly.join(link, pos + X @ b * (inner - d.x), np.diag([span, 1.0, 1.0]) @ b)
    return assembly, static


def compare_shape(k, assembly):
    v, f, _ = geom(assembly)
    new = Gauge(v, f)
    ref = gauge(k)
    x = np.arange(0.0, 1.24, 0.01)
    y = 0.0005 + np.arange(0.0, 2.6, 0.01)
    z = np.arange(0.0, 3.2, 0.01) - 1.6
    plan = {
        "side": new.symmetrical_width(y[:, None], z),
        "roof": new.face(1, z, x[:, None]),
        "nose": new.face(2, x, y[:, None], positive=False),
        "tail": new.face(2, x, y[:, None]),
    }
    return {
        name: silhouette_scores(ref.tables[name][::2, ::2][: len(m), : m.shape[1]], m)
        for name, m in plan.items()
    }


class Mounts:
    """Three moving parts tested against the tyre, including its recessed back.
    End points follow the transforms in the game and exported articulated rig."""

    def __init__(self, k, model=None):
        self.k = k
        self.spec = DESIGNS[k] if model is None else model.d
        self.rc=None
        if model is not None and model.parallel:
            import rival_links
            _,coil,bearing,link=model.rolling_gear()
            self.rc={key:geom(val) for key,val in {
                "coil":coil,"hub":bearing,"arm":link,**rival_links.parts(model.d)}.items()}
            return
        self.upper = geom(suspension(k, design=self.spec))
        self.lower = geom(arm(k, design=self.spec))
        self.carrier = geom(hub(k, design=self.spec))

    def placed(self, j, centre, to_static, turn, spindle=None):
        # Centre is the live hub. to_static maps any point fixed in the chassis
        # to this test frame. turn maps the axes of a level axle to that frame.
        d = self.spec
        side = -1 if j % 2 == 0 else 1
        x, r, z = d.hub(j)
        handed = rot_y(0.0 if side == 1 else pi) @ (
            turn if spindle is None else spindle @ turn
        )
        if self.rc is not None:
            import rival_links
            poses=rival_links.mechanism(d,j,centre-d.hub(j))
            return {key:Clearance(self.rc[key][0]@q+p,self.rc[key][1]).tree for key,(p,q) in poses.items()}
        bottom = centre - handed[0] * d.pin
        top = to_static([x - side * d.pin, d.top, z])
        inner = 0.083 if self.k in (2, 3, 5) else 0.123
        start = to_static([side * inner, r, z])
        end = bottom + handed[0] * 0.017

        def piece(g, p, q):
            xyz, faces, _ = g
            return Clearance(xyz @ q + p, faces).tree

        def bar(g, p, t, axis, rest):
            gap = t - p
            length = np.linalg.norm(gap)
            old = rest[axis]
            goal = gap / length
            arc = (
                Rotation.from_quat(np.r_[np.cross(old, goal), 1 + np.dot(old, goal)])
                .as_matrix()
                .T
            )
            scale = np.ones(3)
            scale[axis] = length
            return piece(g, p, np.diag(scale) @ rest @ arc)

        return {
            "coilover": bar(self.upper, bottom, top, 1, turn),
            "lower link": bar(self.lower, start, end, 0, handed),
            "bearing": piece(self.carrier, centre, handed),
        }


def clearance(k, static, strict=False, *, model=None):
    d = DESIGNS[k] if model is None else model.d
    points, f, keys = geom(static)
    environment = Clearance(points, f).tree
    ty, tf, _ = geom(wheel(k) if model is None else model.tyre())
    summary = Counter()
    lamp_hits = []
    mounts = Mounts(k, model)
    if k == 4 and model is None:
        raw = getattr(shop, NAMES[k])()
        rv, rf, rm = geom(raw)
        shell = Clearance(rv, rf).tree
        vp, fp, _ = geom(popup())
        for angle in np.linspace(0, LIFT, 100 if strict else 13):
            led = Clearance(vp @ rot_x(angle) + PIVOT, fp).tree
            hits = shell.overlap(led)
            lamp_hits.append(len(hits))
    collisions = []
    test_count = 0
    for j in range(4):
        position = d.hub(j)
        side = 1 if j % 2 else -1
        for travel, rack in product(
            np.linspace(-d.drop, d.up, 5).tolist() + [0.0],
            np.linspace(-1.0, 1.0, 7) if j < 2 or model is not None and model.skate else [0.0],
        ):
            turn = np.tan(rack * d.steer)
            angle = np.arctan2(turn, 1 + side * d.x * turn / (d.b - d.f))
            if model is not None:
                angle=model.track(j,rack)
            orient = rot_y((0 if j % 2 else pi) + angle)
            centre = position + Y * travel
            if model is not None and model.parallel:
                import rival_links
                links=rival_links.layout(d,j)
                centre=position+links.offset(position[1]+travel,.0,.0,d.r)
            mechanism = mounts.placed(j, centre, np.asarray, np.eye(3))
            # Include every distinct angular phase of both the polygonal tyre
            # and the raised tread blocks. Test both sides at every travel limit.
            samples = (
                (12 if k == 3 else 16 if model is not None and k in (0,7) else 4)
                if strict
                else 1
            )
            phases = np.linspace(
                0,
                (pi if k == 3 or (model is not None and k in (0,7)) else pi / 12),
                samples,
                endpoint=False,
            )
            hits = []
            for phase in phases:
                cur = ty * d.tyre_scale(j) @ rot_x(phase) @ orient + centre
                offsets=[np.zeros(3)]
                if model is not None and model.tandem and j>=2:
                    offsets=[Z@rot_x(a)*z for a in [-.232,.0,.232] for z in [-.319,.319]]
                for offset in offsets:
                    moving = Clearance(cur+offset, tf).tree
                    hits.extend(environment.overlap(moving))
                    for name, piece in mechanism.items():
                        summary[name] += len(piece.overlap(moving))
                    test_count += 1
            if hits:
                materials = Counter(keys[i] for i, m in hits)
                summary.update(materials)
                if len(collisions) < 3:
                    xyz = np.array([points[f[i]].mean(axis=0) for i, m in hits])
                    collisions.append(
                        [
                            j,
                            round(travel, 3),
                            round(float(rack), 2),
                            dict(materials),
                            np.median(xyz, axis=0).round(3).tolist(),
                        ]
                    )
    return dict(
        poses=test_count,
        intersections=sum(summary.values()),
        by_material=dict(+summary),
        examples=collisions,
        popup_overlaps=lamp_hits,
    )


def cabin_clearance(k):
    # Independent witness points in the ten finished seats, in assembly units.
    # A closed patch across the window sills used to hide the dashboard and
    # upholstery. Cast from below the roof to the cushion, clear of the wheel.
    w, h, b, size = [
        (0.618, 0.946 - 0.241, 0.182, 0.932),
        (0.575, 0.858 - 0.219, 0.097, 0.867),
        (0, 0.526, 0.651, 1.323),
        (0.567, 1.595 - 0.156, 0.047, 0.711),
        (0.49, 0.622 - 0.162, 0.388, 0.674),
        (0, 0.887, 0.728, 0.916),
    ][k]
    v, f, m = geom(getattr(shop, NAMES[k])())
    tree = Clearance(v, f).tree
    samples = 0
    for side in (-1, 1) if w else (0,):
        for u, back in product((-0.11, 0.0, 0.11), (-0.151, -0.189, -0.232)):
            p = (side * w * 0.455 + size * u, h + 0.283, b + size * back)
            hit, _, idx, _ = tree.ray_cast(p, (0, -1.0, 0.0))
            if (
                hit is None
                or m[idx] != leather.name
                or abs(hit.y - (h + 0.0575 * size)) > 0.001
            ):
                raise ValueError(
                    f"{TITLES[k]} seat obstructed at {p} by {m[idx] if idx is not None else 'empty space'}"
                )
            samples += 1
    # Steering may meet only its own column. Check a full sweep including the
    # rotating spokes, not merely a clearance radius around the wheel centre.
    x, y, z, r = DRIVER[k]
    from handwheel import handwheel

    rolls = np.linspace(-1.83, 1.83, 37)
    for wheel, scale in ((steering(r), 1.0), (handwheel(), r)):
        p, q, _ = geom(wheel)
        for roll in rolls:
            wheel_tree = Clearance(
                (p * scale) @ rot_z(roll) @ rot_x(-0.55) + [x, y, z], q
            ).tree
            hits = tree.overlap(wheel_tree)
            if not hits or any(m[i] != gun.name for i, j in hits):
                raise ValueError(
                    f"{TITLES[k]} column clearance for {wheel.name} at {roll}: {set(m[i] for i, j in hits)}"
                )
    return dict(
        bucket_rays=samples,
        wheel_angles=len(rolls),
        detail_angles=len(rolls),
        detail_triangles=triangle_count(handwheel()),
    )


@memo(None)
def tray_walls(dense):
    # Both cardboard meshes are generated by the same recipe. Only Blender
    # has the dense corrugation. Ignore contact with the flat horizontal base.
    from cardstock import box

    tray = Assembly("insert")
    box(tray, dense)
    points, faces, _ = geom(tray)
    mask = points[faces, 1].max(axis=1) > 0.05
    return Clearance(points, faces[mask]).tree


def packing(k, full):
    """Test the actual rotated display pose and sweep the live picker's front wheels."""
    x, z, yaw, size = tray_pose(k)
    d = DESIGNS[k]

    def fitted(points):
        return points @ rot_y(yaw) * size + np.array([x, 0.0, z])

    v, f, _ = geom(full)
    p = fitted(v)
    # The game poses the root slightly above the insert. It raises the body
    # another 0.009 at the top of the selection pulse.
    overlap = []
    for dense, height in ((True, 0.0), (False, 0.006), (False, 0.006 + 0.009 * size)):
        pose = Clearance(p + Y * height, f).tree
        overlap.append(len(pose.overlap(tray_walls(dense))))
    ty, tf, _ = geom(wheel(k) if model is None else model.tyre())
    sweep = []
    for j in range(2):
        for rack in np.linspace(-0.541, 0.541, 9):
            turn = np.tan(rack * d.steer)
            side = 1 if j else -1
            angle = np.arctan2(turn, 1 + side * d.x * turn / (d.b - d.f))
            wheel_pose = ty * d.tyre_scale(j) @ rot_y((0 if j else pi) + angle) + d.hub(
                j
            )
            mtree = Clearance(fitted(wheel_pose) + Y * 0.006, tf).tree
            sweep.append(len(mtree.overlap(tray_walls(False))))
    if any(overlap + sweep):
        raise ValueError(
            f"{TITLES[k]} hits a cardboard wall: static {overlap}, steering {sweep}"
        )
    return dict(
        display_poses=len(overlap),
        steer_poses=len(sweep),
        intersections=sum(overlap + sweep),
    )


def inspect(k, verify=True):
    full, static = rigged(k)
    stats = dict(
        name=TITLES[k],
        reference=gauge(k).meta["triangles"],
        triangles=triangle_count(full),
        static=triangle_count(static),
        articulated=triangle_count(full)
        - triangle_count(static.mechanism.sample(details=False))
        + triangle_count(static.mechanism.sample()),
        tyre=triangle_count(wheel(k)),
        suspension=triangle_count(suspension(k)),
    )
    if verify:
        stats.update(
            views=compare_shape(k, full),
            cabin=cabin_clearance(k),
            packing=packing(k, full),
            clearance=clearance(k, static, "--full" in sys.argv),
        )
    print(
        "%-19s %6d    %5d" % (stats["name"], stats["reference"], stats["triangles"]),
        " ".join(f"{p}={v['iou']:.3f}" for p, v in stats.get("views", {}).items()),
        stats.get("clearance", {}).get("by_material", ""),
        flush=True,
    )
    return stats


if __name__ == "__main__":
    args = [i for i in sys.argv[1:] if i.isnumeric()]
    data = [
        inspect(k, "--counts" not in sys.argv)
        for k in (map(int, args) if args else range(6))
    ]
    if "--counts" not in sys.argv:
        dest = HOME / (
            "target/bench/partial.json" if args else "evidence/toy-inspection.json"
        )
        dest.write_text(json.dumps(data, indent=2) + "\n")
        if any(
            s["triangles"] > 20_000
            or s["clearance"]["intersections"]
            or any(s["clearance"]["popup_overlaps"])
            for s in data
        ):
            sys.exit(1)
