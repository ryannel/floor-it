"""Visible driving surfaces. Each tyre and its effects read these very triangles."""

from contextlib import contextmanager, nullcontext
from dataclasses import replace
from enum import IntEnum
from math import ceil

from paths import Y, belt, smooth
from shop import (
    Assembly,
    HOME,
    np,
    pi,
    tau,
    sw,
    scatter,
    mix,
    textile,
    unit,
    relief,
    Finish,
    X,
    Z,
    rgb,
    tufts,
)
from thrum_pipeline.asset.fabrication.support import SupportMesh


class Coating(IntEnum):
    OAK = 1
    TILE = 2
    TURF = 3
    TAPE = 4
    RULE = 5
    RAMP = 6
    CUT = 7
    CLOTH = 8
    SOIL = 9
    MILK = 10
    SHAG = 11
    QUILT = 12
    FLEECE = 13


# Collision ownership must survive batching. A cross section of a sloping
# plank is a line across the road. It is never a forward-facing wall.
# Keep the visual finish and its textures, with one GLB batch for each
# role that the cook in obstacles.py can recognise after a fresh export.
ROAD = "Track / "
PIER = "Support / "


@contextmanager
def roadway_parts(a, role=ROAD):
    if not isinstance(a, Course) or not a.layers:
        yield
        return
    first = {m: len(chunks) for m, chunks in a.parts.items()}
    yield
    for m, chunks in list(a.parts.items()):
        index = first.get(m, 0)
        if index == len(chunks) or m.name.startswith((ROAD, PIER)):
            continue
        a.parts[replace(m, name=role + m.name)].extend(chunks[index:])
        del chunks[index:]
        if not chunks:
            del a.parts[m]


class Course(Assembly):
    def __init__(self, title, *, layers=False):
        super().__init__(title)
        self.layers = layers
        self.support = SupportMesh()

    def bake(self, slug, *more):
        tri = np.concatenate([a.support.triangles() for a in [self, *more]])
        dest = HOME / "src" / (slug + ".road")
        dest.write_bytes(tri.tobytes())
        print(
            dest.name,
            len(tri),
            "triangles",
            {
                Coating(int(k)).name: int((tri["tag"] == k).sum())
                for k in np.unique(tri["tag"])
            },
            flush=True,
        )


def lays(a, surface):
    return a.support.capture(a, surface) if isinstance(a, Course) else nullcontext()


# Outside the pads and moving toy footprints. The right branch stays low
# beneath the sprinkler. A hill leads into a broad band of alternating ruts.
SWELLS = [(25.0, 49.0), (83.0, 134.0), (267.0, 373.0), (452.0, 531.0), (588.0, 676.0)]


def in_hills(w, s):
    return w.k == 2 and any(a - 2.0 < s < b + 2.0 for a, b in SWELLS)


def bumps(w, s, x):
    if w.k != 2:
        return 0.0
    sample = np.broadcast_arrays(np.asarray(s), np.asarray(x))
    s, x = sample
    if not s.ndim:
        if not in_hills(w, float(s)):
            return 0.0
    right = (s > w.start) & (s < w.end)
    edge = np.where(right, smooth((x - 0.017) / 1.44), 1.0) * smooth(
        (9.12 - np.abs(x)) / 2.58
    )
    # A mix of long crests, alternating shoulders and tiny blade clusters.
    q = x + 0.51 * np.sin(s * 0.294)
    wave = (
        0.146
        + 0.072 * np.sin(0.437 * s + 0.31 * x)
        + 0.037 * np.cos(0.244 * s - 0.482 * q)
    )
    grain = 0.006 * np.sin(2.12 * s + 1.62 * x) + 0.004 * np.cos(1.35 * q - 3.54 * s)
    shoulder = (
        0.337
        * smooth((np.abs(x) - 4.5) / 2.19)
        * (0.65 + 0.35 * np.sin(0.208 * s + x * 0.18))
    )
    ruts = np.exp(-(((np.abs(q - 2.68) - 0.86) / 0.528) ** 2))
    corrugations = (0.18 + 0.09 * np.sin(0.568 * s + 2.42 * x)) * np.exp(
        -(((x - 2.84) / 2.48) ** 4)
    )
    crosscut = belt(s, 283, 359, 9) * (0.237 - 0.185 * ruts + corrugations)

    # Two mounds are oblique, so each axle goes through all four phases.
    def mound(station, lane, angle, length, width, h):
        return h * np.exp(
            -(((s - station + angle * (x - lane)) / length) ** 2)
            - ((x - lane) / width) ** 2
        )

    hill = (
        mound(36.0, -2.1, 1.1, 3.8, 2.1, 0.28)
        + mound(112.0, 3.8, 0.716, 6.0, 2.8, 0.36)
        + mound(276.0, -2.7, 0.58, 4.35, 3.71, 0.481)
        + mound(331.0, -3.5, -1.216, 6.0, 2.2, 0.31)
        + mound(477.0, -1.6, 1.96, 6.0, 2.97, 0.59)
        + mound(502.0, 3.0, 1.43, 4.0, 3.73, 0.421)
        + mound(613.0, 0.43, -1.2, 6.0, 2.1, 0.386)
        + mound(656.0, -2.55, 0.97, 5.0, 3.31, 0.43)
    )
    amount = sum(belt(s, a, b, 5.32) for a, b in SWELLS)
    return amount * edge * (wave + grain + shoulder + crosscut + hill)


