"""Fetch the pinned engine in a new workspace, build Thrum and cook Floor It."""

import argparse
import os
from pathlib import Path
import subprocess as sp
import tempfile

game = Path(__file__).resolve().parents[1]
studio = game.parents[1] / "thrum-studio"
engine = studio / "engine"
patch = game / "evidence/thrum-engine.patch"
revision = (game / "evidence/engine-base.txt").read_text().strip()
upstream = "https://github.com/thrum-engine/thrum.git"


def command(cwd, *args):
    sp.run(args, cwd=cwd, check=True)


def provision():
    """Never rebase or reset an existing studio checkout."""
    if engine.exists() or engine.is_symlink():
        is_patched = (
            sp.run(
                ["git", "-C", engine, "apply", "--reverse", "--check", patch],
                stderr=sp.DEVNULL,
            ).returncode
            == 0
        )
        if not is_patched:
            raise SystemExit(
                f"Keeping the existing {engine} unchanged. This game needs the pinned "
                "Thrum patch. See docs/BUILD.md to create a separate workspace."
            )
        return

    studio.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="assemble-", dir=studio) as scratch:
        target = Path(scratch) / "engine"
        command(scratch, "git", "init", "-q", target)
        command(target, "git", "remote", "add", "origin", upstream)
        command(target, "git", "fetch", "--depth=1", "origin", revision)
        command(target, "git", "checkout", "--detach", revision)
        command(target, "git", "apply", "--check", patch)
        command(target, "git", "apply", patch)
        command(target, "git", "apply", "--reverse", "--check", patch)
        target.rename(engine)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prepare-only",
        action="store_true",
        help="Stop after restoring the SDK sources",
    )
    parser.add_argument(
        "--mac", action="store_true", help="Also package the game for this Mac"
    )
    args = parser.parse_args()
    if args.prepare_only and args.mac:
        parser.error("Choose either --prepare-only or --mac")
    # Avoid a late build failure when a clone only has Git LFS pointer files.
    for folder in ("assets", "src"):
        for path in (game / folder).rglob("*"):
            if (
                path.is_file()
                and path.stat().st_size < 1024
                and path.read_bytes().startswith(
                    b"version https://git-lfs.github.com/spec/"
                )
            ):
                raise SystemExit(
                    f"Git LFS content missing at {path}. Run git lfs pull first."
                )
    os.environ.update(THRUM_HOME=str(game / ".thrum"), THRUM_OFFLINE="1")
    provision()
    if args.prepare_only:
        return
    command(engine, "./dev", "cargo", "build", "-p", "thrum-cli")
    command(game, engine / "target/debug/thrum", "check", "--cook")
    if args.mac:
        command(game, "./tools/package.command")


if __name__ == "__main__":
    main()
