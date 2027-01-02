"""Run solo and shared starts through the shipping Mac input path.

Record real frames instead of assuming a connection or a ready pulse means
that someone could drive. Include an unplugged pad with a keyboard neighbour.
"""

import argparse
import json
import os
import subprocess as sp
import wave
from pathlib import Path

from drive_check import on_track
from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "Floor It.app/Contents/MacOS/floor-it"
RATE = 30
DRIVES = {
    # Two distinct picks, a held confirm released on the grid, both revving,
    # separate boost presses and a brake tap for each of the two cars.
    "right": ("D", "Right", "DPAD_RIGHT"),
    "left": ("A", "Left", "DPAD_LEFT"),
    "add": ("Digit2", "Digit2", "NORTH"),
    "ok": ("Space", "Enter", "SOUTH"),
    "drive": ("W", "Up", "RIGHT_TRIGGER"),
    "burn": ("Space", "K", "SOUTH"),
    "brake": ("Shift", "J", "LEFT_TRIGGER"),
    "horn": ("F", "L", "WEST"),
    "pause": ("P", "P", "START"),
    "escape": ("Escape", "Escape", None),
}
GESTURES = [
    [
        (1, 2, "add"),
        (3, 6, "right"),
        (9, 12, "left"),
        (17, 21, "ok"),
        (31, 35, "ok"),
        (43, 229, "drive"),
        (112, 155, "burn"),
        (167, 171, "left"),
        (191, 199, "brake"),
        (208, 212, "right"),
    ],
    [
        (7, 10, "right"),
        (23, 26, "ok"),
        (48, 229, "drive"),
        (130, 138, "horn"),
        (149, 173, "burn"),
        (185, 188, "right"),
        (193, 198, "brake"),
        (210, 214, "left"),
    ],
]
STILLS = [1, 13, 19, 28, 40, 81, 89, 113, 132, 147, 162, 183, 201, 220]
SOURCES = {"keys": (0, 0), "pads": (1, 2), "left": (1, 0), "right": (0, 1)}


def inputs(name):
    source = SOURCES.get(name, (0, 1))
    keys, steps = [], []
    for seat, pad in enumerate(source):
        moves = list(GESTURES[seat])
        if name == "escape" and seat == 0:
            # Holding Escape across Grid -> Pause must not immediately map
            # the very same press to Back and then Pause on the next tick.
            moves.extend([(72, 87, "escape"), (95, 110, "escape")])
        if name == "pause" and seat == 1:
            moves.append((72, 75, "pause"))
        if name in ("pause", "replace") and seat == 1:
            moves.append((95, 98, "pause"))
        if not pad:
            for start, end, action in moves:
                keys.append(
                    {
                        "at": start / RATE,
                        "for": (end - start) / RATE,
                        "key": DRIVES[action][seat],
                    }
                )
            continue
        # The Mac pad clock starts at observation 0 (asset warm-up).
        # A key held from the start of interval f is read at observation
        # f + 1. Connect the pads at zero and send their buttons then.
        previous = None
        for frame in range(STILLS[-1] + 1):
            if name == "replace" and frame == 72:
                steps.append({"frame": frame + 1, "pad": pad, "connected": False})
                pad = 3
                previous = None
            if name == "replace" and 72 <= frame < 88:
                continue
            active = [
                DRIVES[key][2] for start, end, key in moves if start <= frame < end
            ]
            if active == previous:
                continue
            previous = active
            axes = {trigger: 1 for trigger in active if trigger.endswith("TRIGGER")}
            steps.append(
                {
                    "frame": frame + int(frame > 0),
                    "pad": pad,
                    "axes": axes,
                    "buttons": [b for b in active if b not in axes],
                }
            )
    stop = STILLS[-1] + 1
    plan = {
        "rate": RATE,
        "frames": stop,
        "script": sorted(keys, key=lambda k: k["at"]),
        "cues": {str(i): ["discard"] for i in range(stop) if i not in STILLS},
    }
    return plan, sorted(steps, key=lambda s: s["frame"])


SOLO_FRAMES = [1, 11, 26, 72, 113, 146, 193]
# (Confirm the car and map, accelerate, boost). The final key is the
# alternate boost binding, handy for the same right hand as Return.
SOLO = {
    "wasd": ("Enter", "W", "Space"),
    "arrows": ("Enter", "Up", "Space"),
    "alternate": ("Space", "Up", "Enter"),
}


def solo_inputs(name):
    confirm, gas, boost = SOLO[name]
    stop = SOLO_FRAMES[-1] + 1
    return {
        "rate": RATE,
        "frames": stop,
        "script": [
            {"at": 0.19, "key": confirm, "for": 0.097},
            {"at": 0.68, "key": confirm, "for": 0.097},
            {"at": 1.11, "key": gas, "for": 5.51},
            {"at": 3.25, "key": boost, "for": 1.18},
            {"at": 5.5, "key": "F", "for": 0.097},
        ],
        "cues": {str(i): ["discard"] for i in range(stop) if i not in SOLO_FRAMES},
    }, []


