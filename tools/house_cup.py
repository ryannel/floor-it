"""Run all five rooms through the signed app. The only race assist is the default auto drive."""

import json
import os
import shutil
import subprocess as sp
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from drive_check import on_track


def standings(picture, final):
    """Require the results table, selected next action and finish margin in both panes."""
    import numpy as np
    from PIL import Image

    with Image.open(picture) as src:
        pixels = np.asarray(src.convert("RGB"), dtype=np.int16)
    h, w, _ = pixels.shape
    widths = []
    left, right = np.split(pixels, 2, axis=1)
    # UI coordinates are relative to 1,000 units of pane height.
    cx = w // 4

    def strip(side, y, bottom, hw):
        return side[
            round(y * h / 1000) : round(bottom * h / 1000),
            cx - round(hw * h / 1000) : cx + round(hw * h / 1000),
        ].transpose(2, 0, 1)

    for side in (left, right):
        r, g, b = strip(side, 209, 255, 325)
        mark = (r > 170) & (g > 175) & (b > 172)
        ink = np.nonzero(mark)[1]
        r, g, b = strip(side, 563, 598, 293)
        action = (r > 180) & (g > 133) & (r > b + 41)
        r, g, b = strip(side, 750, 787, 243)
        margin = (r > 165) & (g > 122) & (r > b + 26)
        widths.append(
            [
                int(np.ptp(ink)) if ink.size else 0,
                round(float(action.mean()), 3),
                int(margin.sum()),
            ]
        )
    expected = 352 if final else 280
    if any(
        abs(title - expected) > 8 or choice < 0.69 or margin < 55
        for title, choice, margin in widths
    ):
        raise ValueError(
            f"{picture.name} lacks a complete two-seat finish table {widths}"
        )
    return widths


home = Path(__file__).resolve().parents[1]
os.chdir(home)
os.environ.update(THRUM_OFFLINE="1", THRUM_HOME=str(home / ".thrum"))
os.environ.pop("FLOOR_PREVIEW", None)
app = home / "Floor It.app"
program = app / "Contents/MacOS/floor-it"
sp.run(["codesign", "--verify", "--deep", "--strict", app], check=True)
capture = home / "captures/house-cup"
capture.mkdir(exist_ok=True, parents=True)
inputs = home / "tests/house-cup.json"
steps = json.loads(inputs.read_text())["steps"]
# Zero steering, no boost. An alternate player confirms each round.
assert [
    s["pad"] for s in steps if s.get("buttons") == ["SOUTH"] and s["frame"] >= 14
] == [1, 2, 1, 2, 1]
permissions = {"SOUTH", "DPAD_LEFT"}
assert all(
    set(s.get("buttons", [])) <= permissions and not s.get("axes") for s in steps
)

(home / "target/checks").mkdir(parents=True, exist_ok=True)
(home / "evidence").mkdir(exist_ok=True)
with TemporaryDirectory(dir=home / "target", prefix="cup-check-") as tmp:
    path = Path(tmp)
    plan = {"rate": 12, "seconds": 210, "every": 24}
    script = path / "plan.json"
    script.write_text(json.dumps(plan))
    trace = path / "trace.jsonl"
    folder = path / "pictures"
    folder.mkdir()
    sp.run(
        [
            program,
            "--thrum-fixed",
            folder,
            "--thrum-shot-size",
            "960x564",
            "--thrum-pad-script",
            inputs,
            "--thrum-pad-trace",
            trace,
            "--thrum-capture-plan",
            script,
        ],
        check=True,
    )
    stats = json.loads((folder / "frames.json").read_text())
    rows = [json.loads(line) for line in trace.read_text().splitlines()]
    assert not stats["tap_omissions"] and not stats["discards"] and not stats["dropped"]
    assert len(stats["pictures"]) == 105
    assert {row["pad"] for row in rows if "rumble" in row} == {1, 2}
    report = {
        "input": inputs.name,
        "app_sha256": sha256(program.read_bytes()).hexdigest(),
        "device": stats["device"],
        "plan": plan,
        "recorded": len(stats["pictures"]),
        "pictures": {},
    }
    for room in range(5):
        for kind, index in (("drive", 6), ("result", 20)):
            frame = room * 21 + index
            name = f"{room + 1}-{kind}.png"
            file = capture / name
            shutil.copyfile(folder / f"{frame:04d}.png", file)
            checks = (
                {"hud": on_track(file)}
                if kind == "drive"
                else {"table": standings(file, room == 4)}
            )
            report["pictures"][name] = {
                **checks,
                "second": 2 * (frame + 1),
                "sha256": sha256(file.read_bytes()).hexdigest(),
            }
    assert len({r["sha256"] for r in report["pictures"].values()}) == 10
    shutil.copyfile(trace, home / "target/checks/house-cup.jsonl")
    (home / "evidence/house-cup.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Inspect all five drives and standings in", capture, flush=True)
