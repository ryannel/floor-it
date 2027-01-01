"""Film a fresh, complete two-pad match with the packaged Mac game and its actual mix."""

import json
import subprocess as sp
import sys
import tempfile
import wave
from hashlib import sha256
from pathlib import Path

from verify import BIN, ROOT, check_signature, compile_tool

capture = ROOT / "captures"
capture.mkdir(exist_ok=True)


def take(duel, folder, frames, rate, size="1536x900"):
    check_signature()
    sound = duel / "race.wav"
    game = sp.run(
        [
            BIN,
            "--thrum-fixed",
            folder,
            "--thrum-shot-size",
            size,
            "--thrum-capture-plan",
            duel / "plan.json",
            "--thrum-pad-script",
            duel / "pads.json",
            "--thrum-pad-trace",
            duel / "readings.jsonl",
            "--thrum-listen",
            sound,
        ],
        stderr=sp.PIPE,
        check=False,  # Persist the game log before raising the failure below.
        text=True,
    )
    (duel / "game.log").write_text(game.stderr)
    if game.stderr:
        print(game.stderr, file=sys.stderr)
    game.check_returncode()
    if any(
        token in game.stderr
        for token in (
            "did not play",
            "out of range",
            "thrum: pad script",
            "thrum: pad trace",
        )
    ):
        raise RuntimeError(
            f"The engine reported dropped sounds or invalid inputs. See {duel / 'game.log'}"
        )
    record = json.loads((folder / "frames.json").read_text())
    assert len(record["pictures"]) == frames
    assert (
        record["tap_omissions"] == 0
        and not record["discards"]
        and not record["dropped"]
    )
    assert all((folder / f"{f:04d}.png").is_file() for f in range(frames))
    with wave.open(str(sound), "rb") as wav:
        assert (
            wav.getnchannels() == 2
            and abs(wav.getnframes() / wav.getframerate() - frames / rate) < 0.04
        )
    (duel / "frames.json").write_text(json.dumps(record))
    print("All", frames, "pictures accounted for on", record["device"], flush=True)
    return sound


def pillow():
    dev = "--dev" in sys.argv
    duel = ROOT / "target" / ("duel-dev" if dev else "duel")
    destination_dir = duel if dev else capture
    sp.run([compile_tool("duel", "tools/duel.rs"), duel], check=True)
    plan = json.loads((duel / "plan.json").read_text())
    frames = plan["frames"]
    rate = plan["rate"]

    with tempfile.TemporaryDirectory(prefix="take-", dir=duel) as tmp:
        folder = Path(tmp)
        sound = take(duel, folder, frames, rate)
        output = duel / "pillow.mp4"
        sp.run(
            [
                "ffmpeg",
                "-v",
                "warning",
                "-nostdin",
                "-y",
                "-framerate",
                str(rate),
                "-i",
                folder / "%04d.png",
                "-i",
                sound,
                "-c:v",
                "libx264",
                "-threads",
                "6",
                "-crf",
                "18",
                "-preset",
                "fast",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                output,
            ],
            check=True,
        )
        destination = destination_dir / "Floor It - Pillow Fort.mp4"
        output.replace(destination)
        receipt = {
            "movie": destination.name,
            "frames": frames,
            "rate": rate,
            "sha256": sha256(destination.read_bytes()).hexdigest(),
            "app_sha256": sha256(BIN.read_bytes()).hexdigest(),
            "pad_script": json.loads((duel / "pads.json").read_text())["steps"],
            "proofs": {},
        }
        # Keep only useful original frames. The film and the input plan keep the rest accessible.
        for name, i in [
            ("toy-selection", 12),
            ("choose-course", 83),
            ("grid", 143),
            ("pick-up", 246),
            ("cardboard", 263),
            ("fork", 322),
            ("paw", 359),
            ("past-paw", 370),
            ("bridge", 667),
            ("second-lap", 806),
            ("ruler-run", 1233),
            ("sprint", 1269),
            ("results", frames - 20),
        ]:
            frame = (folder / f"{i:04d}.png").read_bytes()
            (destination_dir / (name + ".png")).write_bytes(frame)
            receipt["proofs"][name] = {"frame": i, "sha256": sha256(frame).hexdigest()}
        (duel / "pillow.json" if dev else ROOT / "evidence/pillow.json").write_text(
            json.dumps(receipt, indent=2) + "\n"
        )


if __name__ == "__main__":
    pillow()
