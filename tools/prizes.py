"""What the child cut out with safety scissors before the race."""

from functools import lru_cache

import numpy as np
from PIL import Image

from shop import HOME, Y, Finish, relief, sw, unit, rot_y

PAGE = HOME / "art/bedroom/shoebox.png"
EDGE = sw("Rough scissor cut", 0xD5B387, 0.929)
# Outline in pixels of the actual scrap, clockwise. Leave a margin of
# bare paper, even if a few very enthusiastic strokes run off the edge.
CUTS = (
    (
        (206, 205),
        (
            (251, 4),
            (276, 8),
            (267, 116),
            (402, 106),
            (416, 135),
            (300, 235),
            (365, 367),
            (345, 386),
            (203, 306),
            (73, 409),
            (53, 394),
            (114, 241),
            (6, 193),
            (11, 157),
            (148, 123),
        ),
    ),
    (
        (614, 202),
        (
            (635, 13),
            (669, 12),
            (716, 119),
            (806, 134),
            (825, 171),
            (747, 255),
            (779, 363),
            (756, 384),
            (623, 338),
            (474, 399),
            (449, 381),
            (480, 265),
            (421, 201),
            (421, 149),
            (553, 123),
        ),
    ),
)


@lru_cache(maxsize=1)
def wax():
    with Image.open(PAGE) as source:
        grey = np.mean(np.asarray(source.convert("RGB")), axis=2)
    tooth = grey - sum(np.roll(grey, d, k) for k in (0, 1) for d in (-1, 1)) * 0.25
    return Finish(
        "Crayon prizes",
        roughness=0.821,
        two_sided=True,
        diffuse=PAGE.read_bytes(),
        normal=relief(tooth * 0.011, 0.51),
    )


def scrap(a, index, at, width, angle):
    center, corners = CUTS[index]
    outline = np.array(corners, float) - center
    # Short scissor strokes. Preserve a clear line from the middle to
    # the edge so the curled paper has a continuous, single-sided top.
    rng = np.random.default_rng(795 + index)
    rim = []
    for p, q in zip(outline, np.roll(outline, -1, axis=0)):
        steps = int(np.ceil(np.linalg.norm(q - p) / 21.0))
        part = np.linspace(p, q, steps, endpoint=False)
        part[1:] += rng.uniform(-1.48, 1.48, (steps - 1, 2))
        rim.extend(part)
    rim = np.array(rim)
    assert np.all(np.diff(np.unwrap(np.arctan2(rim[:, 1], rim[:, 0]))) > 0.0)
    rim = np.vstack((rim, rim[:1]))
    # No hidden flat backing. One slightly curled sheet with a cut edge.
    coords = np.linspace(0.08, 1.0, 12)[:, None, None] * rim[None, :, :]
    x, z = np.moveaxis(coords / 411.0, -1, 0)
    ear = np.maximum(0.0, x * (1 - 2 * index) - 0.07 * z)
    fold = 1.94 * ear**4 + 0.723 * np.maximum(0.0, z) ** 4
    local = np.stack((x, fold + 0.006, z), -1)
    rot = rot_y(angle)
    points = at + (width * local) @ rot
    tex = (coords + center) / 1254.0
    norm = (
        unit(
            np.stack(
                (
                    -7.76 * (1 - 2 * index) * ear**3,
                    np.ones_like(x),
                    0.5432 * ear**3 - 2.892 * np.maximum(0.0, z) ** 3,
                ),
                -1,
            )
        )
        @ rot
    )
    a.grid(wax(), points, tex, normal=norm)
    n = len(rim)
    cap = [[0, i + 2, i + 1] for i in range(n - 1)]
    a.mesh(
        wax(),
        np.vstack((at + Y * width * 0.006, points[0])),
        np.vstack((Y, norm[0])),
        np.vstack((np.array(center) / 1254.0, tex[0])),
        cap,
    )
    a.grid(EDGE, np.stack((points[-1], points[-1] - Y * width * 0.006)))
