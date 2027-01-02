"""Audit one complete offline release, including correspondence with the editable files."""

import json
import subprocess as sp
from hashlib import file_digest, sha256
from zipfile import ZipFile

from fleet import pack_sources
from verify import APP, BIN, ROOT, check_signature

proof = ROOT / "evidence"
photos = ROOT / "captures"


def digest(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def read(key):
    return json.loads((proof / (key + ".json")).read_text())


def matches(path, expected):
    found = digest(path)
    if found != expected:
        raise ValueError(f"{path.name} has changed since it was checked")
    return found


def archive(key, name):
    f = ROOT / f"Floor It - {name}.zip"
    value = matches(f, read(key)["sha256"])
    with ZipFile(f) as z:
        if key == "mac":
            for item in APP.rglob("*"):
                if item.is_file() and item.name != ".DS_Store":
                    src = item.relative_to(ROOT).as_posix()
                    assert sha256(z.read(src)).hexdigest() == digest(item), src
        else:
            (manifest,) = (n for n in z.namelist() if n.endswith("/SHA256SUMS.txt"))
            prefix = manifest.removesuffix("SHA256SUMS.txt")
            lines = z.read(manifest).decode().splitlines()
            sources = None
            if key in ("six-cars", "visitors"):
                guests = key == "visitors"
                folder = ROOT / ("art/rigged/rivals" if guests else "art/rigged")
                names = sorted(p.stem for p in folder.glob("*.glb"))
                assert len(names) == read(key)["count"]
                sources = pack_sources(names, guests)
                # The manifest covers every file except itself. The mechanics
                # table is generated, so compare its rig hashes to the GLBs.
                rigs = json.loads(z.read(prefix + "mechanics.json"))["rigs"]
                assert {r["file"]: r["sha256"] for r in rigs} == {
                    p: sha256(data).hexdigest()
                    for p, data in sources.items()
                    if p.endswith(".glb") and "/" not in p
                }
                assert {row.split("  ", 1)[1] for row in lines} == set(sources) | {"mechanics.json"}
            for row in lines:
                h, n = row.split("  ", 1)
                assert sha256(z.read(prefix + n)).hexdigest() == h, n
                if sources is None:
                    matches(ROOT / n, h)
                elif n != "mechanics.json":
                    assert sha256(sources[n]).hexdigest() == h, n
    print("Archive matches local files", name, flush=True)
    return {"name": f.name, "bytes": f.stat().st_size, "sha256": value}


def movie(key, executable):
    if key == "rolling":
        f = photos / "Floor It - rolling road.mp4"
        h = digest(f)
    else:
        take = read(key)
        assert take["app_sha256"] == executable
        f = photos / take["movie"]
        h = matches(f, take["sha256"])
        for label, frame in take.get("proofs", {}).items():
            folder = photos / "test-bench" if key == "garage-film" else photos
            matches(folder / (label + ".png"), frame["sha256"])
    # Reading frame counts requires decoding the entire file. Treat any corrupt
    # packets as fatal, including a failure near the end of the last race.
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-xerror",
            "-threads",
            "3",
            "-i",
            f,
            "-map",
            "0",
            "-f",
            "null",
            "-",
        ],
        check=True,
    )
    streams = json.loads(
        sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", f])
    )["streams"]
    video = streams[0]
    assert video["codec_name"] == "h264" and video["width"] == 1536
    if key != "rolling":
        audio = streams[1]
        assert video["height"] == 900 and audio["channels"] == 2
        assert int(audio["sample_rate"]) == 48000
        assert int(video["nb_frames"]) == take["frames"]
        assert abs(float(video["duration"]) - float(audio["duration"])) < 0.05
    else:
        assert video["height"] == 864 and len(streams) == 1
    print("Decoded", f.name, video["nb_frames"], "frames", flush=True)
    return {
        "name": f.name,
        "sha256": h,
        "frames": int(video["nb_frames"]),
        "seconds": float(video["duration"]),
    }


if __name__ == "__main__":
    check_signature()
    exe = matches(BIN, read("mac")["binary"])
    matches(photos / "two-views.png", read("mac")["frame"])
    cup = read("house-cup")
    assert cup["app_sha256"] == exe and cup["recorded"] == 105
    for name, picture in cup["pictures"].items():
        matches(photos / "house-cup" / name, picture["sha256"])
        assert len(picture["hud" if "drive" in name else "table"]) == 2
    inputs = read("input-proof")
    assert inputs["app_sha256"] == exe and inputs["frames"] == 561
    assert inputs["worst_mean_rgb_error"] <= 0.9
    review = ROOT / "docs/game-reviews/2027-01-01-house"
    matches(review / "after.mp4", inputs["clip_sha256"])
    matches(review / "driving.mp4", inputs["comparison_sha256"])
    assert json.loads((review / "input-proof.json").read_text()) == inputs
    assert json.loads((review / "pads.json").read_text()) == json.loads(
        (ROOT / "tests/driving.json").read_text()
    )
    for name, h in read("rebuild")["files"].items():
        matches(ROOT / name, h)
    rates = read("cadence")
    assert rates["app_sha256"] == exe and [row["hz"] for row in rates["rates"]] == [
        20,
        30,
        60,
        144,
    ]
    for row in rates["rates"]:
        assert all(
            row["press"] <= cue < ready < row["press"] + 14 * row["hz"]
            for cue, ready in zip(row["cues"], row["refill"], strict=True)
        )
    garage = read("garage")
    matches(ROOT / "art/blender/Floor It - Garage.blend", garage["sha256"])
    cars = read("toy-inspection")
    assert len(garage["assets"]) == len(cars) == 6
    for a, b in zip(garage["assets"], cars, strict=True):
        assert a["name"] == b["name"] and a["triangles"] == b["articulated"] < 24000
        assert b["triangles"] < 20000 and a["hinges"]["worst"] < 2e-5
        assert a["lights"] == 4 and a["worst_error"] < 1e-5
    assert len(read("beam-test")) == 24 and not any(x["failed"] for x in read("motion"))
    archives = [
        archive(*item)
        for item in [
            ("mac", "Mac"),
            ("six-cars", "Six cars"),
            ("visitors", "Visitors"),
            ("kit", "toy workshop"),
            ("source", "Source (private)"),
        ]
    ]
    films = [movie(s, exe) for s in ("garage-film", "pillow", "tour", "rolling")]
    report = {
        "executable": exe,
        "input_frames": inputs["frames"],
        "identical_frames": inputs["identical_rgb_frames"],
        "triangles": sum(x["triangles"] for x in cars),
        "reference": sum(x["reference"] for x in cars),
        "archives": archives,
        "films": films,
    }
    (proof / "delivery.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Verified", len(archives), "archives and", len(films), "films")
