"""Look through the exported castings in the directions a moving camera can see.

The silhouette and collision tests also accept back-facing polygons. Here each
probe sees only the front of a triangle, unless its material is double-sided.
Leave off the wheels and transparent glazing so they cannot mask a missing wall.
"""

import json
import sys

import numpy as np
import trimesh

from bench import Gauge, HOME, TAGS
from foundry import DESIGNS, pane, purple_glass
from inspect_toys import Clearance, geom
from rival_garage import MODELS


# Central load-bearing footprint (front Z, back Z, half width, highest visible
# underside). Uncovered wheels and the space between steps are intentionally open.
FLOORS = {
    "button": (-1.12, 1.16, .319, .351),
    "parcel": (-1.21, 1.12, .227, .335),
    "comet": (-1.24, 1.19, .181, .395),
    "grape": (-1.11, 1.13, .311, 1.26),
    "tango": (-1.21, 1.31, .284, .306),
    "frank": (-.994, 1.06, .298, .422),
    "skipper": (-1.033, 1.041, .313, .61),
    "scoops": (-1.13, 1.13, .114, .39),
    "orbit": (-.993, .991, .179, .389),
    "chomp": (-.679, .523, .278, 1.258),
    "cabbie": (-1.265, 1.261, .218, .368),
    "whistle": (-.5, .811, .182, .866),
    "alarm": (-1.286, 1.341, .207, .404),
    "static": (-.583, .711, .181, .683),
    "matchstick": (-.374, 1.237, .402, .512),
    "kickflip": (-1.2, 1.209, .376, .475),
    # This dish is lifted to .473 over the wheels at full compression.
    "dodgem": (-1.026, 1.026, .559, .478),
    "sunset": (-1.287, 1.312, .217, .388),
    "soapbox": (-1.165, 1.121, .32, .475),
    "rally": (-1.231, 1.226, .226, .381),
}

# Lowest Y of the wing return. A lifted truck has exposed axles below the apron.
COVERED = dict(button=.281, parcel=.264, grape=.978, tango=.164, skipper=.558,
               scoops=.255, cabbie=.223, alarm=.312, sunset=.269, rally=.24)


def load(file):
    scene = trimesh.load_scene(file, process=False)
    points, faces, both = [], [], []
    start = 0
    for node in scene.graph.nodes_geometry:
        if node.startswith(("FL ", "FR ", "RL ", "RR ", "Steering wheel")):
            continue
        mat, key = scene.graph[node]
        piece = scene.geometry[key]
        finish = piece.visual.material
        if finish.name in (pane.name, purple_glass.name) or finish.alphaMode == "BLEND":
            continue
        points.append(trimesh.transform_points(piece.vertices, mat))
        faces.append(piece.faces + start)
        both.append(np.full(len(piece.faces), bool(finish.doubleSided)))
        start += len(piece.vertices)
    return np.vstack(points), np.vstack(faces), np.concatenate(both)


class Casting:
    def __init__(self, path):
        self.v, self.f, self.two = load(path)
        a, b, c = self.v[self.f].transpose(1, 0, 2)
        self.normals = np.cross(b - a, c - a)
        self.faces = {}
        self.checks = {}
        self.errors = {}

    def visible(self, direction):
        return self.f[self.two | (self.normals @ direction < -1e-10)]

    def section(self, name, axis, sign, u, v, lo, hi=3):
        key = (axis, sign)
        if key not in self.faces:
            self.faces[key] = Gauge(self.v, self.visible(-sign * np.eye(3)[axis]))
        depth = self.faces[key].face(axis, u, v, positive=sign > 0) * sign
        self.record(name, (depth >= lo) & (depth <= hi), u, v)

    def record(self, name, hits, u, v):
        self.checks[name] = hits.size
        if not hits.all():
            j = np.flatnonzero(~hits)[0]
            loc = [round(float(x.flat[j]), 4) for x in np.broadcast_arrays(u, v)]
            self.errors[name] = (int((~hits).sum()), loc)


def samples(lo, hi, pitch=.011):
    return np.linspace(lo, hi, int(np.ceil((hi - lo) / pitch)) + 1)


