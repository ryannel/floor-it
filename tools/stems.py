"""An edit-ready split of the game mix using Thrum's folder solo.
Every stem must have the same start, length and clock as the master, and the
sum is checked after PCM rounding. The short demo never needs an audio device.
"""

import argparse
import json
import wave
from pathlib import Path

import numpy as np
from soundcheck import OUT, SIGNED, Run, capture
from soundkit import SR, db, digest, rms, weight

CHANNELS = (
    ("Motors", "motors/"),
    ("Running gear", "contact/"),
    ("Room", "roomsound/"),
    ("Course", "course/"),
    ("Signals", "sounds/"),
    ("Music", "music/"),
)


def levels(x):
    return {
        "rms_db": round(float(db(rms(x))), 3),
        "k_db": round(float(db(rms(weight(x)))) - 0.691 + 3.0103, 3),
        "peak_db": round(float(db(np.max(abs(x)))), 2),
    }


def check(folder, channels=CHANNELS):
    record = {}
    for title, _ in (("Mix", None), *channels):
        filename = folder / (title + ".wav")
        with wave.open(str(filename), "rb") as wav:
            assert (
                wav.getframerate() == SR
                and wav.getnchannels() == 2
                and wav.getsampwidth() == 2
            )
            samples = np.frombuffer(
                wav.readframes(wav.getnframes()), dtype="<i2"
            ).reshape(-1, 2)
        data = samples.astype(float) / 32768.0
        if title == "Mix":
            mix = data
            result = data.copy()
        else:
            assert len(data) == len(mix)
            result -= data
        record[title] = {
            "file": filename.name,
            "sha256": digest(filename),
            **levels(data),
        }
        print(title, levels(data), flush=True)
    error = levels(result)
    print("Sum error", error, flush=True)
    return dict(channels=record, rate=SR, frames=len(data), residual=error)


def stems(binary=SIGNED, name="stems", repeat=False):
    folder = OUT / name
    r = Run()
    frames = r.race(0, (0, 1))
    r.save(folder, frames)
    if not repeat:
        for title, only in (("Mix", None), *CHANNELS):
            capture(binary, folder, frames, title, only)
    report = check(folder)
    report["input"] = digest(folder / "pads.json")
    report["executable"] = digest(binary)
    (folder / "print.json").write_text(json.dumps(report, indent=2) + "\n")
    for title, entry in report["channels"].items():
        assert entry["peak_db"] > -49.0, (title, entry)
        assert entry["peak_db"] < -0.5, (title, entry)
    assert report["residual"]["rms_db"] < -86.0
    return folder


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--binary", type=Path, default=SIGNED)
    p.add_argument("--name", default="stems")
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    stems(args.binary, args.name, args.check)
