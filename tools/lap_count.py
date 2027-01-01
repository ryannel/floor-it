"""What if we only change lap count? Work on the disposable layout fixtures.

The third circuit repeats side B with the same physical key and sleeping
cat. Gates, the crossing and pickups reset. No shortcuts for the drivers.
"""

import argparse
import csv
import json
from pathlib import Path
import shutil
import statistics as st
import subprocess as sp
from verify import ROOT, compile_tool


def sample(key, loops, count, tag, threads):
    data = ROOT / "target" / "bench"
    out = data / f"{tag}-{key}-x{loops}.csv"
    if loops != 2:
        target = ROOT / "target" / "trials"
        prefix = f"{key}-x{loops}"
        scratch = target / prefix
        scratch.mkdir(parents=True, exist_ok=True)
        for folder in ("src", "tools"):
            shutil.copytree(target / key / folder, scratch / folder, dirs_exist_ok=True)
        path = scratch / "src" / "race.rs"
        txt = path.read_text()
        for a, b in [
            ("if self.cup { 1 } else { 2 }", f"if self.cup {{ 1 }} else {{ {loops} }}"),
            (
                "if p.d >= w.length && old[i].d < w.length {",
                "if p.d >= w.length && (p.d/w.length).floor() > (old[i].d/w.length).floor() {",
            ),
        ]:
            if txt.count(a) != 1:
                raise RuntimeError(f"Update test fixture for {a}")
            txt = txt.replace(a, b)
        path.write_text(txt)
        exe = compile_tool(
            "count_" + prefix.replace("-", "_"), scratch / "tools" / "fort_meter.rs"
        )
        with out.open("wb") as f:
            sp.run([exe, str(count), "1", str(threads)], stdout=f, check=True)
    else:
        out = data / f"{tag}-{key}.csv"
    with out.open() as f:
        rows = [
            row
            for row in csv.DictReader(f)
            if row["pace"] == "Club" and int(row["race"]) <= count
        ]
    assert len(rows) == count * 6 * 8, (len(rows), count * 6 * 8)
    marks = json.loads((ROOT / "target" / "trials" / key / "marks.json").read_text())
    summary = dict(
        layout=key,
        laps=loops,
        units=round(marks["length"] * loops, 2),
        races=len(rows) // 8,
        unfinished=sum(float(r["time"]) >= 200.0 for r in rows),
        styles={},
    )
    for style in sorted(set(r["style"] for r in rows)):
        duo = [r for r in rows if r["style"] == style and int(r["seat"]) < 2]
        gap = [
            abs(float(p["time"]) - float(q["time"]))
            for p, q in zip(duo[::2], duo[1::2], strict=True)
        ]
        summary["styles"][style] = dict(
            gap=round(st.mean(gap), 4),
            win=round(sum(r["place"] == "1" for r in duo) / count, 4),
            **{
                j: round(st.mean(float(r[j]) for r in duo), 4)
                for j in (
                    "time",
                    "duel",
                    "near",
                    "switches",
                    "burn",
                    "boosts",
                    "hits",
                    "dirty",
                    "cuts",
                    "rewinds",
                    "rail",
                    "pairs",
                    "tubes",
                )
            },
        )
    print(
        key,
        loops,
        summary["unfinished"],
        *(summary["styles"]["mixed"][k] for k in ("time", "switches", "gap", "duel")),
        flush=True,
    )
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tag", default="length")
    p.add_argument("--cases", type=int, default=24)
    p.add_argument("--threads", type=int, default=4)
    args = p.parse_args()
    result = [
        sample(key, n, args.cases, args.tag, args.threads)
        for key, n in (
            ("sprint", 2),
            ("saturday", 2),
            ("sleepover", 2),
            ("saturday", 1),
            ("saturday", 3),
            ("sprint", 3),
            ("sleepover", 1),
        )
    ]
    (ROOT / "target" / "bench" / (args.tag + "-count.json")).write_text(
        json.dumps(result, indent=2) + "\n"
    )
