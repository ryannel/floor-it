"""Common inputs for the Floor It toy recipes. All manufacturing runs locally."""

from pathlib import Path
import sys
import os

HOME = Path(__file__).resolve().parents[1]
STUDIO = (HOME.parents[1] / "thrum-studio").resolve()
CRAFT = Path(os.environ.get("FLOOR_IT_CRAFT", STUDIO / "world-builder/craft")).resolve()
KITS = STUDIO / "assets/assets"
os.environ["THRUM_OFFLINE"] = "1"
sys.path.insert(0, str(CRAFT))
from thrum_pipeline.asset.fabrication import Assembly, Finish, relief, scatter, unit

import numpy as np
from math import pi, tau, sin, cos, sqrt


def rot_x(a):
    s, c = sin(a), cos(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, s], [0.0, -s, c]])


def rot_y(a):
    c, s = cos(a), sin(a)
    return np.array([[c, 0.0, -s], [0.0, 1.0, 0.0], [s, 0.0, c]])


def rot_z(a):
    s, c = sin(a), cos(a)
    return np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])


def save(part, folder, name):
    file = HOME / "assets" / folder / f"{name}.glb"
    file.parent.mkdir(parents=True, exist_ok=True)
    stats = part.save(file)
    print(
        f"{name:<22} {stats['triangles']:>8} triangles   {stats['bytes'] / 1e6:>5.2f} MB",
        flush=True,
    )
