"""Drive the open-floor paths exported by course_cuts.py --span 320 --paths.

This is a deliberately different rival from the straight chord in cutlines.
Give it the shortest route around solid objects and let it recover from a
brush. Use a common finish 23 units after the last mark. Every car still
has to steer, stop sliding, and return to the tape to post a time.
"""

import argparse
import csv
import io
import subprocess
import sys
from pathlib import Path

import numpy as np
from paths import WAYS
from verify import compile_tool


def measure(paths, tool):
    w = WAYS[0]
    for start, end in [(300, 510), (660, 960), (990, 30), (330, 630)]:
        line = paths[f"{start}-{end}"]
        # Give the steering probe a target beyond the finish so it doesn't
        # try to circle back when it reaches the last point between ticks.
        exit_line = w.path.at(np.arange(end + 0.4, end + 45, 0.4))[:, ::2]
        route = np.vstack((line, exit_line))
        text = "".join(f"{x} {z}\n" for x, z in route)
        mark = end + 23 + (w.length if end < start else 0)
        for toy in range(6):
            for mode in ("full", "boost"):
                out = subprocess.check_output(
                    [tool, "path", str(start), "0", "22", str(toy), "follow", mode],
                    text=True,
                    input=text,
                )
                rows = list(csv.DictReader(io.StringIO(out)))
                row = next((r for r in rows if float(r["s"]) >= mark), rows[-1])
                passed = (
                    float(row["s"]) >= mark
                    and abs(float(row["side"])) < 7.3
                    and int(row["reset"]) == 0
                    and float(row["speed"]) > 10
                )
                yield (
                    start,
                    end,
                    toy,
                    mode,
                    row["time"],
                    row["s"],
                    row["side"],
                    row["speed"],
                    row["hit"],
                    row["reset"],
                    int(passed),
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path)
    args = parser.parse_args()
    tool = compile_tool("cutlines", "tools/cutlines.rs")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        ["start", "target", "toy", "mode", "time", "station", "offset", "speed", "contacts", "resets", "finished"]
    )
    with np.load(args.paths) as data:
        writer.writerows(measure(data, tool))
