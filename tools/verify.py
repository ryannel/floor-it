"""Offline SDK and packaged game checks. No devices, account, or window needed."""

import json
import os
import subprocess as sp
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
OUT = ROOT / "target" / "checks"
OUT.mkdir(exist_ok=True, parents=True)
os.environ.update(THRUM_OFFLINE="1", THRUM_HOME=str(ROOT / ".thrum"))
os.environ.pop("FLOOR_PREVIEW", None)
APP = ROOT / "Floor It.app"
BIN = APP / "Contents" / "MacOS" / "floor-it"
if "--dev" in sys.argv:
    BIN = ROOT / "target" / "debug" / "floor-it"


def check_signature():
    if "--dev" not in sys.argv:
        sp.run(["codesign", "--verify", "--deep", "--strict", APP], check=True)
        resources = APP / "Contents" / "Resources"
        if (resources / "README.md").read_bytes() != (ROOT / "README.md").read_bytes():
            raise ValueError("Repackage Floor It to include the current driving instructions")
        catalog = json.loads((resources / "sdk/floor-it/catalog.json").read_text())
        packaged = {
            row["sound"] for row in catalog if row.get("sound", "").startswith("course/")
        }
        expected = {"course/" + p.stem for p in (ROOT / "assets/course").glob("*.wav")}
        if packaged != expected:
            raise ValueError(f"Stale course sound list in app: {sorted(packaged ^ expected)}")


def rig_modules(name):
    """Use the exact physics sources behind the Mac build during SDK comparisons."""
    path = ROOT / "tools/rig_sdk.rs"
    if not (sdk := os.environ.get("FLOOR_IT_ENGINE")):
        return path
    engine = Path(sdk).resolve(strict=True)
    (engine / "crates/thrum-game/src/ride/road.rs").resolve(strict=True)
    out = OUT / f"{name}-sdk.rs"
    adapter = path.read_text().replace("../../../thrum-studio/engine/", engine.as_posix() + "/")
    out.write_text(adapter)
    return out


def compile_tool(name, source, *extra):
    exe = OUT / name
    # Compile against the exact math types already used by the local Thrum build.
    candidates = list((ROOT / "target/debug/build/glam").rglob("libglam*.rlib"))
    if not candidates:
        candidates = list((ROOT / ".thrum").glob("**/libglam-*.rlib"))
    if not candidates:
        raise RuntimeError("Run thrum check --cook once to provision the local SDK")
    sdk = OUT / ("libthrum-" + name + ".rlib")
    sp.run(
        [
            "rustup",
            "run",
            "1.100.1",
            "rustc",
            "--edition=2024",
            "-O",
            "--crate-name",
            "thrum",
            "--crate-type=rlib",
            "--extern",
            "glam=" + str(max(candidates, key=lambda f: f.stat().st_mtime)),
            "--cfg",
            "tracks",
            rig_modules(name),
            "-o",
            sdk,
        ],
        check=True,
    )
    extra = [
        *extra,
        "-L", "dependency=" + str(max(candidates, key=lambda f: f.stat().st_mtime).parent),
        "--extern",
        "thrum=" + str(sdk),
        "--extern",
        "glam=" + str(max(candidates, key=lambda f: f.stat().st_mtime)),
    ]
    sp.run(
        [
            "rustup",
            "run",
            "1.100.1",
            "rustc",
            "--edition=2024",
            "-O",
            *extra,
            source,
            "-o",
            exe,
        ],
        check=True,
    )
    return exe


def picture(name, frames, pads="tests/reconnect.json", sound=False):
    plan = OUT / (name + ".json")
    plan.write_text(json.dumps({"rate": 30, "frames": frames}))
    shot = OUT / (name + ".png")
    trace = OUT / (name + ".jsonl")
    args = [
        BIN,
        "--thrum-shot",
        shot,
        "--thrum-shot-size",
        "960x600",
        "--thrum-pad-script",
        pads,
        "--thrum-pad-trace",
        trace,
        "--thrum-capture-plan",
        plan,
    ]
    if sound:
        args.extend(["--thrum-listen", OUT / (name + ".wav")])
    print("Rendering", name, flush=True)
    result = sp.run(args, capture_output=True, text=True, check=False)
    if result.returncode:
        print(result.stderr, file=sys.stderr)
        result.check_returncode()
    if result.stderr:
        print(result.stderr)
    assert "did not play" not in result.stderr
    assert (
        "thrum: pad script " not in result.stderr
        and "thrum: pad trace" not in result.stderr
    )
    assert shot.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    return [json.loads(row) for row in trace.read_text().splitlines()]