def grade(a, w, grass):
    # The same garden texture coordinates cross the mown edge. A pair of
    # dirt tracks traces a shortcut through the clumps on the right.
    n = 512
    fibres = scatter(n, 311, (13, 31, 76, 216, 442))
    grit = scatter(n, 193, (45, 191, 401))
    soil = Finish(
        "Molehill",
        roughness=0.91,
        diffuse=mix(
            0x482519, 0xBA8144, np.clip(0.472 + 0.187 * fibres + 0.079 * grit, 0.0, 1.0)
        ),
        normal=relief(fibres + grit * 0.52, 0.83),
    )
    for start, end in SWELLS:
        fork = w.start < start < w.end
        left = 0.024 if fork else -9.34
        right = 9.34
        s = np.linspace(start, end, ceil((end - start) / 0.596) + 1)
        x = np.linspace(
            left, right, ceil((right - left) / (0.364 if start == 267 else 0.481)) + 1
        )
        S, T = np.meshgrid(s, x, indexing="ij")
        side = unit(np.cross(w.path.direction(s), Y))
        pos = (
            w.path.at(s)[:, None] + side[:, None] * (T + w.forks(s)[:, None])[..., None]
        )
        pos[:, :, 1] = bumps(w, S, T) - 0.017
        # The skirt fades into the original flat grass. Cut below it to avoid
        # depth fighting anywhere the two surfaces would be coplanar.
        pos[:, :, 1] -= 0.028 * (
            1.0
            - smooth((9.24 - np.abs(T)) / 0.97)
            * belt(S, start, end, 1.54)
            * (smooth(T / 1.26) if fork else 1.0)
        )
        uv = np.stack(
            [(pos[:, :, 0] + 125.0) * 39 / 510.0, (205.0 - pos[:, :, 2]) * 35 / 495.0],
            axis=-1,
        )
        st, xt = (((grid[:-1, :-1] + grid[1:, 1:]) * 0.5) for grid in (S, T))
        rut = xt - 2.68 + 0.51 * np.sin(st * 0.294)
        muddy = (
            (np.abs(np.abs(rut) - 0.86) < 0.379 + 0.185 * np.sin(st * 1.76 + xt))
            & (st > 292)
            & (st < 351)
        )
        with lays(a, Coating.TURF):
            a.grid(grass, pos, uv, cells=~muddy)
        if muddy.any():
            with lays(a, Coating.SOIL):
                a.grid(soil, pos, uv * 2.7, cells=muddy)

        # Shorter blades on the verge catch the sunlight and show scale. Keep
        # every racing line open, including the low line through the fork.
        rng = np.random.default_rng(int(start) * 243)
        t = rng.uniform(start, end, round((end - start) * 3.76))
        offset = rng.uniform(6.76, 8.48, len(t))
        if not fork:
            offset[::2] *= -1
        b = (
            w.path.at(t)
            + unit(np.cross(w.path.direction(t), Y)) * (offset + w.forks(t))[:, None]
        )
        b[:, 1] = bumps(w, t, offset) - 0.091
        tilt = np.stack(
            [
                rng.uniform(-0.135, 0.135, len(t)),
                rng.uniform(0.135, 0.352, len(t)),
                rng.uniform(-0.173, 0.173, len(t)),
            ],
            axis=1,
        )
        tufts(
            a,
            sw("Lawn tips", 0x9BA725, 0.898, two_sided=True),
            b,
            tilt,
            0.074,
            segments=1,
            seed=int(end),
        )


