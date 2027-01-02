"""Make a compact import pack and exercise the solver from inside a clean extraction."""

import argparse
import hashlib
import os
import json
from pathlib import Path
import struct
import subprocess as sp
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]

corners = ("FL", "FR", "RL", "RR")
rust = ["rustup", "run", "1.100.1", "rustc", "--edition=2024"]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def describe(i, entry, name, data, model=None):
    from castings import DRIVER, LIFT, PIVOT
    from foundry import DESIGNS, EXHAUST

    assert entry["sha256"] == sha(data)
    doc = json.loads(data[20 : 20 + struct.unpack_from("<I", data, 12)[0]])
    assert [a["name"] for a in doc["animations"]] == ["Rolling road", "Open panels"]
    assert all("uri" not in o for o in doc["images"] + doc["buffers"])
    nodes = {a["name"]: a for a in doc["nodes"]}
    d = DESIGNS[i] if model is None else model.d
    inner = 0.083 if i in (2, 3, 5) else 0.123
    wheels = {}
    for j, corner in enumerate(corners):
        x, y, z = (float(v) for v in d.hub(j))
        side = -1 if x < 0 else 1
        check = nodes[corner + " hub"]["translation"]
        assert max(abs(a - b) for a, b in zip(check, (x, y, z))) < 0.00001
        for part in ("knuckle", "tyre", "upright", "coilover", "lower link"):
            assert corner + " " + part in nodes
        wheels[corner] = dict(
            centre=[x, y, z],
            radius=y,
            coil_top=[x - side * d.pin, d.top, z],
            coil_foot_from_hub=[-side * d.pin, 0, 0],
            lower_link_inner=[side * inner, y, z],
            lower_link_outer_from_hub=[side * (0.017 - d.pin), 0, 0],
            steering=j < 2 or (model is not None and model.skate),
        )
        if model is not None and model.parallel:
            from rival_links import layout, SLEEVE

            arm = layout(d, j)
            neutral = arm.eye([0., 0., 0.])
            for role, point in (
                ("upper link", arm.anchor(True)),
                ("lower link", arm.anchor()),
                ("piston", neutral),
                ("coilover", neutral),
                ("barrel", arm.tower),
            ):
                pos = nodes[corner + " " + role]["translation"]
                assert max(abs(a - b) for a, b in zip(pos, point)) < .00001
            # The spring eye moves at a fraction of hub travel. A constant
            # hub-to-eye offset would stretch the lower arm at full droop.
            wheels[corner] = dict(
                centre=[x, y, z],
                radius=y,
                steering=j < 2,
                suspension="parallel wishbones",
                span=arm.span,
                upper_link_inner=arm.anchor(True).tolist(),
                upper_link_outer_from_hub=[-side * d.pin, arm.half_height, 0],
                lower_link_inner=arm.anchor().tolist(),
                lower_link_outer_from_hub=[-side * d.pin, -arm.half_height, 0],
                coil_top=arm.tower,
                coil_foot_rest=neutral.tolist(),
                coil_attachment=arm.attachment,
                coil_stagger=arm.eye_z,
                coil_rest=arm.rest_length,
                barrel_length=arm.rest_length*SLEEVE,
            )
        if model is not None and model.tandem and j>=2:
            assert corner + " walking beam" in nodes and corner + " tandem tyre" in nodes
            wheels[corner].update(
                walking_beam=dict(centre=[x,y,z], spacing=.638, pitch_stop=.232)
            )
    grip = DRIVER[i][3] if model is None else model.driver[3]
    assert ("Hinged buckets" in nodes) == (i == 4 and model is None)
    return dict(
        id=i,
        file=name,
        **entry,
        wheels=wheels,
        pivot=[0, d.r, 0],
        wheelbase=d.b - d.f,
        half_track=d.x,
        tyre_half_width=d.h,
        max_steer=d.lock,
        bump=d.up,
        droop=d.drop,
        exhaust=EXHAUST[i] if model is None else model.exhaust,
        closeup_grip_radius=grip,
        headlight_hinge=dict(pivot=PIVOT, angle=LIFT)
        if i == 4 and model is None
        else None,
    )


