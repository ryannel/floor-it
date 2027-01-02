"""The pieces of soft furnishing which have followed someone onto the floor."""

import numpy as np
from blanket import weave
from shop import X, Y, Z, part, rot_y, sw, line


def squab(a, dx, dz, h, cloth, skew, seed, load=None):
    """A loose boxed cushion with a sunken middle, real welt and side gusset."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 2 * np.pi, 2513)
    # Uneven packing in the corners. Walk the perimeter at roughly constant
    # speed so the little folds can turn a corner without stretching.
    p = np.stack([np.cos(t), np.sin(t)], axis=-1)
    p = np.sign(p) * np.abs(p) ** 0.534
    p *= np.array([dx, dz])
    d = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=-1))]
    s = np.linspace(0, d[-1], 113)
    x, z = [np.interp(s, d, c) for c in p.T]
    x = x + skew * z + np.sin(0.433 * z + 0.113 * x) * min(0.37, 0.042 * dx)
    ang = s * 2 * np.pi / s[-1]
    puck = np.zeros_like(s)
    for k in range(18):
        pos = rng.uniform(-np.pi, np.pi)
        width = rng.uniform(0.016, 0.095)
        puck += rng.uniform(-1.36, 0.6) * np.exp((np.cos(ang - pos) - 1.0) / width**2)
    soft = 0.5 * np.cos(ang * 3.0 + seed) + 0.5 * np.sin(ang * 5.0)
    # Ring sequence winds from the upper centre, over the side panel,
    # round the bottom and back. The hem stretches between the two panels.
    rows = []
    for r in np.linspace(0.001, 0.825, 14):
        rows.append((r, 0.956 + 0.207 * r - 0.076 * r**2 - 0.332 * r**6))
    rows.extend(
        [(0.865, 0.878), (0.91, 0.814), (0.949, 0.734), (0.972, 0.659), (0.982, 0.577)]
    )
    top = len(rows) - 1
    rows.extend(
        [
            (0.995, 0.522),
            (1.0, 0.452),
            (0.984, 0.381),
            (0.963, 0.348),
            (0.974, 0.269),
            (0.967, 0.206),
            (0.946, 0.126),
            (0.92, 0.081),
            (0.866, 0.041),
            (0.738, 0.005),
            (0.47, 0.0),
            (0.001, 0.0),
        ]
    )
    r, y = np.array(rows).T[:, :, None]
    roll = r * (1.0 + (0.016 * soft + 0.023 * puck) * (1 - np.square((y - 0.5) * 1.64)))
    vx = roll * x
    vz = roll * z
    dent = 0.168 * np.exp(-((vx / dx + 0.28) ** 2 + (vz / dz + 0.06) ** 2) * 7.9) * y**3
    fold = 0.022 * np.sin(vx * 0.772 + vz * 0.291) * np.sin(0.956 * vz - 0.333 * vx) * r
    vy = (
        y + (r * (0.09 * soft + 0.06 * puck) + fold) * np.minimum(1.0, y * 5.5) - dent
    ) * h
    if load is not None:
        # Project the contact rectangle onto the upper panel of the seat.
        # Compress the filling, feathering outward to a lifted cloth fold.
        p, b, (w, t, d) = load
        u, v = vx - p[0], vz - p[2]
        bottom = (-t * 0.5 - b[1, 0] * u - b[1, 2] * v) / b[1, 1]
        q = np.stack([u, bottom, v], axis=2) @ b.T
        edge = np.maximum(np.abs(q[..., 0]) - 0.5 * w, np.abs(q[..., 2]) - 0.5 * d)
        k = np.clip((edge - 1.11) / 2.133, 0, 1)
        pressure = 1.0 - k * k * (3.0 - 2.0 * k)
        vy[:top] += np.minimum(0.0, p[1] + bottom[:top] + 0.035 - vy[:top]) * pressure[:top]
    p = vx[..., None] * X + vy[..., None] * Y + vz[..., None] * Z
    p[:, -1] = p[:, 0]
    uv = np.stack([vx * 0.096, vz * 0.096], axis=-1)
    a.grid(weave(cloth), p[: top + 1], uv[: top + 1])
    # Rolled and stitched edges. A few slightly shorter stitches suggest
    # a repair in child's thread, visible from close to the floor.
    gusset = p[top : top + 5]
    u = s / (12.36 if cloth == 2 else 15.58)
    uv_side = np.stack(
        np.meshgrid(u, np.linspace(0.06, 0.06 + h * 0.039, len(gusset))), axis=-1
    )
    a.grid(weave(cloth), gusset, uv_side)
    a.grid(weave(cloth), p[top + 4 :], uv[top + 4 :])
    for idx in (top, top + 4):
        q = p[idx]
        line(a, weave(1 if cloth != 1 else 2), q, 0.114, 8)
    hem = p[top + 1] * 0.726 + p[top + 2] * 0.274
    norm = hem * np.array([1 / dx**2, 0.0, 1 / dz**2])
    norm /= np.linalg.norm(norm, axis=1)[:, None]
    thread = sw("Thread", 0xFED7A3 if cloth != 1 else 0xAF5845, 0.94)
    hem += norm * 0.043
    for i in range(len(hem) - 1):
        a.bar(thread, hem[i], hem[i] * 0.404 + hem[i + 1] * 0.596, 0.021, 4)


def place(a, p, dx, dz, h, angle, cloth, skew, seed):
    part(a, squab, p, rot_y(angle), dx, dz, h, cloth, skew, seed)
