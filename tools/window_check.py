"""Film a few pictures of actual AppKit play on Thrum's unattended display.

Both drivers confirm with one-frame taps, feed in throttle on the grid and
boost separately. The short check uses two scripted controllers. For the
long checks the game's drivers take over both sticks when the flag drops.
Use --full to inspect the route or --pace to time the same drive with no
picture requests between the grid and the last on-track check. Pass
--solo to leave the second seat to the computer and use one camera.
"""

from pathlib import Path
import json
import os
import subprocess as sp
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT.parents[1] / "thrum-studio/engine/scripts"
sys.path.insert(0, str(SCRIPTS))
import background_launch
import sdk_outside_game as sdk
import lease_build
from drive_check import confirm
from hashlib import sha256


def driving(log):
    progress = [
        [float(n) for n in line.split()[1:]]
        for line in log.read_text().splitlines()
        if line.startswith("floor-drive ")
    ]
    if not progress or any(len(row) != 5 or row[1:3] != [0, 8] for row in progress):
        raise ValueError(f"Expected eight cars on Pillow Fort. Got {progress}")
    return progress


def run(full):
    scratch = ROOT / "target"
    scratch.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=scratch, prefix="native-proof-"))
    exe = ROOT / "Floor It.app/Contents/MacOS/floor-it"
    if "--dev" in sys.argv:
        exe = ROOT / "target/debug/floor-it"
    if "--binary" in sys.argv:
        exe = Path(sys.argv[sys.argv.index("--binary") + 1]).resolve(strict=True)
    print(out, flush=True)
    (out / "slots").mkdir()
    env = lease_build.guard(os.environ.copy(), out / "builds.jsonl")
    assert background_launch.requested(env)
    pace = "--pace" in sys.argv
    solo = "--solo" in sys.argv
    pads = {1} if solo else {1, 2}
    env.pop("FLOOR_AUTODRIVE", None)
    if full or pace:
        env["FLOOR_AUTODRIVE"] = "1"
    if "--profile" in sys.argv:
        env["THRUM_PROFILE_OUTPUT"] = str(out)
        env["THRUM_PROFILE_DETAIL"] = "frames"
        env["THRUM_REPORT"] = "1"
    log = out / "test.log"
    witness = out / "pid.txt"
    trace = out / "trace.jsonl"
    args = [
        exe,
        "--thrum-proof-window",
        out,
        "--thrum-window-witness",
        witness,
        "--thrum-slot-directory",
        out / "slots",
        "--thrum-pad-script",
        ROOT / "tests" / ("solo-taps.json" if solo else "window-taps.json"),
        "--thrum-pad-trace",
        trace,
        "--thrum-sound",
        "off",
    ]
    points = "480x270"
    if "--points" in sys.argv:
        points = sys.argv[sys.argv.index("--points") + 1]
        args.extend(["--thrum-proof-points", points])
    size = [int(a) for a in points.split("x")]
    records = {}
    with sdk.window_process(log, args, out, env, witness) as child:

        def opened():
            if child.poll() is not None:
                raise RuntimeError(log.read_text())
            return sdk.current_pid(witness)

        sdk.wait_for(opened, "native window", timeout=60)
        opened_at = first = time.monotonic()
        # Pillow Fort now runs two 42–50 s laps plus the starting countdown.
        # The timed interval must end while both players are still driving.
        checkpoints = [(0, "start"), (3.0, "grid"), (5.8, "race"), (9, "alarm")]
        if pace:
            checkpoints = [(0, "start"), (3.0, "grid"), (70, "home")]
        elif full:
            checkpoints.extend(
                [
                    (12, "ruler"),
                    (17, "video"),
                    (24, "space"),
                    (30, "crossing"),
                    (36, "blocks"),
                    (42, "lap"),
                    (48, "snooze"),
                    (56, "cat"),
                    (63, "return"),
                    (70, "home"),
                    (96, "results"),
                ]
            )
        last = None
        for elapsed, name in checkpoints:
            if name == "grid":
                # The initial loading screen advances submission numbers while the
                # game clock is still stopped. Time the drive from its first tick.
                def playing():
                    if child.poll() is not None:
                        raise RuntimeError(log.read_text())
                    for row in reversed(witness.read_bytes().splitlines(keepends=True)):
                        if row.startswith(b"picture ") and row.endswith(b"\n"):
                            return json.loads(row[8:])["game_tick"] > 0
                    return False

                sdk.wait_for(playing, "first game tick", timeout=60)
                first = time.monotonic()
                print("Observed play after", round(first - opened_at, 3), "s", flush=True)
            time.sleep(max(0, first + elapsed - time.monotonic()))
            doc = sdk.capture(out, name, child)
            extent = json.loads((out / "window.json").read_text())
            assert extent["points"] == size, extent
            assert extent["backing"] == doc["capture_extent"] == doc["drawable"], (
                extent,
                doc["capture_extent"],
            )
            records[name] = {
                k: doc[k]
                for k in (
                    "submission",
                    "tick",
                    "observed_seconds",
                    "encode_cpu_ms",
                    "rgba_sha256",
                )
            }
            print(
                name,
                {
                    k: doc[k]
                    for k in [
                        "capture_extent",
                        "adapter",
                        "submission",
                        "observed_seconds",
                        "tick",
                    ]
                },
                flush=True,
            )
            if last:
                assert (
                    doc["submission"] > last["submission"]
                    and doc["tick"] >= last["tick"]
                    and doc["rgba_sha256"] != last["rgba_sha256"]
                )
            last = doc
            if name == "grid":
                events = [json.loads(row) for row in trace.read_text().splitlines()]
                confirmed = {r["pad"] for r in events if "rumble" in r and r["frame"] < 40}
                if confirmed != pads:
                    raise ValueError(f"Expected confirmation from {pads}, got {confirmed}")
            if (pace and name == "grid") or (full and name == "alarm"):
                # Catch a menu or field mismatch before spending a minute timing it.
                # This reads a short log, without interrupting play for a capture.
                # Heavy GPU work can delay the first on-track report. Follow
                # the game clock instead of treating a late frame as a bad grid.
                def at_speed():
                    if child.poll() is not None:
                        raise RuntimeError(log.read_text())
                    return any(
                        row.startswith("floor-drive ") and row.endswith("\n")
                        for row in log.read_text().splitlines(keepends=True)
                    )

                sdk.wait_for(at_speed, "first five seconds on track", timeout=25)
                driving(log)
    proof = confirm(
        [out / (key + ".png") for key in records if key not in {"start", "results"}],
        trace,
        full or pace,
        solo=solo,
    )
    if full or pace:
        progress = driving(log)
        if min(progress[-1][3:3+len(pads)]) < (1.8 if full and not pace else 1.25):
            raise ValueError(f"Drivers must be well into lap two. Got {progress}")
        proof["progress_seconds_course_field_laps"] = progress
    dt = lambda key: records["home" if full or pace else "alarm"][key] - records["grid"][key]
    rate = dt("submission") / dt("observed_seconds")
    report = dict(
        adapter=doc["adapter"],
        points=size,
        pixels=extent["backing"],
        measured_fps=rate,
        seconds_to_observed_play=round(first - opened_at, 3),
        proof=proof,
        app_sha256=sha256(exe.read_bytes()).hexdigest(),
        profile="--profile" in sys.argv,
        uninterrupted=pace,
        development="--dev" in sys.argv or "--binary" in sys.argv,
        observations=records,
        audio=False,
        players=len(pads),
        controllers=("one scripted gamepad" if solo else "two scripted gamepads")
        + (" with computer drivers after green" if full or pace else ""),
    )
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(
        "Mean submissions per second between the grid and the last on-track check",
        round(rate, 2),
    )
    print("Inspect the captured pictures in", out, flush=True)


if __name__ == "__main__":
    os.environ.update(THRUM_OFFLINE="1", THRUM_HOME=str(ROOT / ".thrum"))
    if "--child" not in sys.argv:
        cmd = [
            sys.executable,
            SCRIPTS / "background_launch.py",
            "--limit",
            "225",
            "--",
            sys.executable,
            Path(__file__).resolve(),
            "--child",
            *sys.argv[1:],
        ]
        sp.run(cmd, check=True, env={**os.environ, "THRUM_BACKGROUND": "1"})
    else:
        run("--full" in sys.argv)
