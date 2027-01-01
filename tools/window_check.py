"""Film a few pictures of actual AppKit play on Thrum's unattended display.

Both drivers confirm with one-frame taps, feed in throttle on the grid and
boost separately. This native timing check uses two scripted controllers.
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
    if "--profile" in sys.argv:
        env["THRUM_PROFILE_OUTPUT"] = str(out)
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
        ROOT / "tests/window-taps.json",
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
        first = time.monotonic()
        # Pillow Fort now runs two 42–50 s laps plus the starting countdown.
        # The timed interval must end while both players are still driving.
        checkpoints = [(0, "start"), (3.0, "grid"), (5.8, "race"), (9, "alarm")]
        if full:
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
            if name == "race":
                events = [json.loads(row) for row in trace.read_text().splitlines()]
                assert {
                    r["pad"] for r in events if "rumble" in r and r["frame"] < 40
                } == {1, 2}, events
    proof = confirm(
        [out / (key + ".png") for key in records if key not in {"start", "results"}],
        trace,
        full,
    )
    dt = lambda key: records["home" if full else "alarm"][key] - records["grid"][key]
    rate = dt("submission") / dt("observed_seconds")
    report = dict(
        adapter=doc["adapter"],
        points=size,
        pixels=extent["backing"],
        measured_fps=rate,
        proof=proof,
        app_sha256=sha256(exe.read_bytes()).hexdigest(),
        profile="--profile" in sys.argv,
        development="--dev" in sys.argv or "--binary" in sys.argv,
        observations=records,
        audio=False,
        controllers="two scripted gamepads",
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
