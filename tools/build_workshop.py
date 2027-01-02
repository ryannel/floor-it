"""Build the file:// review plate from measured castings and the tested binary rigs."""

import base64
import csv
from foundry import DESIGNS
import json
from pathlib import Path
import shutil
import struct
import subprocess as sp

home = Path(__file__).resolve().parents[1]
craft = (home.parents[1] / "thrum-studio/world-builder/craft").resolve()
source = home / "tools/workshop"
out = home / "captures/compare"
ui = out / "ui"
ui.mkdir(exist_ok=True)
titles = json.loads((home / "evidence/toy-inspection.json").read_text())
rigs = json.loads((home / "evidence/portable.json").read_text())
descriptions = [
    (
        "button",
        "#01888b",
        "Button’s wheel openings leave room for steering and spring travel. The cream stripes follow the bonnet all the way down to the grille.",
    ),
    (
        "parcel",
        "#ffba1e",
        "Two rubber bands hold the rocket on Special Delivery’s roof. Turn the van over to see them wrap underneath, between the wheels.",
    ),
    (
        "comet",
        "#d32d1d",
        "Red Racer has a real opening behind the curved windscreen. The steering wheel moves inside the cockpit.",
    ),
    (
        "grape",
        "#964ea1",
        "Grape Stomper carries the tallest springs in the box. Watch the red coils compress as the front wheel climbs the strip.",
    ),
    (
        "tango",
        "#ff7136",
        "Tangerine has a pair of hinged headlight buckets. The rear tyres are 18% taller than the front pair.",
    ),
    (
        "frank",
        "#d98436",
        "Top Dog’s rear tyres are taller than its front pair. There’s a separate steering wheel just behind the last curl of mustard.",
    ),
]
items = []
for r, (base, paint, text) in zip(titles, descriptions, strict=True):
    path = out / base
    for part in ["tripo", "rebuilt"]:
        for angle in ["left", "front", "back", "top"]:
            p = path / f"{part}-{angle}.png"
            assert p.stat().st_size > 10000, p
    data = (home / "art/rigged" / (base + ".glb")).read_bytes()
    model = json.loads(data[20 : 20 + struct.unpack_from("<I", data, 12)[0]])
    assert model["nodes"][0]["name"] == r["name"]
    count = sum(
        1
        for c in model["animations"][0]["channels"]
        if c["target"]["path"] == "pointer"
    )
    metadata = rigs[len(items)]
    assert metadata["name"] == r["name"] and r["articulated"] == metadata["triangles"]
    assert model["animations"][1]["name"] == "Open panels"
    spec = DESIGNS[len(items)]
    with (home / "target/bench" / f"roll-{len(items)}.csv").open() as roll:
        samples = list(csv.DictReader(roll))

    def peak(field):
        frame = max(samples, key=lambda row: float(row[field]))
        return (int(frame["frame"]) - 1) / 24

    items.append(
        dict(
            file=base,
            name=r["name"],
            paint=paint,
            caption=text,
            reference=r["reference"],
            triangles=r["triangles"],
            articulated=r["articulated"],
            channels=count,
            limits=dict(
                joints=metadata["joints"],
                up=spec.up,
                drop=spec.drop,
                steer=spec.lock,
                camber=spec.camber,
                pin=spec.pin,
                halfWidth=spec.h,
                lamps=peak("lamps"),
                brake=peak("brake"),
            ),
        )
    )
    (path / "model.js").write_text(
        "window.toyParts["
        + json.dumps(base)
        + "]='"
        + base64.b64encode(data).decode()
        + "';\n"
    )
    for f in [
        home / f"concepts/turnarounds/{base}.png",
        home / f"art/blender/rolling/{base}.blend",
        home / f"captures/bench/{base}.mp4",
    ]:
        assert f.is_file(), f
sp.run(
    [
        craft / "node_modules/.bin/rolldown",
        "web/lab/prop-preview.js",
        "-f",
        "iife",
        "--name",
        "ThrumProps",
        "--minify",
        "--file",
        ui / "prop.js",
    ],
    cwd=craft,
    check=True,
)
shutil.copyfile(craft / "node_modules/three/LICENSE", ui / "THREE-LICENSE.txt")
(ui / "data.js").write_text(
    "window.toyParts={};window.FloorToys="
    + json.dumps(items, ensure_ascii=False)
    + ";\n"
)
for item in ["kit.css", "plate.js", "rig.js"]:
    shutil.copyfile(source / item, ui / item)
shutil.copyfile(source / "index.html", home / "Floor It Workshop.html")