def rug_height(s, x):
    extent = 1.35 + 0.37 * np.sin((s - 62) * 0.251)
    return (
        0.172
        * belt(s, 62.0, 84.0, 1.36)
        * smooth((x - extent) / 1.32)
        * smooth((9.3 - x) / 1.0)
    )


def runner(a, w):
    # A handwoven bedside runner on the inside of the first long bend. Thin
    # stitched stripes are part of the coloured pile, never extra floating cards.
    n = 1536
    v, u = np.indices((n, n), dtype=np.float32) / 3.0
    stripes = np.minimum(v, 512 - v)
    ridges = scatter(n, 93, (58, 179, 311, 633, 1055))
    diamonds = abs((u % 76) - 38.0) + abs(v - 256)
    paint = mix(0x145981, 0x307E96, smooth((ridges + 1.0) * 0.5))
    paint[
        (stripes < 13) | ((stripes > 26) & (stripes < 37)) | (abs(diamonds - 51) < 7)
    ] = rgb(0xFFDA93)
    paint[((stripes > 13) & (stripes < 26)) | (diamonds < 26)] = rgb(0xF07542)
    warp = np.cos(3.14 * u + 0.42 * ridges)
    weft = np.sin(1.71 * v + 0.46 * warp)
    fibre = ridges * 0.33 + warp * weft * 0.54 + np.cos(0.291 * v) * 0.17
    mat = Finish(
        "Bedside runner",
        roughness=0.937,
        diffuse=paint + fibre[..., None] * 12.0,
        normal=relief(fibre, 0.937),
    )
    s = np.linspace(62.0, 84.0, 62)
    x = np.linspace(1.0, 9.33, 26)
    S, T = np.meshgrid(s, x, indexing="ij")
    T += 0.37 * np.sin((S - 62) * 0.251) * (9.33 - T) / 8.33
    pos = (
        w.path.at(s)[:, None]
        + unit(np.cross(w.path.direction(s), Y))[:, None] * T[..., None]
    )
    pos[:, :, 1] = rug_height(S, T) + 0.006
    uv = np.stack([(S - 62.0) / 22.0, (T - 1.0) / 8.33], axis=-1)
    # Warp the pattern with the edge. A stripe follows the fold.
    uv[..., 1] = (x - 1.0) / 8.33
    with lays(a, Coating.CLOTH):
        a.grid(mat, pos, uv)
    # Cotton loops and a knotted fringe lie on the boards. The runner was
    # woven across the width, with shared tufts where each thread doubles back.
    from thrum_pipeline.asset.fabrication.nap import grid_roots, nap
    from thrum_pipeline.asset.fabrication.loops import loops

    dye = Finish("Fibres / cotton thread", diffuse=mat.diffuse, roughness=0.949)
    rng = np.random.default_rng(4334)
    roots, normals, print_at = grid_roots(pos, uv, 2791, seed=911)
    x, _, z = roots.T
    slant = 0.25 * np.sin(7.5 * z + x * 1.67) + rng.uniform(-0.45, 0.45, len(x))
    direction = np.column_stack((np.cos(slant), np.zeros_like(slant), np.sin(slant)))
    size = rng.uniform(0.65, 1.13, len(x))
    nap(
        a,
        dye,
        roots - 0.017 * normals,
        normals,
        direction,
        0.166 * size,
        0.067 * size,
        lift=0.724,
        curl=0.144,
        uv=print_at,
        swatch=(0.003, 0.005),
        seed=411,
        steps=2,
    )
    roots = pos[:, 1, :].copy()
    roots[:, 1] = 0.028
    base = -unit(np.cross(w.path.direction(s), Y))
    tangent = unit(w.path.direction(s))
    string = sw("Thread", 0xFFDEAA, 0.894)
    a.hose(string, roots, 0.034, 5)
    loops(
        a,
        string,
        roots,
        base * 0.137 + Y * 0.027,
        tangent * 0.114,
        0.031,
        steps=4,
        sides=4,
    )
    for i, eye in enumerate(roots):
        shift = rng.uniform(-0.116, 0.116)
        extent = rng.uniform(0.292, 0.644)
        for k in (-2, 0, 2):
            start = eye + base[i] * 0.095 + tangent[i] * (0.009 * k)
            end = extent * rng.uniform(0.83, 1.05) * base[i]
            flow = np.linspace(0, 1, 6)[:, None]
            curvature = (shift + 0.045 * k) * flow**1.5 + 0.028 * np.sin(
                flow * 6.28 + i
            ) * flow
            p = start + flow * end + tangent[i] * curvature
            p[:, 1] = (
                0.026
                + 0.035 * (1.0 - flow[:, 0]) ** 2
                + 0.009 * np.sin(0.71 * k + i + flow[:, 0] * 8.0)
            )
            a.hose(string, p, 0.0175 if k else 0.025, 4)

    # Turn the yarn back on itself at the cut ends. Follow both the actual
    # floor contact and the colour of the woven diamonds right into the hem.
    for index, direction in [(0, -1.0), (-1, 1.0)]:
        row = pos[index]
        span = np.linalg.norm(np.diff(row, axis=0), axis=-1).sum()
        across = unit(row[-1] - row[0])
        out = unit(np.cross(Y, across)) * direction
        fraction = np.linspace(0.005, 0.995, int(span / 0.084))
        hem = row[0] + (row[-1] - row[0]) * fraction[:, None]
        hem[:, 1] = 0.034
        # The gimp is folded onto the top of the runner. The long fringe
        # on the neighbouring edge is separate. A few thread ends escape.
        a.hose(string, hem, 0.029, 7)
        turn = hem - 0.085 * out
        loopmap = (
            uv[index, 0] + (uv[index, -1] - uv[index, 0]) * fraction[:, None]
        ).clip(0.012, 0.988)
        loops(
            a,
            dye,
            turn,
            Y * 0.056,
            out * 0.097,
            0.022,
            uv=loopmap,
            swatch=(0.004, 0.003),
            steps=8,
            sides=6,
        )
        for k in range(1, len(hem), 3):
            length = rng.uniform(0.097, 0.284)
            f = np.linspace(0, 1, 6)[:, None]
            spread = rng.uniform(-0.041, 0.041)
            curl = spread * f + 0.016 * np.sin(f * 7.12 + k) * f
            for thread in (-1.0, 1.0):
                fibre = (
                    hem[k]
                    + out * f * length
                    + across * (curl + thread * (0.016 + 0.015 * f))
                )
                fibre[:, 1] = 0.022 + 0.009 * np.cos(f[:, 0] * 8.93 + k)
                a.hose(string, fibre, 0.011, 4)


