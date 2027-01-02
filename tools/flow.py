"""Loopable streamlines, plume cross section and whitewater opacity maps for Floor It."""

import numpy as np


def acrylic(side):
    """Tile 16. The pale specks in the scan are light-scattering dust.
    Keep the peaks of a few hairline scratches through the first mip.
    The input image stays with the other original material scans."""
    from pathlib import Path
    from PIL import Image

    with Image.open(Path("art/surfaces/acrylic.png")) as photo:
        mask = np.array(photo.convert("L"), np.float32)
    # Integrate each footprint. The scan is mostly clear, with just enough
    # diffuse response to suggest a second face inside the resin.
    row, col = (np.arange(size) * side // size for size in mask.shape)
    index = (row[:, None] * side + col).ravel()
    total = np.bincount(index, weights=mask.ravel()) / np.bincount(index)
    peak = np.zeros(side * side, np.float32)
    np.maximum.at(peak, index, mask.ravel())
    scratches = np.clip((peak - 10.0) * 0.00285, 0, 0.612)
    veil = np.clip(0.0056 + (total - 2.0) * 0.0068, 0, 0.144)
    layer = np.empty((side * side, 4), np.uint8)
    layer[:, :3] = [157, 143, 122]
    layer[:, 3] = np.round(np.minimum(0.98, veil + scratches) * 255)
    return layer.tobytes()


def polish(side):
    """Tile 17. Directional slopes, roughness and coverage of the floor wax."""
    from pathlib import Path
    from PIL import Image

    # Integrate the same oak scan used for the wood. Keep the deeper
    # grooves from catching as much light as the rubbed-down peaks.
    with Image.open(Path("art/bedroom/oak.png")) as photo:
        light = np.asarray(photo.convert("L"), np.float32)
    rows, cols = (np.arange(size) * side // size for size in light.shape)
    idx = (rows[:, None] * side + cols).ravel()
    height = (np.bincount(idx, weights=light.ravel()) / np.bincount(idx)).reshape(
        side, side
    )

    def smooth(a, x, y):
        ky, kx = np.meshgrid(np.fft.fftfreq(side), np.fft.fftfreq(side), indexing="ij")
        return np.fft.ifft2(
            np.fft.fft2(a) * np.exp(-2.0 * np.pi**2 * ((x * kx) ** 2 + (y * ky) ** 2))
        ).real

    def normalized(a):
        return (a - a.mean()) / max(1.0e-5, a.std())

    # Varnish settles across the pores. The larger patches retain the
    # softly changing gloss of years of socks running up and down the boards.
    height = normalized(smooth(height, 0.46, 0.96) - smooth(height, 4.7, 6.1))
    trace = normalized(smooth(height, 1.1, 12.7))
    worn = normalized(
        smooth(np.random.default_rng(413).normal(size=(side, side)), 6.1, 13.3)
    )

    def slope(axis):
        return normalized(np.roll(height, 1, axis) - np.roll(height, -1, axis))

    roughness = 0.5 - 0.092 * trace + 0.077 * worn - 0.06 * height
    coverage = np.clip(0.93 + 0.138 * height - 0.094 * worn, 0.37, 1.0)
    tile = np.stack(
        (0.5 + 0.114 * slope(1), 0.5 + 0.066 * slope(0), roughness, coverage), -1
    )
    return np.clip(np.round(255 * tile), 0, 255).astype(np.uint8).tobytes()


def media(side=256):
    from scrapbook import paper_stock

    rng = np.random.default_rng(535)
    y, x = np.indices((side, side), dtype=np.float32) / side

    def noise(u, v, scale=1, twist=0.0):
        a = rng.standard_normal(size=(v, u))
        s = (x + twist) * u
        t = y * v
        i, j = np.floor(s).astype(int), np.floor(t).astype(int)
        f = s - i
        g = t - j
        f = f * f * (3 - 2 * f)
        g = g * g * (3 - 2 * g)

        def h(j):
            return a[j % v, i % u] * (1 - f) + a[j % v, (i + 1) % u] * f

        return (h(j) * (1 - g) + h(j + 1) * g) * scale

    def layer(alpha, intensity=1.0):
        a = np.full((side, side, 4), 255, dtype=np.uint8)
        a[..., :3] = np.clip(np.asarray(intensity)[..., None] * 255, 0, 255)
        a[..., 3] = np.clip(alpha * 255, 0, 255)
        return a.tobytes()

    r2 = ((x - 0.5) ** 2 + (y - 0.5) ** 2) * 4
    grain = noise(175, 151) + 0.5 * noise(221, 227)
    broad = noise(7, 4) + noise(14, 11, 0.5)
    body = noise(12, 9) + noise(34, 28, 0.69) + noise(80, 53, 0.28)
    twist = noise(8, 3, 0.0075) + noise(24, 7, 0.002) + 0.002 * body
    streams = (
        noise(28, 5, 0.88, twist)
        + noise(69, 12, 0.73, twist)
        + noise(183, 28, 0.47, twist)
    )
    radial = layer(np.clip(1.0 - r2, 0, 1) ** 2.1)
    drop = layer(
        0.74 + streams * 0.26 + broad * 0.16,
        0.79 + 0.07 * grain + 0.105 * streams + 0.12 * broad,
    )
    foam = layer(
        np.clip(0.4 + body * 0.42 + 0.16 * grain + 0.2 * broad, 0, 1),
        0.85 + 0.08 * body + 0.065 * grain,
    )
    plume = layer(
        np.clip(1.0 - r2, 0, 1) ** 1.4
        * np.clip(0.68 + 0.21 * body + 0.05 * grain + 0.25 * broad, 0.08, 1.0),
        0.89 + 0.06 * body + 0.029 * grain,
    )
    u = abs(2 * (x - 0.5) + twist * 1.5)
    shock = 0.25 + 0.11 * np.cos(19 * y - 0.3 * body)
    v = np.clip((1.0 - y) * 1.2, 0, 1)
    jet = layer(
        np.exp(-1.3 * (u / (shock + 0.23 - 0.17 * y)) ** 2.4)
        * v
        * np.clip(y * 11, 0, 1)
        * (1.0 + 0.2 * streams),
        0.9 + 0.08 * streams,
    )
    flecks = layer((grain + 0.35 * body > 1.5) * (1 - r2) * 0.92)
    width = np.clip(4.6 * np.minimum(x, 1.0 - x) - 0.12 + 0.11 * body, 0, 1)
    wake = layer(
        width * np.clip(0.68 + body * 0.45 + grain * 0.14, 0, 1),
        0.87 + 0.09 * body + 0.065 * grain,
    )
    # A finite rectangular emitter for a low toy chassis. Unlike an
    # ellipse it keeps the corners dark near all four contact patches.
    ax, ay = np.abs(2 * x - 1), np.abs(2 * y - 1)
    distance = np.hypot(np.maximum(0, ax - 0.38), np.maximum(0, ay - 0.39))
    core = layer(np.clip(1 - (distance / 0.60) ** 2, 0, 1) ** 2)
    return (
        radial
        + drop
        + foam
        + plume
        + jet
        + flecks
        + wake
        + core
        + acrylic(side)
        + polish(side)
        + b"".join(paper_stock(side))
    )


if __name__ == "__main__":
    from pathlib import Path

    p = Path("src/surface.rgba")
    p.write_bytes(p.read_bytes()[: 8 * 256 * 256 * 4] + media())
