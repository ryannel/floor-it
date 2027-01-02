"""Drive the open-floor paths exported by course_cuts.py --span 320 --paths.

This is a deliberately different rival from the straight chord in cutlines.
Give it paths with room for a bumper or a whole car to pass a corner.
Allow recovery after a brush. Use a common finish 23 units after the last mark. Every car still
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

CASES = [(300, 510), (330, 630), (660, 960), (960, 30), (990, 30)]


def detours(radius):
    # A bumper-width opening on paper can catch the far end of a car
    # at an angle. Also try wider approaches, with space to rotate.
    from course_cuts import FORMAT, routes

    file = Path(__file__).resolve().parents[1] / "src/bedroom.edges"
    return {
        f"{int(d)}-{int(e)}": path
        for d, e, _, _, path in routes(
            np.fromfile(file, FORMAT), span=320.0, pitch=2.0, radius=radius, pairs=CASES
        )
    }


def measure(paths, tool, radius):
    w = WAYS[0]
    for start, end in CASES:
        line = paths[f"{start}-{end}"]
        # Give the steering probe a target beyond the finish so it doesn't
        # try to circle back when it reaches the last point between ticks.
        exit_line = w.path.at(np.arange(end + 0.4, end + 45, 0.4))[:, ::2]
        route = np.vstack((line, exit_line))
        text = "".join(f"{x} {z}\n" for x, z in route)
        mark = end + 23 + (w.length if end < start else 0)
        for toy in range(6):
            for mode in ("full", "boost", "pulse"):
                command = [
                    tool,
                    "path",
                    str(start),
                    "0",
                    "22",
                    str(toy),
                    "follow",
                    mode,
                    "clock",
                ]
                if start > end:
                    command.append("open")
                out = subprocess.check_output(
                    command,
                    text=True,
                    input=text,
                )
                rows = list(csv.DictReader(io.StringIO(out)))
                stop = next(
                    (i for i, point in enumerate(rows) if float(point["s"]) >= mark),
                    len(rows) - 1,
                )
                row = rows[stop]
                wide = max(abs(float(point["side"])) for point in rows[: stop + 1])
                passed = (
                    float(row["s"]) >= mark
                    and abs(float(row["side"])) < 7.3
                    and int(row["reset"]) == 0
                    and int(row["free_floor"]) == 0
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
                    radius,
                    row["ruler"],
                    row["along"],
                    wide,
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", type=Path)
    parser.add_argument(
        "--sweep",
        action="store_true",
        help="Also leave space for the car to turn around furniture",
    )
    args = parser.parse_args()
    tool = compile_tool("cutlines", "tools/cutlines.rs")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "start",
            "target",
            "toy",
            "mode",
            "time",
            "station",
            "offset",
            "speed",
            "contacts",
            "resets",
            "finished",
            "radius",
            "ruler",
            "metres",
            "max_offset",
        ]
    )
    with np.load(args.paths) as data:
        writer.writerows(measure(data, tool, 0.638))
    if args.sweep:
        for radius in (1.51, 2.1, 2.82, 3.8):
            writer.writerows(measure(detours(radius), tool, radius))
