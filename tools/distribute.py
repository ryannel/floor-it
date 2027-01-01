"""Check, zip and play a scripted frame from a clean Mac application extraction."""

import json
from hashlib import sha256
import os
from pathlib import Path
import plistlib
import subprocess as sp
import tempfile

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
app = root / "Floor It.app"
art = root / "captures"
proof = root / "evidence"
result = root / "Floor It - Mac.zip"
run = lambda *args: sp.run(args, check=True)
temp = root / "target"
temp.mkdir(exist_ok=True)
os.environ.update(THRUM_OFFLINE="1")
os.environ.pop("FLOOR_PREVIEW", None)


def digest(file):
    h = sha256()
    with file.open("rb") as stream:
        for chunk in iter(lambda: stream.read(2**20), b""):
            h.update(chunk)
    return h.hexdigest()


def members(source):
    return {
        str(p.relative_to(source)): digest(p)
        for p in source.rglob("*")
        if p.is_file() and p.name != ".DS_Store"
    }


with tempfile.TemporaryDirectory(dir=temp) as t:
    place = Path(t)
    z = place / result.name
    dest = place / "Check unzipped copy"
    run("codesign", "--verify", "--deep", "--strict", app)
    run("ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", app, z)
    run("ditto", "-x", "-k", z, dest)
    copy = dest / app.name
    run("codesign", "--verify", "--deep", "--strict", copy)
    manifest = members(app)
    assert members(copy) == manifest
    assert (copy / "Contents/Resources/README.md").read_bytes() == (
        root / "README.md"
    ).read_bytes()
    settings = plistlib.loads((copy / "Contents/Info.plist").read_bytes())
    icon = copy / "Contents/Resources" / settings["CFBundleIconFile"]
    assert icon.read_bytes().startswith(b"icns")
    play = copy / "Contents/MacOS" / settings["CFBundleExecutable"]
    plan = place / "plan.json"
    plan.write_text(json.dumps({"rate": 30, "frames": 157}))
    trace = place / "two seats.jsonl"
    frame = place / "two views.png"
    env = os.environ.copy()
    for k in (
        "THRUM_ASSETS",
        "THRUM_GAMES",
        "THRUM_HOME",
        "THRUM_BIN",
        "RUSTFLAGS",
        "DYLD_LIBRARY_PATH",
        "PYTHONPATH",
    ):
        env.pop(k, None)
    report = sp.run(
        [
            play,
            "--thrum-shot",
            frame,
            "--thrum-shot-size",
            "1536x900",
            "--thrum-pad-script",
            root / "tests/onboard.json",
            "--thrum-pad-trace",
            trace,
            "--thrum-capture-plan",
            plan,
        ],
        cwd=dest,
        capture_output=True,
        text=True,
        env=env,
    )
    if report.stderr:
        print(report.stderr)
    report.check_returncode()
    rows = [json.loads(line) for line in trace.read_text().splitlines()]
    assert {v["pad"] for v in rows} == {1, 2}
    assert any("RIGHT_SHOULDER" in v.get("buttons", []) and v["pad"] == 2 for v in rows)
    assert any(min(v.get("axes", [0.0])) < -0.83 and v["pad"] == 1 for v in rows)
    shot = np.asarray(Image.open(frame).convert("RGB")).astype(float)
    assert shot.shape == (900, 1536, 3)
    a, b = np.hsplit(shot, 2)
    assert min(a.std(), b.std()) > 24 and abs(a - b).mean() > 10
    check = dict(
        signature="verified after extraction",
        files=len(manifest),
        architecture=sp.check_output(["lipo", "-archs", play], text=True).strip(),
        zip_bytes=z.stat().st_size,
        sha256=digest(z),
        binary=manifest["Contents/MacOS/" + play.name],
        frame=digest(frame),
        pads=2,
        mean_rgb_difference=round(float(abs(a - b).mean()), 3),
    )
    art.mkdir(exist_ok=True)
    frame.replace(art / "two-views.png")
    z.replace(result)
    (proof / "mac.json").write_text(json.dumps(check, indent=2) + "\n")
    print(check)
