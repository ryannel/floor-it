"""Archive the private Floor It source and verify a clean offline extraction."""

import argparse
import json
import os
import subprocess as sp
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
studio = root.parents[1] / "thrum-studio"
name = "Floor It - Source (private).zip"


def inputs():
    files = set()
    for pat in (
        ".gitignore",
        "Cargo.lock",
        "Cargo.toml",
        "rust-toolchain.toml",
        "Play Floor It.command",
        "*LICENSE.txt",
        "README.md",
        "PITCH.md",
        "WORKSHOP.md",
        "src/**/*.rs",
        "src/*.rgba",
        "src/*.bin",
        "docs/**/*.md",
        "docs/game-reviews/2027-01-01-house/*.txt",
        "docs/game-reviews/2027-01-01-house/*.json",
        "docs/game-reviews/2027-01-01-house/*.jsonl",
        "docs/game-reviews/2027-01-01-house/before.mp4",
        "docs/game-reviews/2027-01-01-house/after.mp4",
        "docs/game-reviews/2027-01-01-house/driving.mp4",
        "tests/*.rs",
        "tests/*.json",
        "tools/*.py",
        "tools/*.rs",
        "tools/*.command",
        "tools/*.swift",
        "tools/*.cjs",
        "tools/tiles.json",
        "tools/surface-receipt.json",
        "tools/workshop/*.js",
        "tools/workshop/*.html",
        "tools/workshop/*.css",
        "art/mark/Button.png",
        "art/surfaces/*.png",
        "art/surfaces/README.md",
        "art/surfaces/prompts.json",
        "concepts/**/*.png",
        "concepts/**/prompts.*",
        "evidence/engine-base.txt",
        "evidence/world-builder-base.txt",
        "evidence/assets-base.txt",
        "evidence/thrum-engine.patch",
        "evidence/thrum-world-builder.patch",
        "evidence/rebuild.json",
        "evidence/racing.txt",
        "evidence/driving.txt",
        "evidence/camera-response.txt",
        "evidence/mixed-pairs.txt",
        "evidence/race-balance.txt",
        "evidence/recovery.txt",
        "evidence/cadence.json",
        "evidence/input-proof.json",
    ):
        paths = list(root.glob(pat))
        if not paths:
            raise FileNotFoundError(pat)
        files.update(paths)
    for car in ("button", "parcel", "comet", "grape", "tango", "frank"):
        src = root / "art/tripo" / car
        meta = src / "studio.json"
        text = meta.read_text()
        if "://" in text or any(
            tag in text.lower() for tag in ("token", "bearer", "secret", "password")
        ):
            raise ValueError(f"Unexpected provider metadata in {meta}")
        if (
            sha256((src / "source.glb").read_bytes()).hexdigest()
            != json.loads(text)["sha256"]
        ):
            raise ValueError(f"Source differs from receipt for {car}")
        files.update((meta, src / "source.glb", src / "turnaround.png"))
        files.update(
            src / "reference" / (face + ".png")
            for face in ("front", "left", "top", "back")
        )
    for file in sorted(files):
        if not file.is_file() or file.resolve() != file:
            raise ValueError(f"Expected a local source file at {file}")
        yield file.relative_to(root)


def reproduce(folder):
    expected = json.loads((folder / "evidence/rebuild.json").read_text())["files"]
    for entry in expected:
        # Even generated Rust tables and baked maps must be made from first principles.
        file = (folder / entry).resolve()
        file.relative_to(folder)
        file.unlink(missing_ok=True)
    env = dict(os.environ, THRUM_OFFLINE="1", UV_OFFLINE="1")
    sp.run(
        [sys.executable, "tools/rebuild.py", "references", "models", "courses"],
        check=True,
        cwd=folder,
        env=env,
    )
    actual = {
        f.relative_to(folder).as_posix()
        for prefix in ("assets", "art/rigged")
        for f in (folder / prefix).rglob("*")
        if f.suffix in (".glb", ".wav")
    }
    extra = actual - expected.keys()
    wrong = [
        p
        for p, h in expected.items()
        if not (folder / p).is_file()
        or sha256((folder / p).read_bytes()).hexdigest() != h
    ]
    if extra or wrong:
        raise ValueError(
            f"Different or missing files {wrong}, extra files {sorted(extra)}"
        )
    return len(expected)


def create(replay):
    (root / "target").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root / "target", prefix="source-") as tmp:
        base = Path(tmp)
        archive = base / name
        hashes = {}
        with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=5) as z:
            for file in inputs():
                hashes[str(file)] = sha256((root / file).read_bytes()).hexdigest()
                z.write(root / file, "floor-it/" + str(file))
            z.writestr(
                "floor-it/SHA256SUMS.txt",
                "".join(f"{h}  {n}\n" for n, h in hashes.items()),
            )
        project = base / "thrum-projects"
        folder = project / "floor-it"
        sp.run(["ditto", "-x", "-k", archive, project], check=True)
        for file, digest in hashes.items():
            f = folder / file
            if sha256(f.read_bytes()).hexdigest() != digest or (
                f.suffix == ".command" and not os.access(f, os.X_OK)
            ):
                raise ValueError(f"Bad extraction of {file}")
        info = {
            "files": len(hashes),
            "bytes": archive.stat().st_size,
            "sha256": sha256(archive.read_bytes()).hexdigest(),
            "verified_extraction": True,
        }
        if replay:
            (base / "thrum-studio").symlink_to(
                studio.resolve(), target_is_directory=True
            )
            info["regenerated_matching"] = reproduce(folder)
        archive.replace(root / name)
        (root / "evidence/source.json").write_text(json.dumps(info, indent=2) + "\n")
        print(name, info, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--replay",
        action="store_true",
        help="Rebuild the models, worlds and sounds in the extracted folder and compare each file.",
    )
    create(parser.parse_args().replay)
