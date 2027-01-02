"""Meter a rolling race on the same timeline as its controller and audio files.

A test pair holds the pedal and follows the road, first without boost
then using it. Keep the pads, laps and 30 Hz tach readings for listening.
"""

import csv
import itertools
from pathlib import Path
import statistics
import subprocess as sp
import sys

from verify import ROOT, compile_tool

BOX = [
    "Button",
    "Special Delivery",
    "Red Racer",
    "Grape Stomper",
    "Tangerine",
    "Top Dog",
]
SAMPLE = 68  # even the fastest pair is still racing
RATE = 30


def read(path):
    with path.open() as f:
        return [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]


def write(path, rows):
    with path.open("w") as f:
        out = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def meter(samples, pedals, model):
    # The countdown has negative time. End both test runs on the same tick.
    r = [a for a in samples if a["toy"] == model and 0 <= a["time"] < SAMPLE]
    assert abs(len(r) - RATE * SAMPLE) <= 1, (model, len(r))
    assert pedals != "cruise" or all(v["flame"] == 0 for v in r)
    gear = [v["gear"] for v in r]
    change = [v["time"] for prev, v in zip(r, r[1:]) if v["gear"] != prev["gear"]]
    dwell = [len(list(h)) / RATE for _, h in itertools.groupby(gear)]
    rpm = [v["rpm"] / v["limit"] for v in r]
    return {
        "car": BOX[model],
        "pedal": pedals,
        "duration": SAMPLE,
        "changes": len(change),
        "under_half_second": sum(b - a < 0.5 for a, b in zip(change, change[1:])),
        "longest_hold": round(max(dwell), 2),
        **{f"gear_{g}": round(gear.count(g) / RATE, 2) for g in range(1, 6)},
        "over_95_percent_rpm": round(100 * sum(v > 0.95 for v in rpm) / len(r), 2),
        "mean_kmh": round(statistics.mean(v["kmh"] for v in r), 2),
        "progress": r[-1]["d"],
        "peak_kmh": max(v["kmh"] for v in r),
        # 41.86 track units/s is a stability bound, not a cruising speed.
        "at_ceiling_seconds": round(sum(v["kmh"] >= 150.6 for v in r) / RATE, 2),
    }


def reach(samples):
    for gap in (8, 26, 50, 85):
        for plan, name in enumerate(
            ("neither", "spend_now", "wait_one_second", "both", "save_for_exit")
        ):
            r = [a for a in samples if a["gap"] == gap and a["plan"] == plan]
            assert len(r) == 36
            yield {
                "plan": name,
                "start_gap": gap,
                "pairs": len(r),
                "median_lost_seconds": round(
                    statistics.median(v["delay"] for v in r), 3
                ),
                "median_gap_at_10s": round(statistics.median(v["end"] for v in r), 2),
                "median_peak_gap": round(statistics.median(v["worst"] for v in r), 2),
                "within_eight": sum(v["closest"] < 8.0 for v in r),
                "ahead_at_10s": sum(v["end"] < 0.0 for v in r),
            }


def reports(dest):
    records = []
    for mode in ("cruise", "press"):
        for t in range(0, 6, 2):
            samples = read(dest / f"{mode}-{t}{t + 1}" / "mic.csv")
            records.extend(meter(samples, mode, i) for i in [t, t + 1])
    write(dest / "pull.csv", records)
    write(dest / "recovery.csv", list(reach(read(dest / "pursuits.csv"))))


def main():
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "target" / "geartrial"
    dest.mkdir(parents=True, exist_ok=True)
    duel = compile_tool("duel", "tools/duel.rs")
    chase = compile_tool("reel", "tools/reel.rs")
    for mode in ("cruise", "press"):
        for t in range(0, 6, 2):
            folder = dest / f"{mode}-{t}{t + 1}"
            with folder.with_suffix(".log").open("w") as log:
                sp.run(
                    [duel, folder, "0", mode, str(t), str(t + 1)],
                    stdout=log,
                    check=True,
                )
    with (dest / "pursuits.csv").open("w") as log:
        sp.run([chase, "all"], stdout=log, check=True)
    reports(dest)
    print(
        f"Six two-player drives and 720 pursuits. See {dest}/pull.csv and {dest}/recovery.csv."
    )


if __name__ == "__main__":
    main()
