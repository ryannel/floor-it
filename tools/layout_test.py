"""Cook drivable course variants into ignored scratch folders. Never edit a live course.

Each sample uses the game SDK, tyres, 120 Hz agents and all eight actual bodies.
The same input policies and starting orders are repeated in the same order.
"""

import argparse
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import layouts
from verify import ROOT, compile_tool


def cook(key):
    layouts.ACTIVE = key
    import paths as p
    import roadway as surface
    import shortway as cut
    import play
    import after_school as school
    import saturday

    trial = ROOT / "target" / "trials" / key
    out = trial / "src"
    src = ROOT / "src"
    out.mkdir(parents=True, exist_ok=True)
    for pattern in ("**/*.rs", "*.road", "*.bin", "*.edges"):
        for f in src.glob(pattern):
            if f.name in (
                "art.rs",
                "bedroom.road",
                "shortcut.road",
                "routes.bin",
                "routes.rs",
                "shortcut.bin",
            ):
                continue
            g = out / f.relative_to(src)
            g.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(f, g)
    tools = trial / "tools"
    tools.mkdir(exist_ok=True)
    for helper in ("fort_meter.rs","test_drive.rs"):
        shutil.copyfile(ROOT / "tools" / helper, tools / helper)
    p.HOME = surface.HOME = cut.HOME = trial
    p.write()
    w = p.WAYS[0]
    a = surface.Course("Timing fixture")
    x0, z0 = {
        "sprint": (-40.5, -117.5),
        "saturday": (-82.5, -153.0),
        "sleepover": (-145.0, -138.0),
    }[key]
    x1, z1 = {
        "sprint": (204.5, 111.5),
        "saturday": (266.5, 115.0),
        "sleepover": (312.0, 112.0),
    }[key]
    with surface.lays(a, surface.Coating.OAK):
        play.parquet(a, (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 0)
    surface.runner(a, w)
    play.street(a, w)
    for fn in [
        school.loft_walk,
        saturday.alarm,
        saturday.mixtape,
        school.station,
        school.town,
    ]:
        fn(a, w)
    a.bake("bedroom")
    cut.bake(w)
    b = surface.Course("Cut")
    for start, end in ((21, 38), (60, 78), (38, 60)):
        cut.board(b, w, w.bridge + start, w.bridge + end, end == 60)
    b.bake("shortcut")
    if key == "saturday":
        for name in ("bedroom.road","shortcut.road","routes.rs","routes.bin","shortcut.bin"):
            if (out/name).read_bytes() != (src/name).read_bytes():
                raise RuntimeError(f"Trial mismatch in {name}. Rebuild courses before timing.")
    (trial / "marks.json").write_text(
        json.dumps(
            dict(
                name=key,
                length=w.length,
                fork=w.start,
                merge=w.end,
                cat=w.cat,
                moon=p.MOON,
                rail=p.RAIL,
                town=p.TOWN,
                bridge=w.bridge,
                jumps=[j.lip for j in w.jumps],
                commit=[j.lip - j.ramp - 3.85 for j in w.jumps],
                snooze=p.SNOOZE[0],
                tv_lip=p.TV,
                deck=p.REWIND,
                points=p.PLAN.points,
                tv=p.PLAN.tv,
                rewind=p.PLAN.rewind,
                stations=w.path.stations.tolist(),
            ),
            indent=2,
        )
    )
    print(key, "ready", flush=True)
    return compile_tool("trial_" + key, tools / "fort_meter.rs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=int, default=24)
    parser.add_argument("--pace", type=int, default=1, choices=[0, 1, 2, 3])
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--tag", default="length")
    parser.add_argument("--key", choices=layouts.OPTIONS)
    parser.add_argument("--rerun", action="store_true")
    args = parser.parse_args()
    if args.key is None:
        for name in layouts.OPTIONS:
            sp.run([sys.executable, *sys.argv, "--key", name], check=True)
        return
    exe = (
        ROOT / "target" / "checks" / ("trial_" + args.key)
        if args.rerun
        else cook(args.key)
    )
    out = ROOT / "target" / "bench" / (args.tag + "-" + args.key + ".csv")
    out.parent.mkdir(exist_ok=True)
    with out.open("w") as f:
        sp.run(
            [exe, str(args.cases), str(args.pace), str(args.threads)],
            check=True,
            stdout=f,
        )
    print(out.name, out.stat().st_size, flush=True)


if __name__ == "__main__":
    main()
