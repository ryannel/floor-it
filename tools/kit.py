"""Build the portable toy workshop from an explicit allowlist, then test the extracted copy."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess as sp
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

root = Path(__file__).resolve().parents[1]
folder = "Floor It Workshop"
target = root / "Floor It - toy workshop.zip"
names = ("button", "parcel", "comet", "grape", "tango", "frank")
files = [
    "WORKSHOP.md",
    "Floor It Workshop.html",
    "art/blender/Floor It.blend",
    "art/blender/Floor It - Garage.blend",
    "assets/moving/handwheel.glb",
    "THRUM-CRAFT-LICENSE.txt",
    "ROBOTO-LICENSE.txt",
    "captures/toybox.png",
    "captures/Floor It - rolling road.mp4",
    "captures/Floor It - Open up.mp4",
    "evidence/opening-film.json",
]
files.extend(
    "evidence/" + name + ".json"
    for name in (
        "motion",
        "portable",
        "workshop",
        "scrub",
        "toy-inspection",
        "reimport",
        "packed-box",
        "garage",
        "beam-test",
        "openings",
    )
)
files.extend(
    "captures/compare/ui/" + name
    for name in (
        "THREE-LICENSE.txt",
        "data.js",
        "kit.css",
        "plate.js",
        "prop.js",
        "rig.js",
    )
)
for key in names:
    files.extend(
        [
            f"art/blender/rolling/{key}.blend",
            f"art/rigged/{key}.glb",
            f"captures/compare/{key}/model.js",
            f"concepts/turnarounds/{key}.png",
            f"captures/bench/{key}.mp4",
            f"captures/portraits/{key}.png",
            f"captures/details/{key}.png",
            *(f"captures/open/{key}-{kind}.png" for kind in ("shut", "open", "detail")),
            f"evidence/packed-{key}.json",
        ]
    )
    for model in ["tripo", "rebuilt"]:
        for side in ["top", "left", "front", "back"]:
            files.append(f"captures/compare/{key}/{model}-{side}.png")
assert len(files) == len(set(files))
expected = json.loads((root / "evidence/portable.json").read_text())
assert len(expected) == len(names)
for name, record in zip(names, expected, strict=True):
    assert (
        record["sha256"]
        == sha256((root / f"art/rigged/{name}.glb").read_bytes()).hexdigest()
    )
(root / "target").mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=root / "target") as tmp:
    base = Path(tmp)
    path = base / target.name
    dest = base / folder
    hashes = {}
    with ZipFile(path, "w", compression=ZIP_DEFLATED, compresslevel=5) as z:
        for name in sorted(files):
            src = root / name
            assert src.is_file() and src.resolve() == src
            hashes[name] = sha256(src.read_bytes()).hexdigest()
            mode = ZIP_STORED if src.suffix in (".mp4", ".png") else ZIP_DEFLATED
            z.write(src, folder + "/" + name, compress_type=mode)
        z.writestr(
            folder + "/SHA256SUMS.txt",
            "".join(f"{h}  {n}\n" for n, h in hashes.items()),
        )
    with ZipFile(path) as z:
        z.extractall(base)
    for name, digest in hashes.items():
        assert sha256((dest / name).read_bytes()).hexdigest() == digest
    for script in ("check_workshop.py", "scrub.py"):
        sp.run([sys.executable, root / "tools" / script, dest], check=True)
    proof = dict(
        total=len(files),
        size_bytes=path.stat().st_size,
        sha256=sha256(path.read_bytes()).hexdigest(),
        file_hashes="matched",
        offline_ui="passed",
        scrub="passed",
    )
    path.replace(target)
    (root / "evidence/kit.json").write_text(json.dumps(proof, indent=2) + "\n")
    print(target.name, proof, flush=True)
