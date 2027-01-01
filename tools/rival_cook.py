"""Publish the visitor chassis and running gear to the same race renderer."""

from rival_garage import MODELS
from deliver import code, pack, put_glass, HOME, fields, clear, scarlet, pane
from linkage import describe
import subprocess
import json


def emit_links():
    import rival_links as links
    lines=["// Suspension geometry from the same pickup points as the editable rig.",
           "fn linkage_for(id: usize) -> Option<Linkage> { match id {"]
    for m in MODELS:
        if not m.parallel:continue
        params=dict(inner=links.INNER,half=links.HALF,attachment=links.FRACTION,
                    stagger=links.FOOT,towers=links.ANCHOR,
                    barrels=[links.layout(m.d,j).rest_length*links.SLEEVE for j in (1,3)])
        lines.append(str(m.k+6)+"=>Some(Linkage{"+",".join(k+":"+code(v)for k,v in params.items())+"}),")
    lines.append("_=>None,}}")
    path=HOME/"src/link_specs.rs"
    path.write_text("\n".join(lines)+"\n")
    subprocess.run(["rustup","run","1.100.1","rustfmt","--edition","2024",path],check=True)


def emit():
    emit_links()
    rust = [
        "//! Generated visitor pickups. See tools/rival_cook.py.",
        "use crate::suspension::{Spec,Joint,Turn};",
        "pub const GUEST_SPECS:[Spec;" + str(len(MODELS)) + "]=[",
    ]
    models = [
        "//! Generated visitor assemblies. See tools/rival_cook.py.",
        "use crate::art::guests::*;",
        f"pub const TANDEM:[bool;{len(MODELS)}]=["+",".join(str(m.tandem).lower() for m in MODELS)+"];",
        f"pub const RIM_PAIR:[bool;{len(MODELS)}]=["+",".join(str(m.k==8).lower() for m in MODELS)+"];",
        "pub const CARS:[&[thrum::ModelAsset];" + str(len(MODELS)) + "]=[",
    ]
    assets = HOME / "assets/guests"
    assets.mkdir(parents=True, exist_ok=True)
    records = []
    glass = bytearray()
    for model in MODELS:
        k = model.k
        name = model.key
        # The cab doors, trunk and bonnet stay latched on the road.
        # Only the bell, T-rex jaw and winding key need extra draw groups.
        named, sheets = model.parts()
        mechanism = named[name].mechanism
        spinning = [
            part for part in mechanism.joints() if part.key in ("wind", "jaw", "bell", "aerial", "flag")
        ]
        assert len(spinning) <= 1
        joints = []
        if spinning:
            current = spinning[0]
            fixed = mechanism.frame(details=False)
            for part in mechanism.joints():
                if part is not current:
                    fixed.join(part)
            for finish in (clear, scarlet, pane):
                fixed.parts.pop(finish, None)
            named[name] = fixed
            named["act"] = current.local(details=False)
            if model.parallel:
                for key in ("upper","sleeve","rod"):
                    named[key]=named.pop(key)
            assert not {pane, clear, scarlet}.intersection(named["act"].parts)
            d = describe(current)
            turn = d["turns"][0]
            assert len(d["turns"]) == 1
            joints.append(
                "Joint{"
                + f"name:{json.dumps(d['name'])},pivot:{code(d['pivot'])},ratio:{code(d['ratio'])},"
                + "glass:(0,0),turns:&[Turn{"
                + f"axis:{code(turn['axis'])},travel:{code(turn['radians'])},start:0.,end:1."
                + "}]}"
            )
        ids = []
        record = []
        for key, piece in named.items():
            save_as = name if key == name else key + str(k)
            item = pack(piece)
            receipt = item.save(assets / (save_as + ".glb"))
            record.append(
                dict(
                    receipt,
                    model=save_as,
                    primitives=len(item.parts),
                    authoring_primitives=len(piece.parts),
                )
            )
            ids.append(save_as.upper())
        extra=3 if model.parallel else int(model.tandem or model.k==8)
        assert len(ids) == 8 + len(spinning) + extra
        records.extend(record)
        print(
            name,
            sum(
                r["triangles"] * p for r, p in zip(record, [1, 6 if model.tandem else 4, 4, 4, 4, 1, 1, 1, 2 if model.tandem or model.k==8 else 1, 4,4,4])
            ),
            sum(r["bytes"] for r in record),
            flush=True,
        )
        models.append("&[" + ", ".join(ids) + "],")
        latched = put_glass(glass, sheets)
        values = [f"{f.name}:{code(getattr(model.d, f.name))}" for f in fields(model.d)]
        values += [
            f"id:{k+6}",
            "tray:[0.,0.,0.,1.]",
            "steering:" + code(model.driver[:3]),
            "dials:&" + code(mechanism.dial_centres),
            "grip:" + code(model.driver[-1]),
            "head:" + code(model.head),
            "stop:" + code(model.stop),
            "exhaust:&" + code(model.exhaust),
            "glass:" + latched,
            "bench_glass:" + latched,
            "joints:&[" + ",".join(joints) + "]",
        ]
        rust.append("Spec{" + ",".join(values) + "},")
    (HOME / "src/rivals.bin").write_bytes(glass)
    (HOME / "evidence/guest-parts.json").write_text(
        json.dumps(records, indent=2) + "\n"
    )
    for filename, rows in [
        ("src/rules/guests.rs", models),
        ("src/guest_specs.rs", rust),
    ]:
        path = HOME / filename
        path.write_text("\n".join(rows + ["];"]) + "\n")
        subprocess.run(
            ["rustup", "run", "1.100.1", "rustfmt", "--edition", "2024", path],
            check=True,
        )
    assert {r["model"] + ".glb" for r in records} == {
        p.name for p in assets.glob("*.glb")
    }


def portable():
    import portable

    subprocess.run(["bash", "tools/roll.command", "--guests"], check=True, cwd=HOME)
    report = [portable.assemble(model.k, model=model) for model in MODELS]
    (HOME / "evidence/guest-rigs.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    import sys

    if "--portable" in sys.argv:
        portable()
    else:
        emit()
