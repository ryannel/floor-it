"""One offline recipe for the game, portable toys, authoring files and evidence."""

import argparse
import os
import shlex
import subprocess as sp
import sys
from pathlib import Path

home = Path(__file__).resolve().parents[1]
studio = (home.parents[1] / "thrum-studio").resolve()
craft = studio / "world-builder/craft"
python = craft / ".venv/bin/python"
engine = Path(os.environ.get("FLOOR_IT_ENGINE", studio / "engine"))
thrum = engine / "target/debug/thrum"
blender = Path("/opt/homebrew/bin/blender")
toys = ("button", "parcel", "comet", "grape", "tango", "frank")
os.chdir(home)
os.environ.update(
    THRUM_OFFLINE="1",
    THRUM_HOME=str(home / ".thrum"),
    THRUM_ASSETS=str(studio / "assets"),
    PYTHONPATH=os.environ.get("FLOOR_IT_CRAFT", str(craft)),
    NODE_PATH=str(craft / "node_modules"),
    PYTHONDONTWRITEBYTECODE="1",
    PYTHONUNBUFFERED="1",
    UV_OFFLINE="1",
)
os.environ.pop("FLOOR_PREVIEW", None)


def run(*cmd, output=None):
    command = [str(x) for x in cmd]
    print("+", shlex.join(command), flush=True)
    if output is None:
        sp.run(command, check=True)
    else:
        dest = home / output
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        with tmp.open("wb") as stream:
            sp.run(command, check=True, stdout=stream)
        tmp.replace(dest)


def make(recipe, *args, **kw):
    run(python, "tools/" + recipe + ".py", *args, **kw)


def dcc(script, *options, args=()):
    run(
        blender,
        "--background",
        "--factory-startup",
        *options,
        "--python-exit-code",
        "1",
        "--python",
        f"tools/{script}.py",
        *(("--", *args) if args else ()),
    )


def references():
    for key in toys:
        run("node", craft / "pipeline/studio_prop.mjs", home / "art/tripo" / key)
    make("bench", "--refresh")
    make("bench", "--refresh", "--rivals")


def models():
    make("deliver", "--tray")
    make("dyno")
    make("handwheel")
    make("rival_cook")
    # Use one set of pickups and the game solver throughout the export.
    run("tools/roll.command")
    make("inspect_toys", "--full")
    make("check_openings")
    make("check_tiedowns")
    make("check_glazing")
    make("check_pumper")
    make("check_rc")
    make("rival_check", "--strict")
    make("portable")
    make("rival_cook", "--portable")
    make("bumpers")
    make("check_sightlines")
    run(
        "node",
        "tools/inspect-assets.cjs",
        "art/rigged",
        output="evidence/portable-gltf.txt",
    )
    dcc("check_portable")
    dcc("check_portable", args=("--guests",))
    make("fleet")
    make("fleet", "--guests")


def bedroom():
    """Refresh Pillow Fort in isolation, using the same recipes as courses."""
    for name in ("paths", "room", "friends", "shortway"):
        make(name)
    make("obstacles", "bedroom")
    make("daylight")
    run(thrum, "check", "--cook")


def courses():
    for name in (
        "paths",
        "room",
        "friends",
        "shortway",
        "rooms",
        "playthings",
        "floaters",
        "obstacles",
        "daylight",
        "foley",
    ):
        make(name)
    run("uv", "run", "--offline", "--script", "tools/letters.py")
    make("clearance", output="evidence/clearance.txt")


def validate():
    run("node", "tools/inspect-assets.cjs", output="evidence/gltf-validator.txt")
    run(thrum, "check", "--cook")
    make("art_check", "--check")
    make("track_detail")
    playtest()