def milk(a, w):
    # A low asymmetric spill and a ring of droplets. A cool edge makes the
    # slippery patch legible on pale terrazzo from the chase view.
    edge = sw("Milk edge", 0x88AFBA, 0.26, 0.038)
    centre = sw("Puddle", 0xE6FCFF, 0.079, 0.014)
    gloss = sw("Window glint", 0xFFFFFF, 0.127, 0.057, light=0.215)
    rng = np.random.default_rng(3586)
    for s, x, wide, long in [(96.0, -2.9, 3.587, 7.189), (494.0, 2.48, 3.14, 8.54)]:

        def drop(d, l, width, length, scale=0.0):
            phase = np.linspace(0, tau, 54 if scale else 15)
            t = phase[None, :]
            radii = np.array([0.0, 0.58, 0.926, 0.986, 1.0])[:, None]
            contour = 1.0 + scale * (
                0.116 * np.cos(3.0 * t + 0.37)
                + 0.047 * np.sin(7.0 * t)
                + 0.04 * np.sin(11.0 * t + 0.875)
            )
            f = radii * contour
            # Matched world space for all rings.
            q = d + length * np.sin(t) * f
            side = l + width * np.cos(t) * f
            pos = (
                w.path.at(q) + unit(np.cross(w.path.direction(q), Y)) * side[..., None]
            )
            pos[:, :, 1] = np.array([0.023, 0.022, 0.021, 0.017, 0.007])[:, None]
            with lays(a, Coating.MILK):
                a.grid(
                    centre,
                    pos[:3],
                    normal=np.broadcast_to(-Y, pos[:3].shape),
                    flip=True,
                )
                a.grid(edge, pos[2:], flip=True)
            a.hose(
                gloss,
                pos[2, 32:43] if scale else pos[2, 8:12] + Y * 0.005,
                min(width * 0.051, 0.023),
                5,
            )

        drop(s, x, wide, long, 1.0)
        for _ in range(13):
            t = rng.uniform(0.0, 2 * pi)
            z = rng.uniform(1.278, 1.58)
            size = rng.uniform(0.058, 0.271)
            drop(s + z * long * np.sin(t), x + z * wide * np.cos(t), size, size * 1.182)
