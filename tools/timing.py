"""Audit pace and approach times with the exact script the race consumes."""

from pathlib import Path
import csv
import json
import statistics as st
import subprocess as sp
import argparse
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from layouts import OPTIONS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "target" / "bench"


def race(exe, marks, id, style):
    s = sp.check_output([exe, "--trace", str(id), str(style), "1"], text=True)
    tape = list(csv.DictReader(s.splitlines()))
    w = marks
    L = w["length"]
    # Earliest possible hint on a clear lap. At ramps the decisive point is
    # 3.85 units BEFORE the foot, not the lip where wheels leave the road.
    # Start and finish count as beats. The cat is a secondary hazard inside
    # the fork. The second lap adds a chance to hit snooze before the fork.
    start_ramp, video_ramp, train_ramp, block_ramp = w["commit"]
    points = {
        "ramp": (start_ramp, 0),
        "alarm": (w["snooze"], 57.0),
        "fork": (w["fork"], 48),
        "paw": (w["cat"], 39),
        "tv": (video_ramp, 0),
        "moon": (w["moon"][0], 51),
        "train": (train_ramp, 71.0 - (w["rail"] - train_ramp)),
        "train_sound": (train_ramp, 55.0 - (w["rail"] - train_ramp)),
        "rewind": (w["deck"], 54.0),
        "block": (block_ramp, 0),
        "ruler": (w["bridge"] + 21, 51),
    }
    rows = []
    for seat in range(2):
        data = [q for q in tape if int(q["car"]) == seat]
        t = np.array([float(i["time"]) for i in data])
        d = np.array([float(i["d"]) for i in data])
        for lap in [0, 1]:
            stamp = lambda s: float(np.interp(s + L * lap, d, t))
            if d[-1] < L * (lap + 1) - 1.0:
                continue
            start = stamp(0) if lap else 0
            row = dict(
                race=id, style=style, seat=seat, lap=lap + 1, lap_time=stamp(L) - start
            )
            event = {}
            for name, (pt, before) in points.items():
                when = stamp(pt) - start
                row[name] = when
                if before:
                    row[name + "_read"] = stamp(pt) - stamp(pt - before)
                if name not in ("paw", "train_sound"):
                    event[name] = when
            gaps = [
                0,
                *[
                    x
                    for name, x in event.items()
                    if name not in ("tv", "alarm", "rewind")
                ],
                row["lap_time"],
            ]
            row["max_gap"] = max(np.diff(sorted(gaps)))
            for key in ["tv", "rewind"] + (["alarm"] if lap else []):
                gaps.append(event[key])
            row["filled_gap"] = max(np.diff(sorted(gaps)))
            rows.append(row)
    return rows


def study(key, tag, count, pace="Club", threads=4):
    marks = json.loads((ROOT / "target" / "trials" / key / "marks.json").read_text())
    cases = list(csv.DictReader(open(OUT / (tag + "-" + key + ".csv"))))
    cases = [x for x in cases if x["pace"] == pace]
    n = len(cases) // 8
    groups = {}
    field = []
    for k in range(n):
        racers = cases[k * 8 : k * 8 + 8]
        humans = racers[:2]
        assert [int(r["seat"]) for r in racers] == list(range(8))
        times = [float(q["time"]) for q in humans]
        field.append(
            dict(
                style=humans[0]["style"],
                time=st.mean(times),
                gap=abs(times[1] - times[0]),
                dnf=sum(float(q["time"]) > 200 for q in racers),
                podium=min(int(q["place"]) for q in humans) <= 3,
                win=min(int(q["place"]) for q in humans) == 1,
                **{
                    name: st.mean([float(r[name]) for r in humans])
                    for name in "duel near hits boosts burn switches dirty cuts".split()
                },
            )
        )
    for style in sorted(set(q["style"] for q in field)):
        g = [q for q in field if q["style"] == style]
        groups[style] = {
            k: round(st.mean([q[k] for q in g]), 4)
            for k in g[0]
            if k not in ("style", "dnf")
        }
        groups[style]["races"] = len(g)
        groups[style]["finish_p90"] = round(
            float(np.quantile([q["gap"] for q in g], 0.9)), 3
        )
    exe = ROOT / "target" / "checks" / ("trial_" + key)
    jobs = [(i, j) for i in range(1, count + 1) for j in [1, 2, 3]]
    with ThreadPoolExecutor(max_workers=threads) as pool:
        laps = [
            u
            for group in pool.map(lambda job: race(exe, marks, *job), jobs)
            for u in group
        ]
    with (OUT / (tag + "-" + key + "-beats.csv")).open("w") as f:
        writer = csv.DictWriter(f, laps[0].keys())
        writer.writeheader()
        writer.writerows(laps)
    beats = {}
    for col in list(laps[0])[4:]:
        timed = [q[col] for q in laps]
        beats[col] = np.round(np.quantile(timed, [0.1, 0.5, 0.9]), 3).tolist()
    result = dict(
        length=round(marks["length"], 2),
        policy=pace,
        races=n,
        timed_laps=len(laps),
        unfinished=sum(p["dnf"] for p in field),
        groups=groups,
        approach_and_cadence_p10_median_p90=beats,
    )
    print(
        key,
        n,
        groups["mixed"]["time"],
        beats["max_gap"],
        beats["filled_gap"],
        flush=True,
    )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--count", type=int, default=10)
    p.add_argument("--tag", default="length")
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    result = {k: study(k, args.tag, args.count, threads=args.workers) for k in OPTIONS}
    (OUT / (args.tag + ".json")).write_text(json.dumps(result, indent=2) + "\n")