def playtest():
    from verify import compile_tool

    run(
        compile_tool("race-tests", "tests/racing.rs", "--test"),
        "--nocapture",
        output="evidence/racing.txt",
    )
    run(compile_tool("grip", "tools/grip.rs"), output="evidence/grip.csv")
    run(compile_tool("feel", "tools/feel.rs"), output="evidence/driving.txt")
    run(compile_tool("balance", "tools/balance.rs"), output="evidence/race-balance.txt")
    run(compile_tool("pairs", "tools/pairs.rs"), output="evidence/mixed-pairs.txt")
    run(compile_tool("recovery", "tools/recovery.rs"), output="evidence/recovery.txt")
    run(compile_tool("travel", "tools/travel.rs"), output="target/bench/travel.csv")
    make("inspect_motion")
    run(
        compile_tool("guest-travel", "tools/travel.rs", "--cfg", "guests"),
        output="target/bench/guest-travel.csv",
    )
    make("inspect_motion", "--guests")
    make("camera", output="evidence/camera-response.txt")


def tray():
    run(
        "tools/blender.command",
        "--width",
        "2520",
        "--samples",
        "54",
        "--output",
        "captures/toybox",
        "--check",
        "--save",
        "art/blender/Floor It.blend",
        "--frame",
        "14.94",
        "--centre",
        ".033",
        "--angle",
        ".601",
        "--yaw",
        "-.137",
        "--distance",
        "51.42",
        "--ev",
        ".013",
        "--aperture",
        ".213",
    )
    dcc("check_blend", "art/blender/Floor It.blend")
    dcc("icon_car")


def portraits():
    dcc("portraits", "--threads", "6", "art/blender/Floor It.blend")


def garage():
    dcc("garage", "--disable-autoexec", "art/blender/Floor It.blend")
    dcc("check_garage", "--disable-autoexec")
    dcc(
        "check_beams",
        "--disable-autoexec",
        "--threads",
        "5",
        "art/blender/Floor It - Garage.blend",
    )


def details():
    dcc(
        "details",
        "--disable-autoexec",
        "--threads",
        "4",
        "art/blender/Floor It - Garage.blend",
    )


def panels():
    dcc(
        "openings",
        "--disable-autoexec",
        "--threads",
        "5",
        "art/blender/Floor It - Garage.blend",
    )
    run(sys.executable, "tools/opening_film.py")
    make("opening_audio")


def movies():
    run("tools/compare.command")
    run("tools/film.command")
    for key in toys:
        dcc("check_blend", f"art/blender/rolling/{key}.blend")


def workshop():
    for name in ("build_workshop", "check_workshop", "scrub", "kit"):
        make(name)


def inspector():
    make("browser_garage/build")
    make("browser_garage/check")


def mac():
    run("tools/package.command")
    run(sys.executable, "tools/verify.py")
    make("input_proof")
    make("cadence")
    make("distribute")


def cup():
    make("house_cup")


def demo():
    run(sys.executable, "tools/garage_film.py")


def film():
    run(sys.executable, "tools/record.py")
    run(sys.executable, "tools/tour.py")


stages = (
    references,
    models,
    courses,
    validate,
    tray,
    portraits,
    garage,
    details,
    panels,
    movies,
    workshop,
    inspector,
    mac,
    cup,
    demo,
    film,
)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "steps",
        nargs="+",
        choices=["all", "playtest", "bedroom"] + [f.__name__ for f in stages],
        help="Choose one or more stages. All includes full Cycles films, validation and the application.",
    )
    selected = parser.parse_args().steps
    for name in (
        "target/bench",
        "art/blender",
        "art/mark",
        "art/rigged",
        "assets/toys",
        "captures/compare",
        "src/rules",
        "evidence",
    ):
        (home / name).mkdir(exist_ok=True, parents=True)
    if "bedroom" in selected and not {"all", "courses"}.intersection(selected):
        bedroom()
    if "playtest" in selected and not {"all", "validate"}.intersection(selected):
        playtest()
    for task in stages:
        if "all" in selected or task.__name__ in selected:
            print("\n==", task.__name__, "==", flush=True)
            task()
