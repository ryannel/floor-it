"""A hand-me-down oak floor, with softened board edges and worn varnish."""

from functools import lru_cache
from dataclasses import replace
from random import Random

import cv2
import numpy as np
from PIL import Image

from shop import HOME, Finish, relief, scatter, sw


@lru_cache(None)
def lacquer():
    source = HOME / "art/bedroom/oak.png"
    # Each board used to stretch a single sample to its whole length.
    # Run the pores along the board and feather one end of the grain
    # into the other for long runs. Only one set of maps for the room.
    n = 2048
    with Image.open(source) as scan:
        base = np.asarray(scan.convert("RGB"), np.float32)
    image = cv2.resize(base, (n, n + 192), interpolation=cv2.INTER_CUBIC)
    mix = np.linspace(0, 1, 192, dtype=np.float32)[:, None, None]
    mix = mix * mix * (3 - 2 * mix)
    image[:192] = image[:192] * mix + image[n:] * (1 - mix)
    image = image[:n]
    # Narrow pores in the late wood, with a shallower mark across the
    # run. These remain visible after fine normal detail falls away.
    rng = np.random.default_rng(864)
    channel = rng.standard_normal((n, n), dtype=np.float32)
    pore = cv2.GaussianBlur(channel, (3, 21), sigmaX=0.56, sigmaY=3.63)
    pore = np.clip(pore / pore.std(), -2.5, 2.5)
    grain_mark = pore * 3.13 - np.maximum(0, -pore - 0.794) ** 2 * 8.29
    image += (grain_mark + channel * 1.94)[..., None]
    pores = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    high = pores - cv2.GaussianBlur(pores, (0, 0), 2.45)
    high /= max(1.0, float(high.std()))
    cuts = np.clip(-high - 0.81, 0.0, 2.18)
    film = scatter(n, 826, (3, 5, 16, 51, 184))
    marks = np.zeros_like(high)
    for _ in range(650):
        x, y = rng.integers(0, n, 2)
        w, h = rng.integers(17, 74, 2)
        angle = rng.uniform(-180.0, 180.0)
        cv2.ellipse(
            marks,
            (int(x), int(y)),
            (int(w), int(h)),
            angle,
            0.0,
            rng.uniform(4.0, 56.0),
            rng.uniform(0.07, 1.0),
            1,
        )
    scratches = cv2.GaussianBlur(marks, (0, 0), 0.64)
    tooth = (
        np.clip(high, -2.0, 2.0) * 0.026
        - cuts * 0.051
        + film * 0.037
        - scratches * 0.29
    )
    # Catch the window in narrow streaks where bare feet have polished
    # the grain. Broader wear breaks the reflection before the next bend.
    pores = cv2.GaussianBlur(high, (5, 31), sigmaX=0.712, sigmaY=7.4)
    grain = np.clip(pores / max(0.001, float(pores.std())), -2.35, 2.35)
    tooth += grain * 0.073 + 0.039 * pore
    rough = np.clip(
        0.704 + 0.071 * film + 0.101 * cuts + scratches * 0.41 - grain * 0.066,
        0.384,
        1.0,
    )
    full = np.full_like(high, 255.0)
    return Finish(
        "Worn shellac",
        roughness=0.573,
        metal=0.0,
        diffuse=image,
        normal=relief(tooth, 0.75),
        orm=np.stack((full * (1.0 - 0.031 * cuts), 255 * rough, full), axis=-1),
    )


def boards(a, x, z, width, depth):
    rng = Random(471)
    # Share all three maps, but choose the run of grain separately on each board.
    tones = [
        replace(
            lacquer(), rgb=tuple(int(k * t) for k, t in zip(c, (0.801, 0.735, 0.659)))
        )
        for c in (
            (234, 226, 221),
            (249, 241, 233),
            (239, 234, 232),
            (244, 228, 210),
            (254, 249, 242),
            (225, 215, 211),
            (248, 236, 225),
        )
    ]
    w = 6.9
    for i in np.arange(x - width * 0.5, x + width * 0.5, w):
        k = z - depth * 0.5 - rng.uniform(0, 55)
        while k < z + depth * 0.5:
            length = rng.uniform(51, 74)
            m = rng.choice(tones)
            # Opposing shoulders meet over a very narrow, dark hairline.
            # A broad round-over gives the already worn edges a rolling glint.
            across = np.array(
                [
                    0.0,
                    0.021,
                    0.065,
                    0.132,
                    0.426,
                    w - 0.426,
                    w - 0.132,
                    w - 0.065,
                    w - 0.021,
                    w,
                ]
            )
            along = np.array(
                [
                    0.0,
                    0.04,
                    0.135,
                    0.41,
                    length - 0.41,
                    length - 0.135,
                    length - 0.04,
                    length,
                ]
            )
            u, v = np.meshgrid(across, along)
            lip = np.array(
                [
                    -0.036,
                    -0.018,
                    -0.0052,
                    -0.0009,
                    0.0,
                    0.0,
                    -0.0009,
                    -0.0052,
                    -0.018,
                    -0.036,
                ]
            )
            end = np.array([-0.025, -0.009, -0.002, 0.0, 0.0, -0.002, -0.009, -0.025])
            he = -0.003 + np.minimum(lip, end[:, None])
            slope = np.array(
                [0.481, 0.324, 0.114, 0.028, 0.0, 0.0, -0.028, -0.114, -0.324, -0.481]
            )
            edge = np.array([0.364, 0.177, 0.053, 0.0, 0.0, -0.053, -0.177, -0.364])
            normal = np.stack(
                [-slope + u * 0.0, np.ones_like(u), edge[:, None] + v * 0.0], -1
            )
            normal = normal / np.linalg.norm(normal, axis=-1, keepdims=True)
            window = rng.uniform(0.446, 0.669)
            phase = rng.uniform(0.02, 0.98 - window)
            # Avoid a repeated knot and maintain the scale of the pores.
            col = u / w if rng.random() < 0.5 else 1.0 - u / w
            row = v / length if rng.random() < 0.5 else 1.0 - v / length
            # Vary the start along the fibre, keeping the grain width in
            # scale across boards. The straight joint can pass right under
            # the camera in both the cockpit and split-screen views.
            run = phase * 7.333 + row * length / 18.39
            uv = np.stack([phase + window * col, run], axis=-1)
            a.grid(m, np.stack([i + u, he, k + length - v], axis=-1), uv, normal)
            k += length
    a.box(sw("Between boards", 0x6B412C), (x, -0.145, z), (width + 20, 0.18, depth + 8))
