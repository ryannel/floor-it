"""Short-pile fabric cut from the same material for the backing and the tips."""

from shop import *
from atelier import scan
from dataclasses import replace
from thrum_pipeline.asset.fabrication.nap import nap


def cloth(name, col, slot, variation, bump):
    sample = scan("plush", slot)
    value = sample.mean(axis=2)
    wide = cv2.GaussianBlur(value, (0, 0), 3.7)
    high = (value - wide) / max((value - wide).std(), 1.0)
    low = (wide - wide.mean()) / max(wide.std(), 1.0)
    # Preserve the locks in the colour as the surface normals recede.
    swell = 0.69 * low + 0.65 * high
    pigment = np.array(rgb(col)) * np.clip(
        1.0 + variation * swell[..., None], 0.55, 1.26
    )
    rough = np.clip(0.94 + 0.026 * high, 0.82, 1.0)
    ao = 1.0 - 0.094 * np.maximum(0.0, np.tanh(-0.85 * swell))
    orm = 255.0 * np.stack((ao, rough, np.zeros_like(value)), axis=-1)
    return Finish(
        name,
        diffuse=pigment,
        normal=relief(0.64 * high + low, bump),
        orm=orm,
        roughness=0.91,
    )


honey = cloth("Straw mohair", 0xD79B5C, 0, 0.111, 0.269)
belly = cloth("Buttermilk plush", 0xF5CE97, 0, 0.072, 0.161)
suede = cloth("Brushed suede", 0xBD824A, 3, 0.094, 0.28)
ear_pad = cloth("Velour", 0xC9845A, 3, 0.108, 0.27)
orange_fur = cloth("Ginger", 0xDF8A41, 1, 0.101, 0.193)
sock = cloth("White ruff", 0xFFE7CB, 1, 0.081, 0.224)
stripe = cloth("Tabby", 0x96411B, 1, 0.139, 0.23)
scarf = cloth("Hand knitted", 0xBF211D, 2, 0.173, 0.461)
stripe_yarn = cloth("Cuff yarn", 0xEFCE94, 2, 0.143, 0.454)
scarf_patch = cloth("Stitched heart", 0xB83126, 3, 0.128, 0.291)


@memo(None)
def ends(m):
    # A one-sided ribbon lies across the pad. Face the shaved surface
    # instead of reversing its lighting on the far side of the loop.
    return replace(m, name="Fibres / " + m.name, normal=None, orm=None)


