"""Sample the traffic lift independently of hills, camera look and vehicle motion.
Re-use the game's actual passes in both seats. Frame dt is idealised, with
the same implicit pick-up as the SDK's default Spring::toward.
"""

import math
import subprocess as sp
import tempfile
from pathlib import Path

import numpy as np
from verify import ROOT, compile_tool


def spring(heights, rate, settle):
    pos = heights[0]
    speed = 0.0
    dt = 1.0 / rate
    omega = 5.8 / settle
    decay = math.exp(-omega * dt)
    response = []
    for target in heights:
        offset = pos - target
        drive = speed + omega * offset
        speed = (speed - omega * drive * dt) * decay
        pos = target + (offset + drive * dt) * decay
        response.append(pos)
    return np.asarray(response)


def change(lift, frames, mask):
    return abs(lift[frames:] - lift[:-frames])[mask]


def measure(traces, rate):
    original = []
    actual = []
    span = rate // 10
    for series in traces:
        time, height, lift = series[:: (120 // rate)].T
        # Compare points on the ground, at least one second into the run.
        valid = (time[:-span] > 1) & (height[span:] == 0) & (height[:-span] == 0)
        original.extend(change(lift * (1.88 / 0.58), span, valid))
        actual.extend(change(spring(lift, rate, 0.51), span, valid))
    for label, sample in [("instant", original), ("spring", actual)]:
        p95, p99, peak = np.percentile(sample, [95, 99, 100])
        print(
            f"{rate:>3} Hz   {label:<8} {len(sample):>6}     {p95:.3f}   {p99:.3f}   {peak:.3f}"
        )
    # Comparing the same passes also avoids a low reading on a deserted track.
    assert max(original) > 1.0
    assert np.percentile(actual, 95) < 0.4 * np.percentile(original, 95)
    assert max(actual) < 0.32


def main():
    duel = compile_tool("camera-replay", "tools/duel.rs")
    shots = []
    with tempfile.TemporaryDirectory(dir=ROOT / "target", prefix="camera-") as tmp:
        for i in range(5):
            out = Path(tmp) / str(i)
            sp.run([duel, out, str(i), "tour", "camera"], stdout=sp.DEVNULL, check=True)
            data = np.loadtxt(out / "lift.csv", delimiter=",", skiprows=1)
            for seat in (0, 1):
                shots.append(data[data[:, 0] == seat, 1:])
    print(
        "Traffic lift only. Same 10 seat paths. Grounded endpoints. Game units per 100 ms."
    )
    print(
        "Instant is the original 1.88-unit lift. Spring uses the current target and 0.51 s response."
    )
    print("Model, not physical screen latency or camera travel on an actual Mac.")
    print("Cadence  Model    Samples     P95     P99     Max")
    for rate in [20, 30, 60, 120]:
        measure(shots, rate)


if __name__ == "__main__":
    main()