def body(probe, key):
    z0, z1, w, h = FLOORS[key]
    probe.section("floor", 1, -1, samples(z0, z1), samples(-w, w)[:, None], -h)
    if key in COVERED:
        i = TAGS.index(key)
        d = DESIGNS[i] if i < 6 else MODELS[i - 6].d
        hubs = [(d.f, d.r), (d.b, d.radius(2))]
        if key == "alarm":
            hubs = [hubs[0]] + [(d.b + offset, d.radius(2)) for offset in (-.319, .319)]
        for j, (z, r) in enumerate(hubs):
            # The first opaque surface must be on the near side of the
            # centreline, across the width of the well and above the tyre.
            span = samples(z - r * .8, z + r * .8, .007)
            high = r + np.sqrt((r + .044)**2 - (span - z)**2)
            y = np.linspace(COVERED[key], np.maximum(COVERED[key], high), 39)
            for s in (-1, 1):
                probe.section(f"well {j}/{s}", 0, s, y, span, .082)
    if key == "scoops":
        # A vertical side plate alone hides a tyre in profile. Check down
        # from inside the delivery body as well, below the serving hatch.
        down = np.array([0., -1., 0.])
        liner = Clearance(probe.v, probe.visible(down))
        for j, (z0, _) in enumerate(hubs):
            z, x = np.meshgrid(samples(z0 - .315, z0 + .315, .007),
                               samples(.132, .585, .007))
            for s in (-1, 1):
                p = np.column_stack([x.ravel() * s, np.full(z.size, .737), z.ravel()])
                hit = liner.distances(p, down, .737 - .398)
                probe.record(f"liner {j}/{s}", np.isfinite(hit), x.ravel() * s, z.ravel())
    if key == "cabbie":
        # Sample across the full width between the sills and under the
        # overhangs. A narrow central tunnel leaves the other areas open.
        for name, lo, hi in (("nose", -1.401, -1.246), ("sills", -.61, .437),
                             ("tail", 1.08, 1.367)):
            probe.section(name, 1, -1, samples(lo, hi), samples(-.506, .506)[:, None], -.211)
    if key == "sunset":
        # A strip can be missing at either end of the pan, outboard of
        # the drivetrain and just inside the swept envelope of the tyres.
        for name, lo, hi in (("front floor joint", -.688, -.64),
                             ("rear floor joint", .352, .397)):
            probe.section(name, 1, -1, samples(lo, hi, .003),
                          samples(-.445, .445)[:, None], -.24)
    if key == "orbit":
        # Cast from INSIDE the cockpit. Even a perfect belly plate would
        # give a false pass if we checked the bucket only from outside.
        for s in (-1, 1):
            z, y = np.meshgrid(samples(-.105, .351), samples(.479, .647))
            p = np.column_stack([np.full(z.size, .136 * s), y.ravel(), z.ravel()])
            for slope in (0, -.62):
                direction = np.array([s, slope, 0.])
                hit = Clearance(probe.v, probe.visible(direction)).distances(p, direction, .198)
                probe.record(f"bucket {s}/{slope}", np.isfinite(hit), y.ravel(), z.ravel())
        probe.section("footwell", 1, 1, samples(-.133, .409),
                      samples(-.191, .191)[:, None], .4)
    for s in (-1, 1):
        # Look up into the wheel tubs. Limit both ends of the interval.
        # Open air fails, as does a footboard or seat below the inner wing.
        if key == "scoops":
            probe.section(f"cab floor {s}", 1, -1, samples(-.755, -.706, .003),
                          s * samples(.25, .33, .003)[:, None], -.716, -.63)
            probe.section(f"counter support {s}", 1, -1, samples(.747, .811, .003),
                          s * samples(.432, .51, .003)[:, None], -.631, -.624)
        if key == "skipper":
            probe.section(f"bucket side {s}", 0, s, samples(.745, .803, .003),
                          samples(.35, .392, .003)[:, None], .528)
        if key == "cabbie":
            probe.section(f"bench support {s}", 1, -1, samples(.511, .578, .003),
                          s * samples(.34, .361, .003)[:, None], -.535, -.45)
        if key == "sunset":
            probe.section(f"rear door post {s}", 0, s, samples(.67, .753, .003),
                          samples(.698, .715, .003)[:, None], .55)
            probe.section(f"bench support {s}", 1, -1, samples(.55, .604, .003),
                          s * samples(.389, .401, .003)[:, None], -.61, -.572)
        if key == "alarm":
            # The bonnet can be present while both cheeks are inside out.
            probe.section(f"cheek {s}", 2, -1, s * samples(.379, .572, .004),
                          samples(.492, .56, .004)[:, None], 1.317)
            probe.section(f"wing {s}", 1, 1, samples(-1.102, -.736, .005),
                          s * samples(.397, .605, .005)[:, None], .806)
        if key == "rally":
            probe.section(f"lamp pocket {s}", 2, 1, s * samples(.281, .529, .004),
                          samples(.552, .733, .004)[:, None], 1.323)
            probe.section(f"front wing return {s}", 0, s, samples(.211, .361, .003),
                          samples(-1.19, -1.164, .003)[:, None], .63)
            probe.section(f"rear bulkhead {s}", 1, -1, samples(.892, .946, .003),
                          s * samples(.38, .405, .003)[:, None], -.705, -.66)


def entry():
    # Verify a full-width path past the steps with one door open and the
    # other shut. Measure to just inside the jamb, before the seat bolster.
    model = MODELS[TAGS.index("chomp") - 6]
    mech = model.casting()
    x, y, z, radius = model.driver
    assert abs(x) < .001 and 1.47 < y < 1.63 and z < -.345 and radius > .065
    # Enter forward from the rear edge of each tread, past the tip of
    # the swung door and through the opening behind the steering wheel.
    y, z = np.meshgrid(samples(1.34, 1.759), samples(-.244, -.033))
    for key, s in (("left", -1), ("right", 1)):
        p = np.column_stack([np.full(y.size, .964 * s), y.ravel(), z.ravel()])
        for pose in (0., 1.):
            v, f, _ = geom(mech.sample({key: pose}))
            hits = Clearance(v, f).distances(p, (-s, 0, -.233), .704)
            assert (np.isinf(hits) == bool(pose)).all(), (key, pose, np.isfinite(hits).sum())
    return y.size * 4


def report(keys):
    results = {}
    failures = []
    for key in keys:
        guest = TAGS.index(key) >= 6
        results[key] = {}
        for view, folder in (("race", HOME / "assets" / ("guests" if guest else "toys")),
                             ("rigged", HOME / "art/rigged" / ("rivals" if guest else ""))):
            probe = Casting(folder / (key + ".glb"))
            body(probe, key)
            results[key][view] = probe.checks
            if probe.errors:
                failures.append((key, view, probe.errors))
                print(key, view, probe.errors, flush=True)
        print(key, sum(sum(x.values()) for x in results[key].values()), flush=True)
    if "chomp" in keys:
        results["chomp"]["doorway"] = entry()
    assert not failures, f"{len(failures)} assemblies failed sightline checks"
    if keys == TAGS:
        (HOME / "evidence/sightlines.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    report(sys.argv[1:] or TAGS)