def record(binary, root, name):
    here = root / name
    here.mkdir(exist_ok=True, parents=True)
    plan, steps = solo_inputs(name) if name in SOLO else inputs(name)
    stills = SOLO_FRAMES if name in SOLO else STILLS
    (here / "plan.json").write_text(json.dumps(plan))
    (here / "pads.json").write_text(json.dumps({"steps": steps}))
    args = [
        binary,
        "--thrum-fixed",
        here / "frames",
        "--thrum-shot-size",
        "960x600",
        "--thrum-capture-plan",
        here / "plan.json",
        "--thrum-listen",
        here / "sound.wav",
    ]
    log = here / "trace.jsonl"
    if steps:
        args += ["--thrum-pad-script", here / "pads.json", "--thrum-pad-trace", log]
    print("Starting", name, flush=True)
    sp.run(
        args,
        cwd=binary.parents[2] if binary.parent.name == "release" else ROOT,
        check=True,
    )
    pictures = {}
    for i, frame in enumerate(stills):
        file = here / "frames" / f"{i:04d}.png"
        with Image.open(file) as im:
            pictures[frame] = im.convert("RGB")
    if steps:
        events = [json.loads(line) for line in log.read_text().splitlines()]
        hits = [
            (x["frame"], x["pad"])
            for x in events
            if "rumble" in x and x["rumble"]["strength"] > 0.3
        ]
        print("At the wheels", hits[:15], flush=True)
    else:
        hits = []
    with wave.open(str(here / "sound.wav"), "rb") as wav:
        pcm = wav.readframes(wav.getnframes())
        assert len(pcm) > 0 and any(pcm)
    return pictures, hits, pcm


def difference(a, b):
    # Exclude instructions, player labels and the two boost gauges.
    return [
        round(
            sum(ImageStat.Stat(ImageChops.difference(a.crop(box), b.crop(box))).mean)
            / 3,
            3,
        )
        for box in [(24, 232, 451, 460), (504, 232, 931, 460)]
    ]


def solo_instruments(shot):
    # The solo car has a navy rank at top left and its own cream speedometer
    # at far right. In split screen that dial would belong to player two.
    w, h = shot.size

    def coverage(box, test):
        return round(
            sum(
                test(*box.getpixel((x, y)))
                for y in range(box.height)
                for x in range(box.width)
            )
            / (box.width * box.height),
            3,
        )

    def deep_blue(r, g, b):
        return r < 74 and 42 < b < 150 and g > r + 7 and b > g + 16

    rank = coverage(shot.crop((21, 20, 54, 51)), deep_blue)
    k = h * 1.08 * 0.981 / 1000
    cx, cy = round(w - 113 * k), round(h - 109 * k)
    half = round(53 * k)
    gauge = shot.crop((cx - half, cy - half, cx + half, cy + half))
    ivory = coverage(
        gauge,
        lambda r, g, b: r > 186 and g > 151 and b > 116 and r > g + 5 and g > b + 13,
    )
    x, y = cx - round(90 * 0.809 * k), cy + round(90 * 0.688 * k)
    gear = shot.crop((x - 8, y - 7, x + 8, y + 7))
    blue = coverage(
        gear, lambda r, g, b: r < 78 and b > 84 and b > g + 34 and g > r + 15
    )
    assert rank > 0.42 and ivory > 0.51 and blue > 0.42, (rank, ivory, blue)
    return dict(rank=rank, dial=ivory, gear=blue)


def solo_starts(binary, root):
    report = {}
    for name in SOLO:
        shots, _, pcm = record(binary, root, name)
        end = root / name / "frames" / f"{len(SOLO_FRAMES) - 1:04d}.png"
        hud = solo_instruments(shots[SOLO_FRAMES[-1]])
        on_track(end, solo=True)
        try:
            on_track(end)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{name} unexpectedly started a split race")
        if name == "wasd":
            reference, sound = shots, pcm
        same = all(
            not ImageChops.difference(shot, reference[f]).getbbox()
            for f, shot in shots.items()
        )
        moved = ImageChops.difference(shots[146], shots[193]).crop((234, 212, 726, 503))
        movement = round(sum(ImageStat.Stat(moved).mean) / 3, 3)
        report[name] = dict(
            hud=hud, same_frames=same, same_audio=pcm == sound, movement=movement
        )
        print(name, report[name], flush=True)
        assert movement > 3 and same and pcm == sound, report[name]
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=APP)
    parser.add_argument("--out", type=Path, default=ROOT / "target/checks/inputs")
    args = parser.parse_args()
    os.environ["THRUM_OFFLINE"] = "1"
    os.environ.pop("FLOOR_PREVIEW", None)
    os.environ.pop("FLOOR_AUTODRIVE", None)
    root = args.out.resolve()
    data = {
        name: record(args.binary.resolve(), root, name)
        for name in (*SOURCES, "pause", "replace", "escape")
    }
    pictures, _, pcm = data["keys"]
    report = {}
    for name, (shots, hits, sound) in data.items():
        drift = {
            f: difference(pictures[f], shots[f]) for f in [147, 162, 183, 201, 220]
        }
        hud = on_track(root / name / "frames" / f"{len(STILLS) - 1:04d}.png")
        print(name, drift, "same sound", sound == pcm, "HUD", hud)
        report[name] = {
            "delta": drift,
            "pulses": hits,
            "hud": hud,
            "same_audio": sound == pcm,
        }
    for name, pads in SOURCES.items():
        test = report[name]
        assert max(max(d) for d in test["delta"].values()) < 2, test
        assert test["same_audio"], test
        assert {p for _, p in test["pulses"]} == set(pads) - {0}, test
    assert {p for _, p in report["replace"]["pulses"]} == {3}
    # Compare against a manual pause on a live pad, not a still image.
    # This catches a bad resume even if the frame happens to look paused.
    for variant in ["replace", "escape"]:
        after = {
            f: difference(data["pause"][0][f], data[variant][0][f])
            for f in [147, 162, 183, 201, 220]
        }
        print(f"{variant} vs pause", after)
        assert max(max(d) for d in after.values()) < 2, after
        report[variant]["vs_pause"] = after
    report["solo"] = solo_starts(args.binary.resolve(), root)
    (root / "summary.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
