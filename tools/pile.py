"""The toys can drive across any of the soft things left on the floor.

Use the actual coarse face of the material for tyre contact. The loose
ends of the wool are visual, like the tips of the lawn outside.
"""

from functools import lru_cache

from PIL import Image
import numpy as np
from paths import HOME, Y, smooth
from roadway import Coating, lays
from shop import Finish, relief, sw, line, unit
from thrum_pipeline.asset.fabrication.loops import loops
from thrum_pipeline.asset.fabrication.nap import grid_roots, nap as brush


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
        normal=relief(tuft / 26.0, 0.317),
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
    nap(a, index, xyz, uv, rng)
    brushed(a, index, xyz, uv, rng)


def brushed(a, index, xyz, uv, rng):
    """Short wool tufts, in a different state of wear on each throw."""
    soft = index == 0
    # Lay the long yarn in small locks. Press down a loose arc swept by
    # wheels and feet. At the binding there is only the cloth itself.
    count = (59971, 41901, 35632, 42797)[index]
    root, normal, at = grid_roots(xyz, uv, count, seed=373 + index)
    x, _, z = root.T
    radius = np.linalg.norm((at * 2.0) % 1.0 - 0.5, axis=1)
    roll = smooth((0.483 - radius) / 0.016)
    nap_height = (0.168, 0.082, 0.092, 0.103)[index]
    comb = 2.177 * np.cos(x * 1.44 + np.sin(z * 1.14)) + 1.967 * np.sin(
        z * 1.61 - 0.335 * x
    )
    comb += 0.417 * np.sin(x * 4.77 - z * 4.226)
    tuft = np.cos(comb + 2.331) * 0.162 + 1.006
    # A few flattened paths near the edge. The toys can still roll across
    # the springy yarn because the support triangles stay in the backing.
    flattened = np.exp(
        -(((radius - 0.413 - 0.022 * np.sin(x + 0.44 * z)) / 0.019) ** 2)
    )
    height = (
        (1.0 - 0.61 * flattened)
        * roll
        * tuft
        * nap_height
        * rng.uniform(0.74, 1.31, count)
    )
    locks = np.column_stack((np.cos(comb), np.zeros(count), np.sin(comb)))
    fine = Finish("Fibres / brushed wool", diffuse=fabrics().diffuse, roughness=0.962)
    for k in range(2 if soft else 1):
        scatter = rng.uniform(-0.871, 0.871, count)
        angle = comb + scatter + k * 1.429
        travel = rng.uniform(0.093, 0.226, count) * (1.0 if soft else 1.105)
        p = root - 0.018 * normal
        if k:
            p += locks * 0.034 - normal * 0.019
        active = roll > 0.08
        lift = (height + 0.022) / (0.79 * travel)
        broad = (
            rng.uniform(0.028, 0.058, count)
            if soft and k == 1
            else rng.uniform(0.042, 0.089, count)
        )
        direction = np.column_stack((np.cos(angle), np.zeros(count), np.sin(angle)))
        # Gloss follows the winding of the backing. Each swatch is small
        # enough to stay on its own side of a stripe on the printed rug.
        brush(
            a,
            fine,
            p[active],
            normal[active],
            direction[active],
            travel[active],
            broad[active],
            lift=lift[active],
            curl=0.157,
            seed=188 + k,
            steps=3 if soft else 2,
            uv=at[active],
            swatch=(0.00184, 0.00231),
        )


