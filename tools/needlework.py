"""Short curly yarn under the silhouette fibres. Work in the loom's flat coordinates."""

from functools import lru_cache

import cv2
import numpy as np
from PIL import Image

from shop import HOME, Finish, relief


def yarn_field(size, seed, pile):
    """Individual strands bend with the lock, so the colour and normal agree."""
    rng = np.random.default_rng(seed)
    y, x = np.indices((size, size), dtype=np.float32)

    def field(period):
        n = round(size / period)
        source = rng.standard_normal((n, n), dtype=np.float32)
        return cv2.resize(source, (size, size), interpolation=cv2.INTER_CUBIC)

    spin = field(23) + field(9) * 0.39
    dx = np.cos(spin)
    dy = np.sin(spin)
    yarn = field(1.7)
    twist = np.zeros_like(yarn)
    for k in (-2.4, -1.2, 0.0, 1.2, 2.4):
        twist += cv2.remap(
            yarn, x + dx * k, y + dy * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP
        )
    twist /= twist.std()
    warp = (x + 1.6 * spin + 0.77 * np.sin(y * 0.37)) * 0.98
    weft = (y + 0.64 * np.cos(warp * 0.5) + 1.24 * field(17)) * 0.87
    thread = np.cos(warp) * np.sin(weft)
    loops = field(4.2) * 0.64 + field(2.2) * 0.36
    surface = twist * 0.44 + loops * pile + thread * (1.13 - pile * 0.94)
    return surface, spin


def yarn_face(rgb, bump, seed, pile=1.0):
    """Resolve the gaps and tips of the yarn while retaining the print's soft edges."""
    grain, _ = yarn_field(len(rgb), seed, pile)
    # Shadows in the valleys must survive even where the driver sees the throw
    # almost edge-on and the normal map has already lost its finest mip levels.
    locks = np.clip(grain, -2.0, 2.0)
    dyestuff = rgb * (1 + 0.107 * locks[..., None]) + 3.1 * locks[..., None]
    depth = rgb.mean(axis=-1, dtype=np.float32)
    relief_map = (depth - cv2.GaussianBlur(depth, (0, 0), 4.7)) / 33 + locks
    normal = relief(relief_map, bump)
    return np.clip(dyestuff, 0, 255).astype(np.uint8), normal.astype(np.uint8)


@lru_cache(maxsize=1)
def throws():
    # Keep one atlas, shared by the pile and ends. The UV island of each throw
    # has a full rim inside its own quadrant, including the hem and every loop.
    with Image.open(HOME / "art/bedroom/throw.png") as im:
        rgb = np.asarray(im.convert("RGB"))
    side = 1536
    dye = np.empty((2 * side, 2 * side, 3), np.uint8)
    normals = np.empty_like(dye)
    for i, patch in enumerate(np.split(rgb, 2)):
        for j, plate in enumerate(np.split(patch, 2, axis=1)):
            k = 2 * i + j
            face = cv2.resize(plate, (side, side), interpolation=cv2.INTER_CUBIC)
            tile = np.s_[i * side : (i + 1) * side, j * side : (j + 1) * side]
            dye[tile], normals[tile] = yarn_face(
                face, (0.53, 0.31, 0.41, 0.34)[k], 80 + k, (1.0, 0.31, 0.69, 0.19)[k]
            )
    return Finish(
        "Saturday knits", roughness=0.948, diffuse=dye, normal=normals, two_sided=True
    )


def star_mask(x, z):
    return 1.019 + 0.335 * np.cos(np.arctan2(x, z) * 5 + 0.79) - np.hypot(x, z)


# The toy box and workbench sit in front of this same rug. Both only see the
# front quarter of the circular cut. Give it all the available texels.
CUT = 11.84


@lru_cache(maxsize=2)
def indigo(centre_x, centre_z):
    n = 1536
    z, x = (np.indices((n, n), dtype=np.float32) + 0.5) * (CUT / n)
    w, wander = yarn_field(n, 7912, 0.87)
    star = star_mask(x - centre_x, z - centre_z)
    soft = np.clip(0.5 + (star + 0.019 * w) * 29, 0, 1)
    dye = np.array([18, 75, 126], np.float32) + soft[..., None] * np.array(
        [232, 147, 45], np.float32
    )
    rolled = np.exp(-((star / 0.042) ** 2))
    tuft = np.clip(1.0 + 0.173 * w + 0.073 * wander - 0.19 * rolled, 0.5, 1.41)
    height = w + wander * 0.31 + soft * 0.84 - 0.43 * rolled
    return Finish(
        "Star pile",
        diffuse=dye * tuft[..., None],
        normal=relief(height, 0.676),
        roughness=0.935,
    )