def pack_sources(names, guests):
    """Files shared by the standalone pack writer and the offline release audit."""
    docs = "VISITORS" if guests else "MODELS"
    inputs = {
        "README.md": (root / ("docs/" + docs + ".md")).read_bytes(),
        "detail/handwheel.glb": (root / "assets/moving/handwheel.glb").read_bytes(),
    }
    for key in [
        "src/suspension.rs",
        "src/links.rs",
        "src/link_specs.rs",
        "src/garage.rs",
        "tools/roll.rs",
        "THRUM-CRAFT-LICENSE.txt",
        "ROBOTO-LICENSE.txt",
    ]:
        inputs[key] = (root / key).read_bytes()
    engine = Path(os.environ.get("FLOOR_IT_ENGINE", root.parents[1] / "thrum-studio/engine"))
    inputs["tools/rig_sdk.rs"] = b"pub mod ride;\n"
    inputs["tools/ride.rs"] = (
        engine / "crates/thrum-game/src/ride/suspension.rs"
    ).read_bytes()
    inputs["tools/ride.rs"] += b'\n#[path = "beam.rs"] mod beam;\npub use beam::WalkingBeam;\n'
    inputs["tools/ride.rs"] += b'\n#[path = "arms.rs"] mod arms;\npub use arms::ParallelArm;\n'
    inputs["tools/arms.rs"] = (engine / "crates/thrum-game/src/ride/arms.rs").read_bytes()
    inputs["tools/beam.rs"] = (engine / "crates/thrum-game/src/ride/beam.rs").read_bytes()
    inputs["THRUM-ENGINE-LICENSE.txt"] = (engine / "LICENSE-MIT").read_bytes()
    glbs = root / "art/rigged"
    if guests:
        glbs = glbs / "rivals"
        inputs["src/guest_specs.rs"] = (root / "src/guest_specs.rs").read_bytes()
        inputs["Meet the visitors.png"] = (
            root / "captures/compare/Visitors.png"
        ).read_bytes()
        inputs["Floor It - Visitors.blend"] = (
            root / "art/blender/Floor It - Visitors.blend"
        ).read_bytes()
        for leaf in ["guest-inspection", "guest-motion", "guest-import", "guest-parts",
                     "rc-drivers", "rc-linkage"]:
            inputs["checks/" + leaf + ".json"] = (
                root / "evidence" / (leaf + ".json")
            ).read_bytes()
        for key in names:
            inputs["audio/" + key + ".wav"] = (
                root / "assets/course" / ("pass_" + key + ".wav")
            ).read_bytes()
            inputs["portraits/" + key + ".png"] = (
                root / "captures/compare" / key / "wide.png"
            ).read_bytes()
    for name in names:
        file = name + ".glb"
        inputs[file] = (glbs / file).read_bytes()
    return inputs


def package(guests=False):
    from bench import GUESTS
    from foundry import NAMES

    folder = "Floor It - Visitors" if guests else "Floor It - Six cars"
    log = "visitors" if guests else "six-cars"
    name = "guest-rigs" if guests else "portable"
    book = json.loads((root / "evidence" / (name + ".json")).read_text())
    names = GUESTS if guests else NAMES
    models = [None] * 6
    if guests:
        from rival_garage import MODELS

        models = MODELS
    inputs = pack_sources(names, guests)
    rigs = []
    for i, (n, entry) in enumerate(zip(names, book, strict=True)):
        file = n + ".glb"
        rigs.append(describe(i, entry, file, inputs[file], models[i]))
    calibration = dict(
        axes={"forward": "-Z", "up": "+Y", "right": "+X"},
        order=corners,
        hz=120,
        rigs=rigs,
    )
    inputs["mechanics.json"] = (json.dumps(calibration, indent=2) + "\n").encode()
    inputs["SHA256SUMS.txt"] = "".join(
        f"{sha(b)}  {k}\n" for k, b in sorted(inputs.items())
    ).encode()
    with TemporaryDirectory(dir=root / "target") as tmp:
        dest = Path(tmp) / folder
        path = Path(tmp) / (folder + ".zip")
        with ZipFile(path, "w", compression=ZIP_DEFLATED, compresslevel=7) as z:
            for k, b in sorted(inputs.items()):
                z.writestr(folder + "/" + k, b)
        with ZipFile(path) as z:
            z.extractall(tmp)
        for k, b in inputs.items():
            assert (dest / k).read_bytes() == b
        test = Path(tmp) / "corners"
        example = Path(tmp) / "example"
        sp.run(
            [
                *rust,
                "-O",
                "--crate-name",
                "thrum",
                "--crate-type=rlib",
                "tools/rig_sdk.rs",
                "-o",
                "libthrum.rlib",
            ],
            cwd=dest,
            check=True,
        )
        rig = [*rust, "--extern", "thrum=libthrum.rlib"]
        sp.run([*rig, "--test", "src/suspension.rs", "-o", test], cwd=dest, check=True)
        sp.run([test], cwd=dest, check=True)
        if guests:
            rig.extend(["--cfg", "guests"])
        sp.run([*rig, "tools/roll.rs", "-O", "-o", example], cwd=dest, check=True)
        for i in range(len(rigs)):
            out = sp.check_output([example, str(i)], cwd=dest)
            expected = (
                root / "target/bench" / f"roll-{names[i] if guests else i}.csv"
            ).read_bytes()
            assert out == expected and len(out.splitlines()) == 98
        proof = dict(
            count=len(rigs),
            frames_per_toy=97,
            solver="bit identical to game bake",
            hashes="matched",
            size=path.stat().st_size,
            sha256=sha(path.read_bytes()),
        )
        path.replace(root / path.name)
    (root / "evidence" / (log + ".json")).write_text(json.dumps(proof, indent=2) + "\n")
    print(folder, proof)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--guests", action="store_true")
    package(args.parse_args().guests)
