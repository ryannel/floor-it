"""The toys can drive across any of the soft things left on the floor.

Use the actual coarse face of the material for tyre contact. The loose
ends of the wool are visual, like the tips of the lawn outside.
"""

from functools import lru_cache

from PIL import Image
import numpy as np
from paths import HOME, Y, smooth
from roadway import Coating, lays
from shop import Finish, relief, sw, line, tufts, unit


@lru_cache(None)
def fabrics():
    with Image.open(HOME / "art/bedroom/throw.png") as im:
        rgb = np.asarray(im.convert("RGB"))
    # One square scanner atlas, 2 by 2. Derive a normal from small detail in
    # the yarn, leaving the colour of the prints out of the larger folds.
    luma = rgb.mean(axis=-1, dtype=float)
    tuft = (
        luma
        - sum(np.roll(luma, shift, axis) for axis in (0, 1) for shift in (-3, 3)) * 0.25
    )
    return Finish(
        "Saturday knits",
        roughness=0.948,
        diffuse=rgb,
        normal=relief(tuft / 26.0, 0.486),
        two_sided=True,
    )


def profile(w, centre, radius, angles, station):
    """Fit the masking tape to a rug. The edge facing the room is free."""
    if station is None:
        return np.full_like(angles, radius)
    begin, end = station
    s = np.linspace(begin, end, 101)
    points = np.array([w.point(t, 7.99)[::2] for t in s]) - centre
    phi = np.unwrap(np.arctan2(points[:, 1], points[:, 0]))
    assert np.diff(phi).min() > 0.0
    distance = np.linalg.norm(points, axis=1)
    theta = (angles - phi.mean() + np.pi) % (2 * np.pi) + phi.mean() - np.pi
    taper = smooth((theta - phi[0]) / 0.59) * smooth((phi[-1] - theta) / 0.59)
    edge = np.interp(theta, phi, distance)
    return radius + (edge - radius) * taper


def piece(a, w, index, origin, radius, station, top, face, dye):
    rng = np.random.default_rng(216 + index)
    c = np.array(origin)
    count = int(np.ceil(radius * 6.43))
    theta = np.linspace(0, 2 * np.pi, count + 1)
    outward = np.stack((np.cos(theta), np.sin(theta)), axis=-1)
    extent = profile(w, c, radius, theta, station)
    h = [0.215, 0.127, 0.158, 0.244][index]
    ruffle = 0.135 * np.sin(theta * 13 + index) + 0.097 * np.cos(theta * 19)
    extent = extent + ruffle
    rows = np.array(
        [0.005, 0.177, 0.379, 0.6, 0.72, 0.81, 0.88, 0.92, 0.952, 0.977, 1.0]
    )
    radius_at = extent[None, :] * rows[:, None]
    xz = c + radius_at[:, :, None] * outward
    rolled = extent[None, :] - radius_at
    x, z = xz.transpose(2, 0, 1)
    # A shallow hem over a compressible underlay. No upright flange. The
    # middle of the throw has a few rumples left after the children sat on it.
    grain = np.cos(1.51 * x + 0.25 * z) * np.sin(0.71 * z - 0.436 * x)
    folded = (0.064 if index in (1, 3) else 0.027) * np.sin(0.834 * x - 0.63 * z)
    height = 0.001 + smooth(rolled / 2.09) * (h + folded + 0.018 * grain)
    xyz = np.stack([x, height, z], axis=-1)
    angle = np.radians(face)
    cs, sn = np.cos(angle), np.sin(angle)
    turn = np.array([[cs, sn], [-sn, cs]])
    uv = 0.5 * (
        np.array([index % 2, index // 2])
        + 0.5
        + 0.489 * rows[:, None, None] * (outward @ turn)
    )
    tint = sw("Fleece piping", dye, 0.86)
    with lays(a, top):
        a.grid(fabrics(), xyz, uv)
        middle = np.vstack(
            [np.array([*origin[:1], height[0].mean(), origin[1]]), xyz[0]]
        )
        # The grid runs clockwise around the rug. Look up from the floor.
        a.mesh(
            fabrics(),
            middle,
            np.tile(Y, (count + 2, 1)),
            np.vstack([uv[0, :-1].mean(axis=0), uv[0]]),
            [[0, i + 2, i + 1] for i in range(count)],
        )

    # A bound edge, with paired stitches at irregular intervals.
    hem = xyz[-2] + Y * 0.021
    line(a, tint, hem, 0.057, 5)
    line(a, tint, xyz[-3] + Y * 0.014, 0.024, 4)
    for i in range(0, count, 2):
        a.bar(tint, xyz[-3, i], hem[i], 0.023, 4)
    # Short blades with a little sideways nap. Reserve the denser loops
    # for the edge and for the spot where the wheels brush past the lens.
    n = int(305 * radius)
    j = rng.integers(0, count, n)
    k = rng.choice([6, 7, 8, 9], p=[0.12, 0.18, 0.38, 0.32], size=n)

    def mix(first, second):
        t = rng.random((n, 1))
        return first * (1 - t) + second * t

    roots = mix(mix(xyz[k, j], xyz[k, j + 1]), mix(xyz[k - 1, j], xyz[k - 1, j + 1]))
    tips = Y * rng.uniform(0.058, h * 1.14, (n, 1)) + rng.normal(0, 0.049, size=(n, 3))
    lint = sw(
        "Fleece", [0x2061AE, 0x552F6D, 0xB73336, 0x2F7F85][index], 0.946, two_sided=True
    )
    tufts(
        a,
        lint,
        roots - 0.019 * Y,
        tips,
        0.072,
        normals=unit(tips + Y * 0.36),
        segments=1,
        seed=609 + index,
    )


def dress(a, w):
    piece(a, w, 0, (-17.0, -72.0), 17.15, (67.0, 185.0), Coating.SHAG, -44, 0xFFBD3B)
    piece(a, w, 1, (182.0, -63.0), 23.81, (338.0, 500.0), Coating.QUILT, 6, 0xDF8136)
    piece(a, w, 2, (185.0, 37.0), 18.8, (736.0, 883.0), Coating.FLEECE, -7, 0xF5CD73)
    piece(a, w, 3, (28.32, -12.1), 18.95, None, Coating.QUILT, 17, 0xE49D39)