def coat(
    a,
    m,
    o,
    size,
    n=1224,
    f=0.139,
    b=None,
    seed=1,
    *,
    smooth=False,
    stroke=None,
    press=False,
):
    """Sew an ellipsoid with the join behind it and the nap combed away from the head."""
    if b is None:
        b = np.eye(3)
    size = np.array(size)
    o = np.asarray(o)
    animal = m in (orange_fur, stripe, sock)
    knitted = m in (scarf, stripe_yarn)
    short = m in (suede, ear_pad, scarf_patch)
    # Locks near the muzzle are small enough to resolve at the car's window.
    pitch = 6.9 if animal else (3.81 if knitted else 4.9)
    wraps = max(1, round(tau * (size[0] + size[2]) * 0.5 / pitch))
    repeats = pi * 0.5 * (size[0] + size[1]) / pitch
    rng = np.random.default_rng(seed)
    offset = rng.uniform(size=2)

    def cut(s, t):
        x, y, z = np.sin(s) * np.cos(t), np.sin(t), np.cos(s) * np.cos(t)
        axis = np.stack([x, y, z], -1)
        normal = unit(axis / size) @ b
        point = (axis * size) @ b + o
        if not smooth:
            # Little hollows between mouthfuls of stuffing. Suppress this
            # around appliqué and the live cat's short facial hair.
            lump = (
                0.44 * np.sin(5.1 * x + 1.6 * y) * np.cos(8.7 * z - 0.7 * seed)
                + 0.71 * np.sin(5.9 * y - 2.2 * z + 0.26 * seed) * np.cos(5.5 * x)
                + 0.22 * np.sin(21.3 * x + 12.0 * y) * np.sin(17.0 * z + seed)
            )
            point += normal * lump[..., None] * f * (0.105 if animal else 0.393)
        if press:
            # Compress the underside where the weight sits on the floor.
            point[..., 1] = 0.004 + np.logaddexp(0.0, point[..., 1] * 7.3) / 7.3
        uv = np.stack([wraps * s / tau, -repeats * t / pi], -1) + offset
        return point, normal, uv

    sides = int(np.clip(32 + max(size) * 7, 42, 112))
    rows = sides // 2
    lng, lat = np.meshgrid(
        np.linspace(-pi, pi, sides + 1), np.linspace(-pi / 2, pi / 2, rows + 1)
    )
    shell, perp, mapped = cut(lng, lat)
    # Single triangles at the poles. Keep their tip UV between the adjoining
    # meridians, so the weave does not pinch into a spoke.
    k = np.arange((sides + 1) * (rows + 1), dtype=np.uint32).reshape(
        rows + 1, sides + 1
    )[:-1, :-1, None]
    low = k[1:] + np.array([0, 1, sides + 2], np.uint32)
    high = k[:-1] + np.array([0, sides + 2, sides + 1], np.uint32)
    mapped[0, :-1, 0] += 0.5 * wraps / sides
    mapped[-1, 1:, 0] -= 0.5 * wraps / sides
    a.mesh(m, shell, perp, mapped, np.vstack((low, high)))

    if n == 0:
        return
    # Adjacent strands in a lock share their lay, then separate a little
    # at the tips. Clumping breaks up the silhouette without a spiky halo.
    bundles = 2 if short else 3
    total = int(n * (0.66 if animal or short else 0.9))
    axial = unit(rng.normal(size=(total, 3)))
    parted = unit(
        np.repeat(axial, bundles, axis=0)
        + rng.normal(size=(total * bundles, 3)) * (0.066 / max(size))
    )
    angle = np.arctan2(parted[:, 0], parted[:, 2])
    incline = np.arcsin(parted[:, 1])
    points, normals, uv = cut(angle, incline)
    if stroke is None:
        if animal:
            lay = -Y * 0.82 - Z * 0.69 + X * (parted[:, :1] * 0.83)
        else:
            lay = (
                -Y
                + 0.61
                * np.c_[
                    np.sin(points[:, 1] * 1.8 + seed),
                    np.cos(points[:, 2]),
                    np.sin(points[:, 0] * 1.9),
                ]
            )
    else:
        lay = np.broadcast_to(stroke, normals.shape).copy()
    lay += np.repeat(rng.normal(size=(total, 3)), bundles, axis=0) * (
        0.23 if animal else 0.83
    )
    lay += rng.normal(size=lay.shape) * 0.129
    length = (
        f
        * np.repeat(rng.uniform(0.71, 1.24, total), bundles)
        * rng.uniform(0.63, 1.14, len(points))
    )
    width = f * (0.16 if animal else 0.213) * rng.uniform(0.46, 1.14, len(points))
    laydown = np.ones_like(length)
    if not animal and not knitted and not short:
        # Fur is rubbed flatter where the toy is held.
        laydown -= (
            0.69 * np.exp(-(((points[:, 1] - 12.0) / 2.63) ** 2)) * np.abs(parted[:, 0])
        )
    if press:
        laydown *= np.clip(points[:, 1] / 0.356, 0.054, 1.0)
    length *= laydown
    nap(
        a,
        ends(m),
        points - normals * (0.17 * length[:, None]),
        normals,
        lay,
        length,
        width,
        lift=0.51 if animal else 0.91,
        curl=0.083 if animal else 0.213,
        uv=uv,
        swatch=(0.003, 0.009),
        seed=seed,
        steps=2 if animal or short else 3,
    )
