"""Build the offline roller stand and the car inspector from the shipped rigs.

Only the selected car, the bench and its rollers are read when the page loads.
Keep the binary payloads local. A script envelope lets the same folder work
from file:// and a static server without asking for cross-origin permissions.
"""
import argparse
import base64
from collections import Counter
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import shutil
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDIO = ROOT.parents[1] / "thrum-studio"
CRAFT = STUDIO / "world-builder/craft"
ENGINE = Path(os.environ.get("FLOOR_IT_ENGINE", STUDIO / "engine")).resolve()
TMP = ROOT / "target/browser-garage"
TAGS = ("button parcel comet grape tango frank skipper scoops orbit chomp cabbie "
        "whistle alarm static matchstick kickflip dodgem sunset soapbox rally").split()


def rust_part(part):
    def axis(t):
        values = [t[k] for k in ("axis", "radians", "start", "end")]
        return "Turn { axis: %s, travel: %s, start: %s, end: %s }" % tuple(values)
    turns = ",".join(map(axis, part["turns"]))
    return ('Joint { name: %s, pivot: %s, turns: &[%s], ratio: %s, glass: (0,0) }'
            % (json.dumps(part["name"]), part["pivot"], turns, part["ratio"]))


def wasm(cars):
    """Use the game bench verbatim with the extended tray of articulated visitors."""
    game = ROOT / "src"
    ride = ENGINE / "crates/thrum-game/src/ride"
    sources = {
        "spring": ride / "suspension.rs", "arms": ride / "arms.rs", "beam": ride / "beam.rs",
        "game": game / "suspension.rs", "bench": game / "bench.rs",
        "guests": game / "guest_specs.rs",
    }
    modules = TMP / "modules.rs"
    modules.write_text("".join(f'#[path = {json.dumps(str(src))}] mod {key};\n'
                               for key, src in sources.items()))
    tray = TMP / "tray.rs"
    rows = [f"crate::game::TOYS[{k}]" for k in range(6)]
    for i, car in enumerate(cars[6:]):
        joints = ",".join(map(rust_part, car["joints"]))
        rows.append("Spec { joints: &[%s], ..crate::guests::GUEST_SPECS[%d] }" % (joints, i))
    tray.write_text(f"pub const TOYS: [Spec; {len(rows)}] = [\n" + ",\n".join(rows) + "];\n")
    output = TMP / "bench.wasm"
    rustc = sp.check_output(["rustup", "which", "rustc"], cwd=ROOT, text=True).strip()
    sp.run([rustc, "--target=wasm32-unknown-unknown", "--crate-type=cdylib",
            "--edition=2024", "-Copt-level=s", "-Clto", "-Cstrip=symbols",
            "-Cpanic=abort", HERE / "web.rs", "-o", output],
           cwd=ROOT, check=True, env=dict(os.environ, GARAGE_MODULES=str(modules), GARAGE_TRAY=str(tray)))
    return base64.b64encode(output.read_bytes()).decode()


def package(folder, key, data, spans=()):
    dest = folder / (key + ".js")
    offsets = json.dumps(spans, separators=(",", ":")).encode()
    digest = hashlib.sha256(data + offsets).hexdigest()
    prefix = f"// {digest}\n".encode()
    if dest.exists():
        with dest.open("rb") as fp:
            if fp.readline() == prefix:
                return
    encoded = base64.b64encode(gzip.compress(data, compresslevel=3, mtime=0))
    tmp = dest.with_suffix(".tmp")
    tmp.write_bytes(prefix + b'window.garagePart("' + key.encode() + b'","'
                    + encoded + b'",' + offsets + b');\n')
    tmp.replace(dest)


def embedded_images(data):
    start = 20 + struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:start])
    for image in doc.get("images", []):
        blob = doc["bufferViews"][image["bufferView"]]
        offset = start + 8 + blob.get("byteOffset", 0)
        yield offset, data[offset:offset + blob["byteLength"]]


def pack_models(folder, models):
    # Keep one copy of each repeated texture. The browser restores the exact
    # bytes in place before handing the original GLB to the loader.
    counts = Counter(image for data in models.values() for _, image in embedded_images(data))
    library = bytearray()
    starts = {}
    for image, copies in counts.items():
        if copies > 1:
            starts[image] = len(library)
            library.extend(image)
    package(folder, "textures", library)
    for name, data in models.items():
        packed = bytearray(data)
        spans = []
        for offset, image in embedded_images(data):
            if image in starts:
                spans.append((offset, starts[image], len(image)))
                packed[offset:offset + len(image)] = bytes(len(image))
        package(folder, name, packed, spans)


def cars(folder):
    fleet = []
    models = {}
    for path in ["portable", "guest-rigs"]:
        fleet.extend(json.loads((ROOT / "evidence" / (path + ".json")).read_text()))
    for i, (key, car) in enumerate(zip(TAGS, fleet, strict=True)):
        car["key"] = key
        path = ROOT / "art/rigged" / ("rivals" if i >= 6 else "") / (key + ".glb")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != car["sha256"]:
            raise ValueError(f"{path.name} differs from its export report")
        if not (1 <= len(car["joints"]) <= 6 and all(1 <= len(j["turns"]) <= 2 for j in car["joints"])):
            raise ValueError(f"Check the number of switches or pivots for {key}")
        horn = ROOT / "assets/course" / f"horn_{key}.wav"
        car["horn"] = "data:audio/wav;base64," + base64.b64encode(horn.read_bytes()).decode()
        models[key] = data
    for name in ("cradle", "roller", "stand"):
        models[name] = (ROOT / "assets/moving" / (name + ".glb")).read_bytes()
    pack_models(folder, models)
    return fleet


def bundle(folder):
    modules = CRAFT / "node_modules"
    if not (TMP / "node_modules").exists():
        (TMP / "node_modules").symlink_to(modules, target_is_directory=True)
    for src in HERE.glob("*.js"):
        shutil.copyfile(src, TMP / src.name)
    sp.run([modules / ".bin/rolldown", "garage.js", "-f", "iife", "--minify",
            "--file", folder / "garage.js"], cwd=TMP, check=True)
    shutil.copyfile(modules / "three/LICENSE", folder / "THREE-LICENSE.txt")
    shutil.copyfile(ROOT / "THRUM-ENGINE-LICENSE.txt", folder / "THRUM-ENGINE-LICENSE.txt")


def build(dest, ui_only=False):
    data = dest / "garage"
    data.mkdir(exist_ok=True, parents=True)
    TMP.mkdir(exist_ok=True, parents=True)
    if not ui_only:
        fleet = cars(data)
        meta = {"cars": fleet, "wasm": wasm(fleet)}
        (data / "tray.js").write_text("window.garageTray=" + json.dumps(meta, separators=(",", ":")) + ";\n")
    bundle(data)
    html = (HERE / "index.html").read_text().replace("/* STYLE */", (HERE / "style.css").read_text())
    (dest / "Garage.html").write_text(html)
    print(dest / "Garage.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "captures/fit")
    parser.add_argument("--ui-only", action="store_true")
    args = parser.parse_args()
    build(args.out.resolve(), args.ui_only)