def check_views():
    """Play one moment three times. Only the eye changed by the script should move."""
    original = json.loads((ROOT / "tests/onboard.json").read_text())
    rows = {}
    for alias, head, rear in (
        ("chase", False, False),
        ("driver", True, False),
        ("behind", True, True),
    ):
        script = json.loads(json.dumps(original))
        for step in script["steps"]:
            if not head and "RIGHT_SHOULDER" in step.get("buttons", []):
                step["buttons"].remove("RIGHT_SHOULDER")
            if not rear:
                step.get("axes", {}).pop("RIGHT_STICK_Y", None)
        path = OUT / (alias + "-pads.json")
        path.write_text(json.dumps(script))
        trace = picture(alias, 157, path)
        assert (
            any(
                "RIGHT_SHOULDER" in event.get("buttons", []) and event["pad"] == 2
                for event in trace
            )
            == head
        )
        assert (
            any(
                min(event.get("axes", [0.0])) < -0.83 and event["pad"] == 1
                for event in trace
            )
            == rear
        )
        # Ignore a narrow gutter where the two panes can affect bloom.
        rows[alias] = [
            sp.check_output(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-i",
                    OUT / (alias + ".png"),
                    "-vf",
                    f"crop=448:576:{offset}:12",
                    "-pix_fmt",
                    "rgb24",
                    "-f",
                    "rawvideo",
                    "-",
                ]
            )
            for offset in (10, 502)
        ]
    delta = lambda x, y: round(sum(abs(a - b) for a, b in zip(x, y)) / len(x), 6)
    report = {}
    for pair, controlled in [(("chase", "driver"), 1), (("driver", "behind"), 0)]:
        a, b = pair
        changed = [delta(rows[a][i], rows[b][i]) for i in [0, 1]]
        report[b] = {"controlled": controlled + 1, "mean_rgb_difference": changed}
        print("Camera change", a, b, changed, flush=True)
        assert changed[controlled] > 10.0 and changed[1 - controlled] < 2.0
    (ROOT / "evidence/seat-check.json").write_text(json.dumps(report, indent=2) + "\n")
    back = picture("return-to-seat", 192, "tests/onboard.json")
    assert any(
        "RIGHT_STICK_CLICK" in x.get("buttons", []) and x["pad"] == 2 for x in back
    )
    picture("instruments", 39, "tests/inside.json")
    picture("cockpit-corner", 57, "tests/inside.json")


def check_race():
    # compile_tool places the executable at OUT / "duel". Give its replay
    # a directory of its own so a fresh run and a repeated run both work.
    race = OUT / "duel-run"
    sp.run([compile_tool("duel", "tools/duel.rs"), race], check=True)
    frames = json.loads((race / "plan.json").read_text())["frames"]
    picture("results", frames, race / "pads.json", True)
    print("Inspect", OUT / "results.png")


if __name__ == "__main__":
    check_signature()
    sp.run([compile_tool("race-tests", "tests/racing.rs", "--test")], check=True)
    # Verify both pad acknowledgements, then a loss, a replacement, and a return to the toy box.
    check_views()
    first = picture("launch", 180, "tests/controllers.json", True)
    assert {row["pad"] for row in first if "rumble" in row} == {1, 2}
    with wave.open(str(OUT / "launch.wav"), "rb") as wav:
        assert wav.getnchannels() == 2 and wav.getframerate() == 48000
        assert wav.getnframes() == 6 * 48000 and any(wav.readframes(wav.getnframes()))
    look = picture("lift-tangerine", 51, "tests/bench.json")
    assert any(row["pad"] == 2 and max(row.get("axes", [0.0])) > 0.42 for row in look)
    picture("lift-grape", 147, "tests/bench.json")
    picture("test-done", 196, "tests/bench.json")
    unplug = picture("unplug", 145)
    assert any(not row.get("connected", True) and row["pad"] == 2 for row in unplug)
    after = picture("resume", 194)
    assert any(row["pad"] == 3 and "rumble" in row for row in after)
    assert all(
        row["pad"] != 2 for row in after if row["frame"] > 114 and "rumble" in row
    )
    picture("back", 264)
    taps = picture("quick-taps", 185, "tests/quick-taps.json")
    assert {row["pad"] for row in taps if "rumble" in row and row["frame"] < 40} == {
        1,
        2,
    }
    assert not any(row.get("axes", [0] * 6)[-1] for row in taps)
    from drive_check import confirm

    # A ready tap cannot move a car. The two idle players must receive
    # their joining pulse and no driving pulses. Compare with the same
    # dashboard under RT, where each pad must report driving feedback.
    assert not any(row["frame"] > 40 and "rumble" in row for row in taps)
    live = confirm([OUT / "quick-taps.png", OUT / "launch.png"], OUT / "launch.jsonl")
    assert min(live["driving_pulses"]) > 0, live
    sp.run(
        [
            BIN,
            "--thrum-shot",
            OUT / "solo.png",
            "--thrum-shot-size",
            "960x600",
            "--thrum-capture-plan",
            "tests/solo.json",
        ],
        check=True,
    )
    print("Both pads acknowledged, unplug and reassignment traced. Screenshots in", OUT)
    if "--race" in sys.argv:
        check_race()
