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
    return {"channels": record, "rate": SR, "frames": len(data), "residual": error}


def stems(binary=SIGNED, name="stems", repeat=False):
    folder = OUT / name
    if not repeat:
        r = Run()
        frames = r.race(0, (0, 1))
        r.save(folder, frames)
        for title, only in (("Mix", None), *CHANNELS):
            capture(binary, folder, frames, title, only)
    report = check(folder)
    report["input"] = digest(folder / "pads.json")
    report["executable"] = digest(binary)
    report_file = folder / "print.json"
    if repeat:
        assert json.loads(report_file.read_text()) == report, "print or inputs changed"
    else:
        report_file.write_text(json.dumps(report, indent=2) + "\n")
    for title, entry in report["channels"].items():
        assert entry["peak_db"] > -49.0, (title, entry)
        assert entry["peak_db"] < -0.5, (title, entry)
    assert report["residual"]["rms_db"] < -86.0
    return folder


def twins(binary=SIGNED, name="twins", repeat=False):
    """Test a shared TV and a single speaker when both drivers pick the same toy."""
    summaries = []
    for toy in range(6):
        folder = OUT / name / str(toy)
        if not repeat:
            r = Run()
            r.save(folder, r.race(0, (toy, toy)))
        frames = json.loads((folder / "clock.json").read_text())["frames"]

        def listen(title, layer=None, folder=folder, n=frames):
            if not repeat:
                capture(binary, folder, n, title, layer)
            with wave.open(str(folder / (title + ".wav")), "rb") as wav:
                assert wav.getnchannels() == 2 and wav.getframerate() == SR
                samples = np.frombuffer(wav.readframes(wav.getnframes()), dtype="<i2")
            # Leave out the stereo-only tray and tail.
            return (
                samples.reshape(-1, 2)[round(3.65 * SR) : round(22.32 * SR)] / 32768.0
            )

        mix = listen("Mix")
        stereo = levels(mix)
        mono = levels(np.repeat(mix.mean(axis=1, keepdims=True), 2, axis=1))
        difference = round(stereo["k_db"] - mono["k_db"], 2)
        assert abs(difference) < 1.5 and stereo["peak_db"] < -0.5
        row = {
            "toy": toy,
            "peak_db": stereo["peak_db"],
            "stereo_k_db": stereo["k_db"],
            "mono_k_db": mono["k_db"],
            "loss_db": difference,
        }
        for i in [0, 1]:
            motor = listen(f"Driver {i + 1}", f"layer[{i}]:drive")
            near, far = [float(db(rms(motor[:, j]))) for j in (i, 1 - i)]
            assert near > -40.0 and 5.0 < near - far < 9.0, (toy, i, near, far)
            row[f"p{i + 1}_separation_db"] = round(near - far, 2)
        print(row)
        summaries.append(row)
    report = {"sha256": digest(binary), "same_toy": summaries}
    output = OUT / name / "twins.json"
    if repeat:
        assert json.loads(output.read_text()) == report, "game or printed mix changed"
    else:
        output.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--binary", type=Path, default=SIGNED)
    p.add_argument("--name")
    p.add_argument(
        "--twins",
        action="store_true",
        help="Print each same-car pairing and its two separate motors.",
    )
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    if args.twins:
        twins(args.binary, args.name or "twins", args.check)
    else:
        stems(args.binary, args.name or "stems", args.check)
