"""Cook the working parts and their mechanical dimensions into Floor It."""

from foundry import *
from glazing import split
from dataclasses import fields
from castings import DRIVER, PIVOT, LIFT, popup, steering
from thrum_pipeline.asset.fabrication.swatches import batch_swatches
from dataclasses import replace
import castings
from io import BytesIO
import json
import sys
import subprocess


def fit(data, side):
    if data is None:
        return None
    with Image.open(BytesIO(data)) as im:
        if max(im.size) <= side:
            return data
        im.thumbnail((side, side), Image.Resampling.LANCZOS)
        return encode(np.asarray(im))


@memo(None)
def map_size(m):
    # Preserve close details on worn enamel. Ornament maps are shared by hash.
    width = 640 if m.name.startswith("Enamel") else 256
    if m.name in {"Soft rubber", "Rubber tyre", "Ivory coating", "Polished nickel"}:
        width = 512
    # These are driving surfaces in front of each lens at full resolution.
    if m.name in {"Star pile", "School ruler"}:
        return m
    if m.name == "Crayon prizes":
        width = 1254
    if m.name in ["Kraft fibres", "Chestnut oak", "Blue rug"]:
        width = 768
    return replace(
        m,
        diffuse=fit(m.diffuse, width),
        normal=fit(m.normal, min(512, width)),
        orm=fit(m.orm, min(512, width)),
    )


def pack(a):
    q = Assembly(a.name)
    for m, mesh in batch_swatches(a, minimum=3).batches():
        q.mesh(map_size(m), *mesh)
    return q


def data(a):
    panes = []
    for _, (p, n, uv, f) in a.batches():
        panes.append(np.c_[p, n][f.ravel()])
    return np.concatenate(panes).astype("<f4").tobytes() if panes else b""


def fixed(a):
    held = a.frame()
    # The lenses are shared between the road and bench, not duplicated in
    # either of the bodies. Keep clear lenses off all movable panels.
    for m in (clear, scarlet):
        held.parts.pop(m, None)
    return held


def parts(k, *, articulated=False):
    body = getattr(castings, NAMES[k])()
    mechanism = body.mechanism
    if articulated:
        body = mechanism.frame()
        body.mechanism = mechanism
    glass = split(body, pane, TITLES[k] + " glass")
    head = split(body, clear, "Driving lights")
    tail = split(body, scarlet, "Stop lamps")
    named = {
        NAMES[k]: body,
        "tyre": wheel(k),
        "coil": suspension(k),
        "hub": hub(k),
        "arm": arm(k),
        "steer": steering(DRIVER[k][-1]),
        "head": head,
        "stop": tail,
    }
    if k == 4:
        named["lift"] = popup()
        named["lens"] = split(named["lift"], clear, "Raised headlamps")
    return named, glass


def code(v):
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(map(code, v)) + "]"
    return ("%.6f" % float(v)).rstrip("0")


def put_glass(buffer, piece):
    begin = len(buffer)
    buffer.extend(data(piece))
    return f"({begin},{len(buffer)})"


def hardware(named, mechanism, glass, k):
    """Keep driving a single closed draw group. Only the bench shows under-bonnet hardware."""
    from linkage import describe

    base = f"shell{k}"
    named[base] = fixed(mechanism)
    panes = put_glass(glass, split(named[base], pane, "Fixed glass"))
    held = [base.upper()]
    joints = []
    for j, item in enumerate(mechanism.joints()):
        name = f"leaf{k}{j}"
        named[name] = item.local()
        held.append(name.upper())
        p = describe(item)
        assert not {clear, scarlet}.intersection(named[name].parts)
        window = put_glass(glass, split(named[name], pane, "Panel glass"))
        turns = [
            "Turn{"
            + f"axis:{code(t['axis'])},travel:{code(t['radians'])},start:{code(t['start'])},end:{code(t['end'])}"
            + "}"
            for t in p["turns"]
        ]
        joints.append(
            "Joint{"
            + f"name:{json.dumps(p['name'])},pivot:{code(p['pivot'])},ratio:{code(p['ratio'])},glass:{window},turns:&["
            + ",".join(turns)
            + "]}"
        )
    return held, ["bench_glass:" + panes, "joints:&[" + ",".join(joints) + "]"]


