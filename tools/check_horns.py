"""Print two Xbox pads through Thrum and check separation, timing, holds, and garage controls."""

from pathlib import Path
import argparse
import json

import numpy as np
from scipy.io import wavfile

from soundcheck import ROOT, OUT, SIGNED, Run, capture
from soundkit import SR, db, digest, rms


def tape():
    s = Run()
    for p in (1, 2):
        s.axis(6, 36, p, "LEFT_TRIGGER", 0.79)  # tray
    s.axis(48, 50, 1, "RIGHT_TRIGGER", 1.0)
    s.axis(58, 62, 1, "RIGHT_STICK_Y", 1.0)  # bench owner only
    s.axis(58, 62, 2, "RIGHT_STICK_Y", 1.0)
    s.tap(91, 1, "EAST")
    s.tap(98, 1, "WEST")  # The box only previews a horn on LT.
    s.tap(108, 1, "SOUTH")
    s.tap(113, 2, "SOUTH")
    s.tap(122, 1, "SOUTH")
    for p in (1, 2):
        s.tap(137, p, "WEST", 1)  # one frame on the grid
        s.tap(243, p, "WEST", 52)  # hold well after release of the audio
        s.tap(305, p, "WEST", 1)
    return s, 343


def windows(x):
    # Collect short bursts within one car's gesture, e.g. Button's two notes.
    blocks = x[: len(x) // 240 * 240].reshape(-1, 240, 2)
    loud = np.sqrt(np.mean(blocks**2, axis=(1, 2)))
    indices = np.flatnonzero(loud > 0.004)
    groups = np.split(indices, np.where(np.diff(indices) > 61)[0] + 1)
    for group in groups:
        if len(group):
            a = group.min() * 240
            b = (group.max() + 1) * 240
            y = x[a:b]
            balance = round(float(db(rms(y[:, 0]) / max(1e-10, rms(y[:, 1])))), 2)
            yield [round(float(a / SR), 4), round(float((b - a) / SR), 4), balance]


def check(binary, folder):
    s, n = tape()
    s.save(folder, n)
    out = {}
    for k in ("button", "parcel", "mix"):
        path = capture(
            binary, folder, n, k, ("course/horn_" + k if k != "mix" else None)
        )
        sr, u = wavfile.read(path)
        assert sr == SR
        x = u.astype(float) / 32768.0
        out[k] = dict(peak_db=round(float(db(abs(x).max())), 2), sha256=digest(path))
        if k == "mix":
            assert out[k]["peak_db"] < -0.5
            continue
        hits = list(windows(x))
        print(k, hits, flush=True)
        starts = [6] + ([58] if k == "button" else []) + [137, 243, 305]
        assert len(hits) == len(starts), hits
        for (start, dur, pan), i in zip(hits, starts):
            assert abs(start - i / 30.0) < 0.074, (start, i)
            assert 0.27 < dur < 0.9
            assert (
                abs(pan) < 0.2 if i == 58 else (pan > 1 if k == "button" else pan < -1)
            )
        out[k]["start_duration_left_minus_right_db"] = hits
    out["binary"] = digest(binary)
    (folder / "horns.json").write_text(json.dumps(out, indent=2) + "\n")
    print("Both pads, garage, countdown, holds and re-taps passed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--binary", type=Path, default=SIGNED)
    p.add_argument("--folder", type=Path, default=OUT / "horns")
    args = p.parse_args()
    check(args.binary.resolve(), args.folder.resolve())
