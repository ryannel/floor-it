"""Compare the released game running two raw, 60 Hz, two-seat pad scripts.
Only X and the duration of a press on A differ. Both halves must stay put
through those X taps and respond to A at the same time. Leave the first
take intact for visual review. Use --dev for a local development build.
"""

import json
import shutil
import subprocess as sp
import sys
import tempfile
from hashlib import sha256
from pathlib import Path

import numpy as np
from driving_clip import compare
from PIL import Image
from record import BIN, ROOT, take

review = ROOT / "docs/game-reviews/2027-01-01-house"
dev = "--dev" in sys.argv
folder = ROOT / "target" / ("inputs-dev" if dev else "inputs")
folder.mkdir(exist_ok=True, parents=True)
base = ROOT / "tests/driving.json"
original = json.loads(base.read_text())["steps"]
frames = 561
rate = 60
other = []
for s in original:
    if s["frame"] in (262, 263, 271, 272, 337, 338):
        continue
    f = {377: 546, 549: 414}.get(s["frame"], s["frame"])
    other.append(dict(s, frame=f))
other.sort(key=lambda s: s["frame"])


def play(inputs, out):
    out.mkdir(exist_ok=True, parents=True)
    (out / "pads.json").write_text(json.dumps({"steps": inputs}))
    (out / "plan.json").write_text(json.dumps({"rate": rate, "frames": frames}))
    sound = take(out, out / "frames", frames, rate, "960x564")
    log = [
        json.loads(line) for line in (out / "readings.jsonl").read_text().splitlines()
    ]
    events = [
        (e["pad"], e["frame"], round(e["rumble"]["strength"], 3))
        for e in log
        if "rumble" in e
    ]
    taps = [(e["pad"], e["frame"]) for e in log if "WEST" in e.get("buttons", [])]
    assert taps == ([(1, 262), (1, 271), (2, 337)] if inputs is original else [])
    burst = [(i, f) for i, f, v in events if v == 0.63]
    assert burst == [(1, 374), (2, 411)], events
    # The first marked lip and its landing must survive the steering change.
    for seat in (1, 2):
        takeoff = [f for i, f, v in events if i == seat and v == 0.229]
        landed = [f for i, f, v in events if i == seat and v == 0.526]
        assert (
            len(takeoff) == len(landed) == 1 and 338 <= takeoff[0] < landed[0] < 449
        ), events
    return sound, events


def clip(run, sound, out):
    first = 199
    end = 537
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-framerate",
            str(rate),
            "-start_number",
            str(first),
            "-i",
            run / "frames/%04d.png",
            "-ss",
            str(first / rate),
            "-i",
            sound,
            "-frames:v",
            str(end - first),
            "-t",
            str((end - first) / rate),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "15",
            "-threads",
            "3",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            out,
        ],
        check=True,
    )
    info = json.loads(
        sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", out])
    )
    video, audio = info["streams"]
    assert int(video["nb_frames"]) == end - first and audio["channels"] == 2
    assert abs(float(video["duration"]) - float(audio["duration"])) < 0.03


with tempfile.TemporaryDirectory(dir=folder, prefix="pair-") as tmp:
    primary = Path(tmp) / "original"
    changed = Path(tmp) / "changed"
    sound, events = play(original, primary)
    _, alternate = play(other, changed)
    assert events == alternate
    errors = []
    identical = 0
    worst = 0.0
    for i in range(frames):
        source = primary / f"frames/{i:04}.png"
        sample = changed / f"frames/{i:04}.png"
        if source.read_bytes() == sample.read_bytes():
            identical += 1
            continue
        with Image.open(source) as a, Image.open(sample) as b:
            delta = np.abs(
                np.array(a.convert("RGB"), np.float32)
                - np.array(b.convert("RGB"), np.float32)
            )
        worst = max(worst, float(delta.mean()))
        if delta.max() == 0:
            identical += 1
        if delta.mean() > 0.9 or np.mean(delta > 24) > 0.008:
            errors.append(i)
    print(
        "Both panes",
        identical,
        "identical frames of",
        frames,
        "max mean RGB difference",
        worst,
        "failed",
        errors[:10],
        flush=True,
    )
    assert not errors
    for run, name in [(primary, "taps"), (changed, "held")]:
        for source in ["readings.jsonl", "pads.json", "frames.json"]:
            shutil.copyfile(run / source, folder / f"{name}-{source}")
    clip(primary, sound, folder / "after.mp4")
    out = folder if dev else ROOT / "evidence"
    out.mkdir(exist_ok=True)
    receipt = {
        "app_sha256": sha256(BIN.read_bytes()).hexdigest(),
        "frames": frames,
        "rate": rate,
        "taps_at": [262, 271, 337],
        "boost_frames": [373, 410],
        "original_hold_frames": [4, 139],
        "other_hold_frames": [173, 4],
        "identical_rgb_frames": identical,
        "worst_mean_rgb_error": worst,
        "pulses": events,
        "comparison_sha256": compare(folder / "after.mp4"),
        "clip_sha256": sha256((folder / "after.mp4").read_bytes()).hexdigest(),
    }
    (out / "input-proof.json").write_text(json.dumps(receipt, indent=2) + "\n")
    if not dev:
        review.mkdir(exist_ok=True, parents=True)
        for file in (
            "after.mp4",
            "driving.mp4",
            "taps-readings.jsonl",
            "held-readings.jsonl",
            "held-pads.json",
        ):
            shutil.copyfile(folder / file, review / file)
        shutil.copyfile(out / "input-proof.json", review / "input-proof.json")