def export():
    lines = [
        "//! Generated pickup points and lights. See tools/deliver.py.",
        "use super::{Spec,Joint,Turn};",
        "pub const TOYS:[Spec;6]=[",
    ]
    models = []
    benches = []
    glass = bytearray()
    notes = []
    for k, name in enumerate(NAMES):
        spec = DESIGNS[k]
        named, sheets = parts(k)
        mesh_ids = []
        bench, extra = hardware(named, named[name].mechanism, glass, k)
        benches.append(bench)
        for key, piece in named.items():
            save_as = (
                key
                if key in NAMES
                or key.startswith(("leaf", "shell"))
                or key == "lift"
                or key == "tyre"
                and not k
                else key + str(k)
            )
            item = pack(piece)
            receipt = item.save(HOME / "assets/toys" / (save_as + ".glb"))
            notes.append(
                dict(
                    receipt,
                    model=save_as,
                    primitives=len(item.parts),
                    authoring_primitives=len(piece.parts),
                )
            )
            print(
                save_as,
                receipt["triangles"],
                len(item.parts),
                receipt["bytes"],
                flush=True,
            )
            mesh_ids.append(save_as.upper())
        models.append(mesh_ids[:8])
        latched = put_glass(glass, sheets)
        values = [
            f"{field.name}:{code(getattr(spec, field.name))}" for field in fields(spec)
        ]
        values += [
            f"id:{k}",
            "tray:" + code(tray_pose(k)),
            "steering:" + code(DRIVER[k][:3]),
            "dials:&" + code(named[name].dial_centres),
            "grip:" + code(DRIVER[k][3]),
            "head:" + code(HEAD[k]),
            "stop:" + code(STOP[k]),
            "exhaust:&" + code(EXHAUST[k]),
            "glass:" + latched,
            *extra,
        ]
        lines.append("Spec{" + ",".join(values) + "},")
    lines += [
        "];",
        f"pub const HINGE:[f32;3]={code(PIVOT)};",
        f"pub const LIFT_ANGLE:f32={code(LIFT)};",
    ]
    (HOME / "src/garage.rs").write_text("\n".join(lines) + "\n")
    (HOME / "src/glass.bin").write_bytes(glass)
    (HOME / "src/rules/fleet.rs").write_text(
        "//! Generated toy model registry. See tools/deliver.py.\nuse crate::art::toys::*;\npub const CARS:[[thrum::ModelAsset;8];6]=[\n"
        + "".join("[" + ", ".join(m) + "],\n" for m in models)
        + "];\npub const BENCH:[&[thrum::ModelAsset];6]=[\n"
        + "".join("&[" + ", ".join(m) + "],\n" for m in benches)
        + "];\n"
    )
    subprocess.run(
        [
            "rustup",
            "run",
            "1.100.1",
            "rustfmt",
            "--edition",
            "2024",
            HOME / "src/rules/fleet.rs",
            HOME / "src/garage.rs",
        ],
        check=True,
    )
    (HOME / "evidence/toy-parts.json").write_text(json.dumps(notes, indent=2) + "\n")
    print(
        "Batched",
        sum(n["authoring_primitives"] for n in notes),
        "to",
        sum(n["primitives"] for n in notes),
        "material groups",
    )


def tray():
    import cardstock

    p = cardstock.tray(bedroom=True)
    save(pack(p), "places", "tray")


if __name__ == "__main__":
    if "--tray" in sys.argv:
        tray()
    if "--tray-only" not in sys.argv:
        export()