def nap(a, index, xyz, uv, rng):
    """Comb yarn back behind the binding. Dye runs through individual loops."""
    count = xyz.shape[1] - 1
    # Keep loops on the throw footprint. The first strand begins just inside
    # the seam. Space them according to arc length, even on a pinched corner.
    edge = xyz[-2]
    arc = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=-1))]
    total = arc[-1]
    soft = index == 0
    spacing = 0.107 if soft else 0.147
    strands = int(total / spacing)
    rows = 6 if soft else 4
    row, column = np.indices((rows, strands)).reshape(2, -1)
    n = len(row)
    q = total * (column + rng.uniform(0.09, 0.92, n)) / strands
    j = np.minimum(np.searchsorted(arc, q, side="right") - 1, count - 1)
    w = (q - arc[j]) / (arc[j + 1] - arc[j])
    rolled = spacing * (0.77 + row * 1.03 + rng.uniform(-0.24, 0.24, n))
    # Work in the same piecewise triangles as the contact mesh. Interpolating
    # the UVs here follows all four patterns, right across a rumple.
    lanes = np.linalg.norm(edge[j, None] - xyz[:-1, j].transpose(1, 0, 2), axis=-1)
    k = (lanes > rolled[:, None]).sum(axis=1) - 1
    assert k.min() >= 0 and k.max() + 1 < len(xyz) - 1
    d = (lanes[np.arange(n), k] - rolled) / (
        lanes[np.arange(n), k] - lanes[np.arange(n), k + 1]
    )

    def sample(data):
        # The grid splits each quad along its 00 to 11 diagonal.
        return (
            data[k, j] * (1.0 - np.maximum(w, d))[:, None]
            + data[k, j + 1] * np.maximum(0.0, w - d)[:, None]
            + data[k + 1, j] * np.maximum(0.0, d - w)[:, None]
            + data[k + 1, j + 1] * np.minimum(w, d)[:, None]
        )

    roots = sample(xyz)
    print_at = sample(uv)
    tangent = unit(edge[j + 1] - edge[j])
    out = unit(np.cross(Y, tangent))
    run = rng.uniform(-0.916, 0.916, n) + 0.28 * np.cos(q * 2.7)
    across = np.cos(run)[:, None] * tangent + np.sin(run)[:, None] * out
    across[:, 1] = 0.0
    # A gentle lay and a mottled varying height. Below this relief lies the
    # squashable backing. Stop the tubes underneath it at both ends.
    tuft_size = (
        (1.054 if soft else 0.961)
        * (1.0 - 0.39 * (row / rows) ** 2)
        * (
            1.0
            + 0.072 * np.sin(q * 2.74)
            + 0.077 * np.cos(q * 1.39 + rolled * 3.0)
            + rng.uniform(-0.158, 0.158, n)
        )
    )
    half = 0.084 * tuft_size
    lean = (
        np.cross(across, Y)
        * (np.sin(q * 1.177 + row * 0.391) * 0.19 + rng.uniform(-0.131, 0.224, n))[
            :, None
        ]
    )
    p = roots - Y * (0.044 * tuft_size[:, None])
    h = (1.297 if soft else 1.156) * half
    loops(
        a,
        yarn(),
        p,
        (Y + lean) * h[:, None],
        across * half[:, None],
        (0.387 * half),
        uv=print_at,
        swatch=(0.0028, 0.0047),
        steps=7,
        sides=5,
    )

    # Little broken ends catch the light over the round yarn. Lay them
    # back down near the binding, where a child has rubbed the loops flat.
    if soft:
        sweep = unit(np.cross(Y, across))
        for sign in (-1.0, 1.0):
            direction = unit(
                sweep * sign + across * rng.uniform(-0.67, 0.67, n)[:, None]
            )
            distance = rng.uniform(0.077, 0.16, n)
            brush(
                a,
                yarn(),
                roots - Y * 0.017 + sign * 0.034 * across,
                Y,
                direction,
                distance,
                rng.uniform(0.023, 0.055, n),
                lift=(h + 0.012) * rng.uniform(0.72, 1.34, n) / (0.79 * distance),
                curl=0.23,
                uv=print_at,
                swatch=(0.00143, 0.00193),
                seed=233 + int(sign),
                steps=3,
            )


@lru_cache(maxsize=1)
def yarn():
    # The uncompressed yarn inherits the print, with its own round profile.
    return Finish("Wool loops", roughness=0.897, diffuse=fabrics().diffuse)


def dress(a, w):
    piece(a, w, 0, (-26.07, -71.78), 15.341, (67.0, 185.0), Coating.SHAG, -44, 0xFFBD3B)
    piece(a, w, 1, (182.0, -63.0), 23.81, (338.0, 500.0), Coating.QUILT, 6, 0xDF8136)
    piece(a, w, 2, (185.0, 37.0), 18.8, (736.0, 883.0), Coating.FLEECE, -7, 0xF5CD73)
    piece(a, w, 3, (28.32, -12.1), 18.95, None, Coating.QUILT, 17, 0xE49D39)
