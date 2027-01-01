"""Self-contained preview meshes with shared wheel instances and a four-second road test."""

import csv
from scipy.spatial.transform import Rotation as R
from thrum_pipeline.asset.fabrication.rig import Rig
from deliver import *


def quat(axis, angle):
    return R.from_euler(axis, np.asarray(angle)[..., None])


def assemble(k, *, model=None):
    spec = DESIGNS[k] if model is None else model.d
    title = TITLES[k] if model is None else model.title
    key_name = NAMES[k] if model is None else model.key
    items, glass = (
        parts(k, articulated=True) if model is None else model.parts(articulated=True)
    )
    group = {tag: pack(value) for tag, value in items.items()}
    rig = Rig(title)
    with (
        HOME / "target/bench" / f"roll-{k if model is None else key_name}.csv"
    ).open() as file:
        records = list(csv.DictReader(file))
    data = {
        name: np.asarray([float(row[name]) for row in records]) for name in records[0]
    }
    t = (data["frame"] - 1.0) / 24.0
    z = t * 0.0

    def key(name, m=None, parent=0, pos=None, q=None, scale=None):
        poses = {}
        anim = []
        for path, raw in [
            ("translation", pos),
            ("rotation", q.as_quat() if q is not None else None),
            ("scale", scale),
        ]:
            if raw is None:
                continue
            val = np.asarray(raw)
            if val.ndim == 1:
                poses[path] = val
            else:
                poses[path] = val[0]
                if not np.allclose(val, val[0], rtol=0.0, atol=0.000001):
                    anim.append((path, val))
        index = rig.node(
            name, group[m] if m is not None else None, parent=parent, **poses
        )
        for path, v in anim:
            rig.channel("Rolling road", index, path, t, v)
        return index

    ride = data["ride"]
    pitch = data["pitch"]
    roll = data["roll"]
    rack = data["rack"]
    bodyq = quat("x", pitch) * quat("z", roll)
    pivot = Y * spec.r
    bodyp = np.c_[z, ride, z] + pivot - bodyq.apply(pivot)
    body = key("Sprung chassis", key_name, pos=bodyp, q=bodyq)
    if glass.parts:
        glass.parts[replace(purple_glass,opacity=.418) if key_name=="static" else replace(pane, opacity=0.287)] = glass.parts.pop(pane)
        group["glass"] = glass
        key("Windows", "glass", body)

    # The independent panel clip has neutral boundaries and a long open hold.
    # JOINT nodes are ordinary glTF TRS transforms with no scripting required.
    from linkage import opening, describe

    mechanism = items[key_name].mechanism
    joints = []
    for part in mechanism.joints():
        leaf = part.local()
        panes = split(leaf, pane, part.name + " glass")
        group[part.key] = pack(leaf)
        pivot = part.hinge.pivot
        ratio = getattr(part, "ratio", 0.0)
        if ratio:
            base = part.hinge.turns[0]
            angles = data["distance"] * ratio / spec.r
            current = key(
                part.name,
                part.key,
                body,
                pos=pivot,
                q=R.from_rotvec(angles[:, None] * base.axis),
            )
            # The return stroke travels in reverse to preserve the tooth phase
            # and reset the independently playable clip without a jump.
            angles = 2.7 * (1.0 - np.cos(t * np.pi * 0.5)) * ratio
            rig.channel(
                "Open panels",
                current,
                "rotation",
                t,
                R.from_rotvec(angles[:, None] * base.axis).as_quat(),
            )
        else:
            current = key(part.name, part.key, body, pos=pivot)
            rot = R.from_matrix(
                np.array([part.hinge.rotation(opening(float(x))) for x in t])
            )
            rig.channel("Open panels", current, "rotation", t, rot.as_quat())
        if panes.parts:
            panes.parts[replace(purple_glass,opacity=.418) if key_name=="static" else replace(pane, opacity=0.287)] = panes.parts.pop(pane)
            group[part.key + "_glass"] = panes
            key(part.name + " glass", part.key + "_glass", current)
        joints.append(dict(**describe(part), glass=bool(panes.parts)))

    def on_glass(node, state, color):
        tint = (0.031 + 0.969 * np.clip(data[state], 0.0, 1.0))[:, None] * np.array(
            color
        )
        rig.channel("Rolling road", node, "emission", t, tint)

    on_glass(key("Headlamps", "head", body), "lamps", (1.0, 0.823, 0.543))
    on_glass(key("Brake lenses", "stop", body), "brake", (1.0, 0.034, 0.006))
    for label, sign in [("Left", -1), ("Right", 1)]:
        for name, signal, at, peak, colour, cone, reach in [
            (
                "headlight",
                "lamps",
                HEAD[k] if model is None else model.head,
                1530.0,
                (1.0, 0.77, 0.5),
                (0.206, 0.559),
                14.0,
            ),
            (
                "brake",
                "brake",
                STOP[k] if model is None else model.stop,
                12.2,
                (1.0, 0.035, 0.007),
                None,
                2.2,
            ),
        ]:
            x, y, depth = at
            if x == 0 and sign == 1:
                continue
            rot = quat("y", -0.038 * sign) * quat("x", -0.231) if cone else None
            node = key(
                label + " " + name,
                parent=body,
                pos=[sign * x, y, depth + (-0.112 if cone else 0.087)],
                q=rot,
            )
            rig.light(node, color=colour, intensity=0.0, distance=reach, cone=cone)
            rig.channel(
                "Rolling road",
                node,
                "intensity",
                t,
                np.clip(data[signal], 0.0, 1.0) ** 2 * peak,
            )
    key(
        "Steering wheel",
        "steer",
        body,
        (DRIVER[k] if model is None else model.driver)[:3],
        quat("x", -0.55) * quat("z", -1.83 * rack),
    )
    if k == 4 and model is None:
        hinge = key(
            "Hinged buckets", "lift", body, PIVOT, quat("x", data["lamps"] * LIFT)
        )
        on_glass(key("Raised headlamps", "lens", hinge), "lamps", (1.0, 0.923, 0.671))
    for j, suffix in enumerate(("FL", "FR", "RL", "RR")):
        x, r, b = spec.hub(j)
        side = 1 if x > 0 else -1
        height = ride + roll * x - pitch * b + data["travel_" + suffix]
        hubpos = np.c_[x + z, r + height, z + b]
        tilt = quat("z", data["tilt_" + suffix[0]])
        if model is not None and model.parallel:
            import rival_links
            l=rival_links.layout(spec,j)
            delta=l.offset(r+height-ride,pitch,roll,spec.r)
            hubpos=bodyp+bodyq.apply(l.centre+delta)
            tilt=bodyq
            for upper in (False,True):
                sign="upper" if upper else "lower"
                key(suffix+" "+sign+" link","upper" if upper else "arm",body,l.anchor(upper),
                    quat("z",side*l.angle(delta))*quat("y",pi if side<0 else 0.))
            foot=l.eye(delta)
            axis=l.tower-foot
            dist=np.linalg.norm(axis,axis=1)
            direction=axis/dist[:,None]
            arc=R.from_quat(np.c_[np.cross(Y,direction),1.+direction[:,1]])
            size=np.array([1.,l.rest_length*rival_links.SLEEVE,1.])
            key(suffix+" coilover","coil",body,foot,arc,np.c_[z+1.,dist,z+1.])
            key(suffix+" barrel","sleeve",body,l.tower,arc,size)
            key(suffix+" piston","rod",body,foot,arc,size)
        hub = key(suffix + " hub", pos=hubpos, q=tilt)
        mirror = quat("y", pi if side < 0 else 0.0)
        key(suffix + " upright", "hub", hub, q=mirror)
        rot = np.tan(rack * spec.steer)
        steering = np.arctan2(rot, 1 + x * rot / (spec.b - spec.f)) if j < 2 else z
        if model is not None:
            steering=model.track(j,rack)
        if model is not None and model.tandem and j>=2:
            rocker=quat("x",data["beam_"+suffix[1]])
            key(suffix+" walking beam","beam",hub,q=rocker * mirror)
            # Wheel rotation is relative to the axle centre, independent of the beam angle.
            key(suffix+" tandem tyre","tyre",hub,pos=rocker.apply(.319*Z),
                q=quat("x",-data["spin_"+suffix])*mirror,scale=spec.tyre_scale(j))
            knuckle=key(suffix+" knuckle",parent=hub,pos=rocker.apply(-.319*Z))
        else:
            knuckle = key(suffix + " knuckle", parent=hub, q=quat("y", steering))
        key(
            suffix + " tyre",
            "tyre",
            knuckle,
            q=quat("x", -data["spin_" + suffix]) * mirror,
            scale=spec.tyre_scale(j),
        )
        if model is not None and k==8 and j>=2:
            key(suffix+" whitewall","painted",knuckle,q=quat("x",-data["spin_"+suffix])*mirror,scale=spec.tyre_scale(j))
        if model is not None and model.parallel:
            continue
        spindle = tilt.apply(X) * side
        bottom = hubpos - spindle * spec.pin
        top = bodyp + bodyq.apply([x - side * spec.pin, spec.top, b])
        inner = 0.083 if k in (2, 3, 5) else 0.123
        start = bodyp + bodyq.apply([side * inner, r, b])
        end = bottom + 0.017 * spindle

        def segment(name, part, base, tip, axis, rest):
            length = np.linalg.norm(tip - base, axis=1)
            direction = (tip - base) / length[:, None]
            origin = rest.apply(axis)
            arc = R.from_quat(
                np.c_[np.cross(origin, direction), 1.0 + direction @ origin]
            )
            key(
                suffix + " " + name,
                part,
                pos=base,
                q=arc * rest,
                scale=1.0 + (length - 1.0)[:, None] * axis,
            )

        segment("coilover", "coil", bottom, top, Y, R.identity())
        segment("lower link", "arm", start, end, X, mirror)
    target = HOME / "art/rigged"
    if model is not None:
        target /= "rivals"
    target.mkdir(exist_ok=True, parents=True)
    stats = rig.save(target / (key_name + ".glb"))
    stats["joints"] = joints
    print(title, stats["triangles"], stats["bytes"], flush=True)
    return stats


if __name__ == "__main__":
    report = [assemble(i) for i in range(6)]
    expected = json.loads((HOME / "evidence/toy-inspection.json").read_text())
    for a, b in zip(report, expected):
        assert a["triangles"] == b["articulated"], (
            a["name"],
            a["triangles"],
            b["articulated"],
        )
    (HOME / "evidence/portable.json").write_text(json.dumps(report, indent=2) + "\n")
