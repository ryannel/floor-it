"""Measure each closed toy in metres. The game and passing planner share one footprint."""

import hashlib
import json
from pathlib import Path
import numpy as np
import trimesh
from bench import GUESTS
from foundry import NAMES

HOME = Path(__file__).resolve().parents[1]


def main():
    report = {}
    heights = []
    code = [
        "//! Measured from the hinged cars in their resting pose by tools/bumpers.py.",
        "//! Half width, front reach, rear reach, in game metres.",
    ]
    for name, prefix, keys in (("DRIVERS", "", NAMES), ("GUESTS", "rivals", GUESTS)):
        code.append(f"pub const {name}: [[f32; 3]; {len(keys)}] = [")
        for key in keys:
            f = HOME / "art/rigged" / prefix / (key + ".glb")
            g = trimesh.load_scene(f, process=False)
            low, high = g.bounds
            size = np.array([max(abs(low[0]), high[0]), -low[2], high[2]])
            assert np.all(size > [0.48, 0.93, 1.05]) and np.all(
                size < [1.42, 1.91, 1.87]
            ), (key, size)
            size = np.ceil(size * 1000) * 0.001
            height = float(np.ceil(high[1] * 1000) * 0.001)
            heights.append((key, height))
            report[key] = dict(
                height=round(height, 3),
                half=round(size[0], 3),
                front=round(size[1], 3),
                rear=round(size[2], 3),
                source=hashlib.sha256(f.read_bytes()).hexdigest(),
            )
            code.append("    [" + ", ".join(f"{h:.3f}" for h in size) + "], // " + key)
        code.append("];")
    code.append("/// Tallest point including the roof load, roll bar or spoiler.")
    code.append(f"pub const HEIGHT: [f32; {len(heights)}] = [")
    for key, height in heights:
        code.append(f"    {height:.3f}, // {key}")
    code.append("];")
    (HOME / "src/sizes.rs").write_text("\n".join(code) + "\n")
    (HOME / "evidence/footprints.json").write_text(json.dumps(report, indent=2) + "\n")
    print("bumper widths from", len(report), "exports")


if __name__ == "__main__":
    main()
