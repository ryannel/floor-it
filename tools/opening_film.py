"""Render and verify the six ~5 s shots, retaining a silent master for the mix."""

from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess as sp
import tempfile

home = Path(__file__).resolve().parents[1]
os.chdir(home)
os.environ["THRUM_OFFLINE"] = "1"
work = home / "target/lids"
work.mkdir(exist_ok=True, parents=True)
script = home / "tools/openings.py"
garage = home / "art/blender/Floor It - Garage.blend"
master = work / "panels.mp4"


def run(*cmd):
    print("+", " ".join(str(x) for x in cmd), flush=True)
    sp.run(cmd, check=True)


def valid(path, count):
    if not path.is_file():
        return False
    return (
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,nb_frames",
                "-of",
                "csv=p=0",
                path,
            ]
        )
        .decode()
        .strip()
        == f"1344,756,{count}"
    )


def signature(record):
    stamp = sha256()
    for path in [
        script,
        *(
            home / ("tools/" + k + ".py")
            for k in ("garage", "mechanical", "dyno", "cardstock", "atelier")
        ),
        *sorted((home / "art/surfaces").glob("*.png")),
    ]:
        stamp.update(path.read_bytes())
    # The garage draws one model per shot. A fix to one shell only
    # invalidates that shot, independent of Asset Browser thumbnails.
    stamp.update(json.dumps(record, sort_keys=True).encode())
    return stamp.hexdigest()


if __name__ == "__main__":
    models = json.loads((home / "evidence/portable.json").read_text())
    stamps = [signature(m) for m in models]
    assert len(stamps) == 6
    cuts = []
    for i in range(6):
        clip = work / f"shot{i}.mp4"
        key = clip.with_suffix(".sha")
        cuts.append(f"file '{clip.name}'")
        if valid(clip, 120) and key.exists() and key.read_text() == stamps[i]:
            continue
        # Keep a single shot's lossless source frames at a time.
        with tempfile.TemporaryDirectory(dir=work) as temp:
            run(
                "/opt/homebrew/bin/blender",
                "--background",
                "--factory-startup",
                "--threads",
                "5",
                "--disable-autoexec",
                garage,
                "--python-exit-code",
                "1",
                "--python",
                script,
                "--",
                "--film",
                "--out",
                temp,
                "--toys",
                str(i),
            )
            draft = work / "draft.mp4"
            run(
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-y",
                "-framerate",
                "24",
                "-start_number",
                str(i * 120),
                "-i",
                Path(temp) / "%04d.png",
                "-frames:v",
                "120",
                "-vf",
                "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-colorspace",
                "bt709",
                "-threads",
                "4",
                "-c:v",
                "libx264",
                "-preset",
                "slow",
                "-crf",
                "14",
                "-movflags",
                "+faststart",
                draft,
            )
            assert valid(draft, 120)
            draft.replace(clip)
            key.write_text(stamps[i])
    concat = work / "cuts.txt"
    concat.write_text("\n".join(cuts) + "\n")
    run(
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        concat,
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        master,
    )
    assert valid(master, 720)
    run("ffmpeg", "-v", "error", "-xerror", "-nostdin", "-i", master, "-f", "null", "-")
    (home / "evidence/opening-film.json").write_text(
        json.dumps(
            dict(
                width=1344,
                height=756,
                fps=24,
                frames=720,
                inputs=stamps,
                silent=sha256(master.read_bytes()).hexdigest(),
            ),
            indent=2,
        )
        + "\n"
    )
