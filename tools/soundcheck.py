"""Offline audio print from the actual game binary and Xbox inputs, no audio device.
The pad and clock scripts are ordinary Thrum plans. Leave them beside the two-channel mix.
"""

import argparse
import json
import os
import subprocess as sp
import tempfile
import wave
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "target/listening"
SIGNED = ROOT / "Floor It.app/Contents/MacOS/floor-it"


@lru_cache(maxsize=1)
def pilot():
    from verify import compile_tool

    return compile_tool("audio_drive", "tools/duel.rs")


class Run:
    def __init__(self):
        self.events = []
        self.time = 0
        self.add(0, 1)
        self.add(0, 2)
        self.tap(1, 1, "NORTH", 1)

    def add(self, frame, pad, *buttons, **axes):
        self.events.append(
            {"frame": frame, "pad": pad, "buttons": list(buttons), "axes": axes}
        )

    def tap(self, frame, pad, button, n=2):
        self.add(frame, pad, button)
        self.add(frame + n, pad)

    def boost(self, frame, pad):
        self.tap(frame, pad, "SOUTH", 1)

    def axis(self, frame, end, pad, name, value):
        self.add(frame, pad, **{name: value})
        self.add(end, pad)

    def select(self, course=0, pair=(0, 1)):
        for p, (toy, initial) in enumerate(zip(pair, (0, 1), strict=True), start=1):
            if toy // 3 != initial // 3:
                self.tap(18, p, "DPAD_DOWN")
            for i in range((toy - initial) % 3):
                self.tap(3 + i * 5, p, "DPAD_RIGHT")
        self.tap(32, 1, "SOUTH")
        self.tap(36, 2, "SOUTH")
        for i in range(course):
            self.tap(41 + i * 5, 1, "DPAD_RIGHT")
        self.tap(66, 1, "SOUTH")
        self.time = 160

    def race(self, course, pair):
        """Use a real two-seat drive, including a split, for listening.
        The old script released the throttle at the end of the count.
        Only controller samples go to the app. No poses are supplied.
        """
        binary = pilot()
        OUT.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=OUT) as temp:
            sp.run(
                [binary, temp, str(course), "audio", *map(str, pair)],
                check=True,
                stdout=sp.DEVNULL,
            )
            root = Path(temp)
            frames = json.loads((root / "plan.json").read_text())["frames"]
            self.events = json.loads((root / "pads.json").read_text())["steps"]
            for pad in [1, 2]:
                steps = [e for e in self.events if e["pad"] == pad and e["frame"] > 205]
                assert any(e["axes"]["RIGHT_TRIGGER"] > 0.7 for e in steps), pad
                assert any(abs(e["axes"]["LEFT_STICK_X"]) > 0.17 for e in steps), pad
        return frames

    def bench(self):
        self.axis(3, 6, 1, "RIGHT_TRIGGER", 1.0)
        for toy in range(6):
            start = toy * 204 + 10
            if toy:
                self.tap(start, 1, "RIGHT_SHOULDER")
            self.axis(start + 9, start + 12, 1, "RIGHT_TRIGGER", 1.0)
            self.tap(start + 35, 1, "NORTH")
            self.tap(start + 54, 1, "SOUTH", 76)
            self.axis(start + 147, start + 150, 1, "RIGHT_TRIGGER", 1.0)
        return 1239

    def save(self, out, n):
        out.mkdir(exist_ok=True, parents=True)
        a = sorted(self.events, key=lambda v: (v["frame"], v["pad"]))
        assert len(a) == len({(v["frame"], v["pad"]) for v in a})
        (out / "pads.json").write_text(json.dumps({"steps": a}, indent=2) + "\n")
        (out / "clock.json").write_text(json.dumps({"rate": 30, "frames": n}) + "\n")


def capture(binary, folder, n, output="mix", only=None, env=None):
    target = folder / (output + ".wav")
    args = [
        binary,
        "--thrum-capture-plan",
        folder / "clock.json",
        "--thrum-pad-script",
        folder / "pads.json",
        "--thrum-listen",
        target,
    ]
    if only:
        args.extend(["--thrum-listen-only", only])
    variables = {**os.environ, "THRUM_OFFLINE": "1", **(env or {})}
    variables.pop("FLOOR_PREVIEW", None)
    result = sp.run(
        args,
        cwd=binary.parents[2] if binary.parent.name == "debug" else ROOT,
        capture_output=True,
        check=False,
        text=True,
        env=variables,
    )
    log = result.stdout + result.stderr
    (folder / (output + ".log")).write_text(log)
    if result.returncode or any(
        s in log
        for s in [
            "did not play",
            "thrum: pad script",
            "out of range",
            "mix sound table is full",
            "is not heard",
            "recording was not loaded",
        ]
    ):
        raise RuntimeError(log[-1004:])
    with wave.open(str(target), "rb") as w:
        assert w.getframerate() == 48000 and w.getnchannels() == 2
        assert abs(w.getnframes() - n * 1600) < 1601
    print(target.relative_to(ROOT), flush=True)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=SIGNED)
    parser.add_argument("--name", default="live")
    parser.add_argument(
        "--run", choices=("race", "bench", "both", "rooms"), default="both"
    )
    parser.add_argument("--course", type=int, default=0)
    parser.add_argument("--pair", nargs=2, type=int, default=(0, 1))
    args = parser.parse_args()
    base = OUT / args.name
    if args.run in ("race", "both", "rooms"):
        for i in range(5) if args.run == "rooms" else [args.course]:
            r = Run()
            folder = base / f"race{i}"
            n = r.race(i, args.pair)
            r.save(folder, n)
            capture(args.binary, folder, n)
    if args.run in ("bench", "both"):
        r = Run()
        n = r.bench()
        r.save(base / "bench", n)
        capture(args.binary, base / "bench", n)


if __name__ == "__main__":
    main()
