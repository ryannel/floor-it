"""Vehicle-specific recipes made from profile gauges and fresh topology."""

from cabin import *
from stepside import flatbed, power_wagon, stepside


def belly(a, k, height, bottom, width, end):
    """Dark cast floor with two round rivets and a cut between the wheels."""
    d = DESIGNS[k]
    block(
        a,
        base,
        (0.0, (height + bottom) / 2.0, (d.f + d.b) / 2.0),
        (2 * width, height - bottom, d.b - d.f + end * 2),
        0.032,
    )
    chassis.backbone(a, d, bottom, width, rivets=.049)


def bearing_plates(a, k):
    d = DESIGNS[k]
    for z in (d.f, d.b):
        for i in [-1, 1]:
            pin = np.array([i * d.pin_x(), d.top, z])
            a.bar(
                gun,
                [i * (d.pin_x() - 0.128), d.top + (-0.042 if k == 2 else 0.023), z],
                pin - Y * (0.019 if k == 2 else 0),
                d.axle * 0.872,
                7,
                False,
            )
            stud(a, gunlight, pin - Y * 0.012, Y, d.axle * 1.35, 0.025, 9)
            stud(a, gun, pin + Y * 0.011, Y, d.axle * 0.79, 0.016, 6)


def hatch_shell(a, k, stations, sill, shoulder):
    # A folded skin from one wheel arch to its mirror. The longitudinal samples
    # are placed by the cuts and the chosen wheel travel. Never remesh the source.
    d = DESIGNS[k]
    m = finish[k]
    g = gauge(k)
    height = PchipInterpolator(*np.array(stations).T)
    start, stop = stations[0][0], stations[-1][0]
    arch = d.r + d.up + 0.015
    # At full lock the delivery van's outer shoulder moves towards the lamps
    # on landing. Extend the leading quadrant without cutting into the door.
    lead = arch + (0.029 if k else 0.0)

    def opening(axle, direction):
        return lead if axle == d.f and direction < 0 else arch
    belly(
        a,
        k,
        sill + 0.019,
        sill - (0.071 if k == 0 else 0.058),
        0.312 if k == 0 else 0.249,
        0.152,
    )
    # Preserve the measured shoulder at each station. Subtract the wheel bulge
    # below the waist, then add a controlled arch and rolled edge.
    rails = np.array([p[0] for p in stations])
    values = g.widths(shoulder, rails)
    good = np.isfinite(values) & (values > 0.388)
    # Wide surfaces have enough valid samples to guide the waist. Avoid
    # end values where a cone or light has occluded the panel.
    sling = d.x - d.h - 0.048
    span = d.x + d.h + 0.01
    boundaries = [(z, l) for z in [d.f, d.b] for l in (-1.0, 1.0)]
    cabin_front, cabin_back = (-0.483, 1.017) if k == 0 else (-0.674, 1.181)
    side = (-0.236, 0.352) if not k else (-0.442, 0.049)
    seam = [cabin_front, cabin_back, *side] + [
        z + l * (opening(z, l) + t) for z, l in boundaries for t in (0.0, 0.042, 0.118)
    ]
    # Keep every closure edge and all curved wing stations. A caliper
    # reading close to a press station needn't add a second ring of faces.
    bonnet = (-1.197, -0.669) if not k else (-1.282, -0.825)
    cuts = [z + opening(z, v) * sin(v) for z in (d.f,d.b)
            for v in np.linspace(-pi/2, pi/2, 13)]
    keep = {round(float(v),5) for v in [*bonnet, *cuts, *seam, start, stop]
            if start <= v <= stop}
    for z in rails:
        if side[0] < z < side[1] or min(abs(z-v) for v in keep) > .041:
            keep.add(float(z))
    samples = sorted(keep)
    # A two-stage pressing. The outer die rolls the wheel openings into the
    # sides. The inner die carries the bonnet between little raised wings.
    # A handful of stations fit the reference calipers. The bottom of the
    # wing stays independent of width samples taken through steered tyres.
    rail_z, rail_x, flank_x = np.array(
        [
            (-1.274, 0.383, 0.409),
            (-1.247, 0.419, 0.501),
            (-1.197, 0.526, 0.614),
            (-1.144, 0.607, 0.646),
            (-1.075, 0.650, 0.677),
            (-0.971, 0.666, 0.702),
            (-0.732, 0.676, 0.718),
            (-0.55, 0.679, 0.716),
            (-0.27, 0.684, 0.717),
            (0.02, 0.688, 0.720),
            (0.28, 0.692, 0.719),
            (0.62, 0.694, 0.718),
            (0.84, 0.687, 0.716),
            (1.034, 0.671, 0.682),
            (1.13, 0.651, 0.665),
            (1.22, 0.609, 0.657),
            (1.264, 0.556, 0.634),
            (1.286, 0.429, 0.484),
        ]
        if k == 0
        else [
            (-1.372, 0.346, 0.387),
            (-1.338, 0.502, 0.522),
            (-1.291, 0.555, 0.585),
            (-1.219, 0.597, 0.625),
            (-1.1, 0.611, 0.649),
            (-0.828, 0.623, 0.649),
            (-0.624, 0.624, 0.651),
            (-0.425, 0.626, 0.652),
            (-0.122, 0.624, 0.65),
            (0.432, 0.621, 0.656),
            (0.821, 0.619, 0.651),
            (1.04, 0.606, 0.649),
            (1.234, 0.602, 0.634),
            (1.295, 0.559, 0.592),
            (1.327, 0.497, 0.518),
        ]
    ).T
    quarter = PchipInterpolator(rail_z, rail_x)
    if good.sum() >= 4:
        measured = PchipInterpolator(rails[good], values[good])
        # Blend only the clean middle readings where the caliper cannot
        # strike an indicator or bumper instead of the door skin.
        use = (rail_z > cabin_front) & (rail_z < cabin_back)
        rail_x[use] += 0.43 * np.clip(
            measured(rail_z[use]) - rail_x[use], -0.017, 0.017
        )
        quarter = PchipInterpolator(rail_z, rail_x)
    side = PchipInterpolator(rail_z, flank_x)
    rows = []
    for z in samples:
        h = float(height(z))
        offset = min(abs(z - d.f), abs(z - d.b))
        width = float(quarter(z))
        flank = float(side(z))
        # Lift the bead at the cut, easing out into both ends of the sill.
        reach = lead if z < d.f else arch
        rise = arch + (lead - arch) * (1.0 - saturation((z - d.f) / 0.27))
        t = np.clip((offset - reach) / 0.113, 0.0, 1.0)
        fold = 1.0 - t * t * (3.0 - 2.0 * t)
        if z < d.f - 0.22 or z > d.b + 0.19:
            end = min(z - start, stop - z)
            fold *= 1.0 - (1.0 - min(1.0, end / (0.245 if z < 0.0 else 0.177))) ** 1.78
        w0 = flank + fold * (span - flank + (0.017 if not k else 0.007))
        y = (
            sill
            if offset > reach + 0.0003
            else d.r + rise * sqrt(max(0.0, 1.0 - (offset/reach)**2))
        )
        edge = min(0.082, (h - y) * 0.345)
        # Chamfer, return, crown, then fade into the shoulder below the glass.
        # The wheel well has a concave transition to break up the reflection.
        q = [
            (w0 - 0.097, y + 0.004),
            (w0 - 0.033, y - 0.001),
            (w0 - 0.009, y + edge * 0.171),
            (w0, y + edge * 0.482),
            (w0 - 0.012 * fold, y + edge * 0.891),
            (flank + (w0 - flank) * 0.389, 0.64 * (y + edge) + 0.36 * (h - 0.139)),
            (
                flank + (w0 - flank) * 0.255 + 0.006,
                0.46 * (y + edge) + 0.54 * (h - 0.113),
            ),
            (width + (flank - width) * 0.504, 0.197 * (y + edge) + 0.803 * (h - 0.092)),
            (width - 0.005, h - 0.108),
            (width - 0.026, h - 0.063),
            (width - 0.071, h - 0.027),
        ]
        # In front of the windscreen, allow the shoulder to rise over the
        # lamp housing before dropping to meet the separate bonnet shut line.
        lift = float(np.clip((cabin_front - 0.03 - z) / 0.51, 0, 1))
        lift = lift * lift * (3.0 - 2.0 * lift)
        lift *= float(np.clip((z - start) / 0.077, 0, 1))
        crest = 0.506 if not k else 0.466
        ridge = min(crest, width - 0.111)
        gap = (0.334 + 0.096 * (z + 1.236)) if not k else (0.292 + 0.066 * (z + 1.293))
        u = min(ridge - 0.041, max(0.341 if not k else 0.302, gap))
        hood_depth = 0.019 + lift * 0.028
        q[9] = (q[9][0], q[9][1] + 0.016 * lift)
        q[10] = (q[10][0], q[10][1] + 0.033 * lift)
        q.extend(
            [
                (ridge, h - 0.014 + 0.045 * lift),
                (u + 0.024, h - hood_depth + 0.027 * lift),
                (u, h - hood_depth),
                (u - 0.031, h - hood_depth + 0.006 + 0.008 * lift),
                (min(0.229, u - 0.048), h - 0.006 - 0.011 * lift),
                (0.051, h - 0.00023),
                (0.0, h),
            ]
        )
        for j in range(5, 11):
            q[j] = (q[j][0], max(q[j][1], q[j - 1][1] + 0.0015))
        for j in range(8, 17):
            q[j] = (min(q[j][0], q[j - 1][0] - 0.003), q[j][1])
        rows.append([(x, y, z) for x, y in q] + [(-x, y, z) for x, y in q[-2::-1]])
    p = np.asarray(rows)

    # The second skin for paint masks and the ink in the joins follow the
    # actual facets. Project to the same triangle diagonal as Assembly.grid.
    def pick(value, station, axis):
        # axis 0 gets the height above x. axis 1 gets half width at y.
        zs = float(np.clip(station, start, stop))
        j = np.searchsorted(samples, zs, side="right").clip(1, len(samples) - 1)
        w = (zs - samples[j - 1]) / (samples[j] - samples[j - 1])
        row = (1.0 - w) * p[j - 1] + w * p[j]
        if axis == 0:
            s = row[8 : (p.shape[1] + 1) // 2][::-1]
            return np.interp(abs(value), s[:, 0], s[:, 1])
        s = row[:11]
        return np.interp(value, s[:, 1], s[:, 0])

    height.top = np.vectorize(lambda x, z: pick(x, z, 0))
    height.flank = lambda y, z: pick(y, z, 1)
    height.rings = np.array(samples)
    # Centre grid normals cover the stripes too. A single UV set avoids
    # stretching the speckled paint across the many wheel-well stations.
    dist = np.r_[
        0, np.mean(np.linalg.norm(np.diff(p, axis=1), axis=2), axis=0).cumsum()
    ]
    uv = np.stack(np.meshgrid(dist / 1.49, (np.array(samples) - start) / 1.44), axis=-1)
    # Retain the arch-to-sill normals but punch out the whole glazed area.
    # The pressed return stops at the upholstered door liner.
    first, last = samples.index(cabin_front), samples.index(cabin_back)
    mask = np.ones((len(rows) - 1, p.shape[1] - 1), bool)
    mask[first:last, 10:-10] = False
    if k == 1:
        mask[last:, 10:-10] = False
    i, j = [samples.index(z) for z in bonnet]
    mask[i:j, 13:-13] = False
    small_bonnet(a, k, p[i : j + 1, 13:-13])
    side_doors(a, k, p, samples, mask, first, last)
    if k == 0:
        stripes = np.zeros_like(mask)
        stripes[:first, [15, -16]] = True
        stripes[last:, [15, -16]] = True
        a.grid(porcelain, p, uv, cells=stripes & mask)
        mask &= ~stripes
    a.grid(m, p, uv, cells=mask, crease=np.deg2rad(86.0))
    for index in [first] if k else (first, last):
        edge = p[index, 10:-10]
        lower = edge.copy()
        lower[:, 1] = 0.904 if k == 0 else 0.813
        a.grid(ink, [edge, lower], flip=index == first)
    fan(a, m, p[0, ::-1], [0.0, sill + 0.113, start], -Z)
    if k == 0:
        rally_boot(a, p, last)
        a.box(base,[0,.265,1.207],[.786,.036,.053])
    else:
        courier_back(a, p, last)
    cap = 0.334 if not k else 0.288
    a.box(
        base,
        (0, (sill + cap) * 0.5, (start + stop) * 0.5),
        # The steering shoulder sweeps further inboard than the liner at
        # the same height on the straight. The cast base sits between both.
        (sling * (1.63 if k == 0 else 1.72), cap - sill, stop - start - 0.169),
    )
    # Each apron comes back to the same leading or trailing station as
    # the wheel housings. Keep the centre plate exposed for the van bands.
    bottom = sill - (.071 if not k else .058)
    for u,v in [(start,d.f-lead),(d.f+arch,d.b-arch),(d.b+arch,stop)]:
        section = []
        for z in (u, (u+v)*.5, v):
            w = float(np.interp(z,p[:,0,2],p[:,0,0]))
            section.append((z, w+.012, sill-.026, sill+.008))
        chassis.pan(a, section, flange=.022)
    if k:
        chassis.flutes(a,bottom,-.343,.767,.104,metal=chassis.zinc)
        chassis.muffler(a,(-.252,.189,1.356),(-.176,bottom,.613),length=.278)
        # Leave the centre flat where the rubber bands pass under the van.
        chassis.shield(a,.129,-1.329,-.979,.233,vents=2)
        chassis.tank(a,[.073,.176,1.157],.337,.292,.039)
    else:
        chassis.flutes(a,bottom,.056,1.106,.084,metal=chassis.zinc)
        chassis.muffler(a,(.32,.196,1.327),(.219,bottom,.554))
        chassis.shield(a,.178,-1.206,-.827,.281)
        chassis.tank(a,[-.063,.227,1.101],.439,.248,.057)
        chassis.flutes(a,.231,.047,.587,.399,count=1)
    chassis.sump(a,[0,bottom,d.f+.191],.297,.257,.038, fins=3)
    for sign0 in (-1, 1):
        for s in (d.f, d.b):
            # Take the paint nicks directly from the rolled lip. A circular
            # guide would leave them hanging in the air as the wing tapers.
            take = (p[:, 0, 2] >= s - opening(s, -1) - .0001) & (p[:, 0, 2] <= s + arch + .0001)
            edge = p[take, 3 if sign0 > 0 else -4]
            chip(a, edge, 31 + int((s + sign0) * 11), 17, 0.006, X * sign0)
            lip = p[take, 0 if sign0 > 0 else -1]
            wheelhouse(a,d,sign0,s,lip,sill,depth=.301 if not k else .242,
                       top=d.top+.035)
    return height


def round_lamps(a, k, dx, y, z, r):
    m = finish[k]
    for i in (-1, 1):
        p = np.array([i * dx, y, z])
        turn(
            a,
            m,
            p,
            [
                (-0.018, r * 0.911),
                (0.0, r * 1.044),
                (0.073, r * 1.235),
                (0.089 if k else 0.168, r * 1.235),
                (0.104 if k else 0.198, r * 0.963),
            ],
            Z,
            16,
        )
        lamp(a, p - Z * 0.018, -Z, r, clear, 18)
        lamp(
            a,
            p - Z * (0.036 if k == 1 else 0.013) - Y * r * 1.514,
            -Z,
            r * 0.49,
            amber,
            12,
        )


def ribbon(a, m, lo, hi, z, top, bias=0.003):
    x, z = np.meshgrid(np.linspace(lo, hi, 3), z[::-1])
    a.grid(m, np.stack([x, top(x, z) + bias, z], axis=-1))


def button():
    k = 0
    m = turquoise
    d = DESIGNS[k]
    a = Mechanism("Button • No. 8")
    # Heights forward of the screen include the particular bump over the motor.
    g = gauge(k)
    stations = [(-1.274, 0.687), (-1.247, 0.745), (-1.197, 0.829)]
    for s in [-1.144, -1.06, -0.946, -0.825, -0.74, -0.669]:
        stations.append((s, float(g.heights(0.0, s))))
    stations.extend(
        [
            (-0.568, 0.983),
            (-0.418, 0.978),
            (-0.257, 0.967),
            (-0.06, 0.969),
            (0.26, 0.967),
            (0.416, 0.967),
            (0.654, 0.961),
            (0.834, 0.956),
            (1.041, 0.957),
            (1.124, 0.962),
            (1.21, 0.926),
            (1.245, 0.866),
            (1.269, 0.81),
            (1.286, 0.812),
        ]
    )
    height = hatch_shell(a, 0, stations, 0.257, 0.831)
    roof = cabin(
        a, k, 0.611, 0.486, -0.565, -0.254, 0.818, 1.124, 0.94, 1.404, 0.321, 0.182
    )
    for i in (-1, 1):
        x1, x2 = sorted([0.051 * i, 0.229 * i])
        ribbon(a, porcelain, x1, x2, np.linspace(-0.343, 0.884, 15), roof, 0.004)
        for s in [d.b, d.f]:
            block(
                a,
                orange_flap,
                (i * 0.644, 0.292, s + 0.408),
                (0.321, 0.365, 0.052),
                0.021,
                rot_x(-0.123),
            )
        lamp(a, (i * 0.263, 0.486, -1.38), -Z, 0.119, clear, 18)
        taillight(a, (i * 0.533, 0.65, 1.275), 0.071)
    block(a, base, [0, 0.51, -1.268], (0.731, 0.262, 0.069), 0.029)
    grille(a, (0.0, 0.51, -1.279), 0.756, 0.255, 5)
    a.box(gun, (0.0, 0.742, -1.251), (0.04, 0.021, 0.029))
    badge(a, chrome, [0.0, 0.742, -1.259], -X, Y, 0.063, 0.032, 0.014, 0.009, 3)
    round_lamps(a, k, 0.493, 0.703, -1.241, 0.135)
    pressed_bumper(a, 1.396, 0.357, -1.279)
    lamp(a, (0.0, 0.486, -1.383), -Z, 0.119, clear, 18)
    pressed_bumper(a, 1.414, 0.393, 1.328)
    # Rolled black spoiler follows the curve of the roof line.
    b = Assembly("Spoiler")
    loft(
        b,
        rim_black,
        [
            (-0.495, 0.07, -0.044, 0.036),
            (-0.476, 0.102, -0.072, 0.061),
            (-0.431, 0.115, -0.084, 0.078),
            (-0.306, 0.118, -0.061, 0.11),
            (0.0, 0.118, -0.037, 0.13),
            (0.306, 0.118, -0.061, 0.11),
            (0.431, 0.115, -0.084, 0.078),
            (0.476, 0.102, -0.072, 0.061),
            (0.495, 0.07, -0.044, 0.036),
        ],
        power=3.51,
        sides=16,
    )
    a.join(b, (0.0, 1.469, 0.823), rot_y(pi * 0.5))
    pipe(a, (0.32, 0.196, 1.327))
    return finished(a)


def parcel():
    k = 1
    m = butter
    d = DESIGNS[k]
    g = gauge(k)
    a = Mechanism("Special Delivery")
    stations = [(-1.372, 0.59), (-1.351, 0.709), (-1.315, 0.776)]
    for s in [-1.282, -1.226, -1.111, -0.976, -0.89, -0.825]:
        stations.append((s, float(g.heights(0.06, s))))
    stations.extend(
        [
            (-0.763, 0.925),
            (-0.621, 0.908),
            (-0.53, 0.909),
            (-0.32, 0.904),
            (-0.11, 0.904),
            (0.04, 0.907),
            (0.33, 0.905),
            (0.698, 0.906),
            (0.971, 0.908),
            (1.144, 0.899),
            (1.21, 0.893),
            (1.265, 0.865),
            (1.302, 0.827),
            (1.327, 0.731),
        ]
    )
    height = hatch_shell(a, k, stations, 0.203, 0.729)
    roof_front, roof_back = -0.486, 1.121
    roof = cabin(
        a,
        k,
        0.575,
        0.458,
        -0.748,
        roof_front,
        roof_back,
        1.259,
        0.858,
        1.274,
        0.026,
        0.097,
        blank=True,
    )
    grille(a, (0.0, 0.477, -1.36), 0.716, 0.222, 5)
    round_lamps(a, k, 0.468, 0.62, -1.334, 0.117)
    pressed_bumper(a, 1.345, 0.274, -1.361)
    pressed_bumper(a, 1.354, 0.279, 1.367)
    pipe(a, (-0.252, 0.189, 1.356), 0.051)
    for i in [-1, 1]:
        taillight(a, (i * 0.502, 0.558, 1.324), 0.067)
        for z in [-1.359, 1.361]:
            block(a, chrome, [i * 0.318, 0.278, z], (0.064, 0.151, 0.157), 0.024)
    # A narrow post holds the badge off the sloping nose. The faceplate
    # is thin enough for both rounded edges to keep their full bevel.
    a.box(gun, (0.0, 0.667, -1.362), (0.078, 0.016, 0.04))
    badge(a, chrome, [0.0, 0.667, -1.374], -X, Y, 0.102, 0.025, 0.01, 0.011)
    # The bodywork is pressed metal. The rocket is a different toy, complete
    # with a machined nose and folded fins. A straight barrel rests on the
    # roof crown. Use a whole number of facets per quadrant for bottom contact.
    c = Y * EXHAUST[k][1][1] + Z * 0.238
    radius = c[1] - roof(0, (roof_front + roof_back) / 2)
    turn(
        a,
        rouge,
        c,
        [
            (-0.628, 0.145),
            (-0.601, 0.166),
            (-0.537, 0.18),
            (-0.266, radius),
            (0.192, radius),
            (0.422, 0.184),
            (0.524, 0.152),
            (0.636, 0.121),
            (0.726, 0.082),
        ],
        Z,
        24,
    )
    turn(
        a,
        chrome,
        c,
        [
            (-0.978, 0.0),
            (-0.941, 0.044),
            (-0.861, 0.081),
            (-0.698, 0.138),
            (-0.616, 0.156),
            (-0.609, 0.146),
        ],
        Z,
        18,
    )
    turn(
        a,
        wire,
        c,
        [(-0.609, 0.149), (-0.594, 0.174), (-0.565, 0.178), (-0.56, 0.171)],
        Z,
        18,
    )
    turn(
        a,
        chrome,
        c,
        [(0.62, 0.109), (0.79, 0.095), (0.832, 0.065), (0.832, 0.048), (0.802, 0.047)],
        Z,
        14,
    )
    stud(a, ink, c + 0.802 * Z, Z, 0.045, 0.009, 14)
    for ang in [0.0, 1.992, -1.992]:
        fin = Assembly("Fin")
        loft(
            fin,
            rouge,
            [
                (0.267, 0.015, 0.157, 0.194),
                (0.37, 0.028, 0.137, 0.272),
                (0.501, 0.032, 0.113, 0.349),
                (0.772, 0.035, 0.092, 0.356),
                (0.829, 0.021, 0.128, 0.339),
                (0.831, 0.009, 0.221, 0.324),
            ],
            power=5,
            sides=12,
        )
        a.join(fin, c, rot_z(ang))
    # Slide the loops behind the cab. Both pass under the baseplate
    # between the axles, ahead of the rear arches and the rocket fins.
    load = a.frame(details=False)
    tie_down(a, elastic, load, 0.131 * Z, X + 0.041 * Z, 0.052, 0.015)
    tie_down(a, elastic, load, 0.332 * Z, X - 0.024 * Z, 0.048, 0.015)
    return finished(a)


def speedster(a, k, stations, lip, seat, hoop):
    """Elliptical cross sections with a genuine cutaway to the bucket."""
    m = finish[k]
    # Width, floor and crown at each station. Angular cut is zero on unbroken rings.
    zs, ws, lows, highs, arc = np.array(stations).T
    t = np.linspace(0, 1, 33 if k == 5 else 25)
    angle = pi * 0.5 + arc[:, None] + (tau - 2 * arc[:, None]) * t
    x = ws[:, None] * np.cos(angle)
    y = 0.5 * (highs + lows)[:, None] + 0.5 * (highs - lows)[:, None] * np.sin(angle)
    z = np.broadcast_to(zs[:, None], x.shape)
    p = np.stack([x, y, z], axis=-1)
    uv = np.stack([angle / tau * 1.6, (z - zs[0]) / 1.33], axis=-1)
    # Compute the normals from the cross-sections independently of where
    # the cockpit opening cuts through them. This avoids a vertical seam.
    radii = (highs - lows) * 0.5

    def slope(a):
        return PchipInterpolator(zs, a).derivative()(zs)[:, None]

    nx = np.cos(angle) / ws[:, None]
    ny = np.sin(angle) / radii[:, None]
    nz = -nx * slope(ws) * np.cos(angle) - ny * (
        slope((highs + lows) * 0.5) + slope(radii) * np.sin(angle)
    )
    normals = unit(np.stack([nx, ny, nz], axis=-1))
    if k == 5:
        # Form a pinched casing in the actual end rings. The points at each
        # groove turn inward, including the depth of the cap and its normals.
        # Zero displacement at the rim keeps the garnish and seat registered.
        tip = np.where(z > 0, 1.478, 1.403)
        falloff = np.clip(1.0 - (tip - abs(z)) / 0.231, 0.0, 1.0)
        fold = np.maximum(0.0, np.cos(8.0 * angle)) * falloff
        p[..., 2] -= np.sign(z) * fold * 0.046
        p[..., 0] *= 1.0 - fold * 0.089
        mid = ((highs + lows) * 0.5)[:, None]
        p[..., 1] -= (p[..., 1] - mid) * fold * 0.089
        dt = np.gradient(p, axis=1)
        dt[:, 0] = dt[:, -1] = 0.5 * (p[:, 1] - p[:, -2])
        dz = np.gradient(p, axis=0)
        shaping = unit(np.cross(dt, dz))
        amount = np.minimum(1.0, falloff * 2.35)[..., None]
        normals = unit(normals * (1.0 - amount) + amount * shaping)
    for i, v in enumerate(arc):
        if not v:
            normals[i, 0] = normals[i, -1] = unit(normals[i, 0] + normals[i, -1])
    from roadsters import open_cowl

    open_cowl(a, k, p, uv, normals, zs)
    for i, d in [(0, -Z), (-1, Z)]:
        fan(a, m, p[i, :: int(d[2])], [0.0, (highs[i] + lows[i]) * 0.5, zs[i]], d)
    cut = np.flatnonzero(arc > 0)
    f = cut[0] - 1
    b = cut[-1] + 1
    edge = np.concatenate([p[f : b + 1, 0], p[b - 1 : f - 1 : -1, -1]])
    if k == 2:
        # Pin the bottom of the deflector to the actual lip of the cockpit.
        a.deflector = np.vstack([p[f + 5 : f : -1, 0], p[f : f + 6, -1]])
    c = edge.mean(axis=0)
    inner = edge + (c - edge) * [0.08, 0.0, 0.062]
    lower = inner + (c - inner) * [0.15, 0.0, 0.19]
    lower[:, 1] = seat[0] - 0.115
    a.grid(leather, [edge, inner, lower])
    fan(a, leather, lower, lower[:-1].mean(axis=0), Y)
    tube(a, lip, edge, 0.024, 6)
    bucket(a, 0.0, seat[0], seat[1], seat[2])
    for sign0 in (-1, 1):
        a.box(iron, [sign0*.131,seat[0]-.083,seat[1]-.141],
              [.034,.075,.297*seat[2]])
    wheel = np.array(DRIVER[k][:3])
    a.bar(gun, wheel - Y * 0.165 - Z * 0.163, wheel, 0.023, 7)
    # A tiny instrument pod and two lens rings look back at the driver.
    panel = wheel + Y * 0.006 - Z * 0.173
    block(a, leather, panel, (0.38, 0.191, 0.076))
    a.dial_centres = []
    for j in [-1, 1]:
        pin = panel + X * j * 0.075 + Z * 0.038
        a.dial_centres.append((pin + 0.026 * Z).tolist())
        stud(a, chrome, pin, Z, 0.061, 0.012, 12)
        stud(a, ink, pin + Z * 0.009, Z, 0.053, 0.011, 12)
        tube(
            a,
            chalk,
            [pin + 0.021 * Z, pin + 0.021 * Z + 0.029 * X + 0.024 * Y * j],
            0.004,
            4,
        )
    start, high, w, z0 = hoop
    bars = [(w, start - 0.043, z0)]
    for ang in np.linspace(0.0, pi, 15):
        bars.append(
            (w * cos(ang), high - w + w * sin(ang), z0 + 0.026 + 0.018 * sin(ang))
        )
    bars.append((-w, start - 0.043, z0))
    tube(a, chrome, bars, 0.038 if k == 2 else 0.033, 9)
    for sign0 in [-1.0, 1.0]:
        stud(a, gunlight, [sign0 * w, start - 0.034, z0], Y, 0.054, 0.056)

    def roof(x, z):
        w = PchipInterpolator(zs, ws)(z)
        lo = PchipInterpolator(zs, lows)(z)
        hi = PchipInterpolator(zs, highs)(z)
        return 0.5 * (hi + lo) + 0.5 * (hi - lo) * np.sqrt(
            np.clip(1.0 - (x / w) ** 2, 0.0, 1.0)
        )

    return roof


def comet():
    k = 2
    g = gauge(k)
    a = Mechanism("Red Racer")
    p = [
        (-1.385, 0.184, 0.194, 0.565, 0.0),
        (-1.361, 0.231, 0.171, 0.619, 0.0),
        (-1.33, 0.266, 0.157, 0.704, 0.0),
    ]
    for s, w, b in [
        (-1.243, 0.299, 0.156),
        (-1.104, 0.337, 0.161),
        (-0.981, 0.358, 0.164),
        (-0.821, 0.369, 0.168),
        (-0.641, 0.371, 0.17),
        (-0.481, 0.399, 0.173),
        (-0.291, 0.413, 0.174),
        (-0.238, 0.406, 0.175),
    ]:
        p.append((s, w, b, float(g.heights(0.0, s)), 0.0))
    p.extend(
        [
            (-0.139, 0.409, 0.173, 0.984, 0.0),
            (-0.131, 0.41, 0.173, 0.986, 0.38),
            (-0.091, 0.411, 0.174, 0.986, 0.62),
            (-0.019, 0.411, 0.176, 0.992, 0.829),
            (0.103, 0.413, 0.18, 0.989, 0.998),
            (0.224, 0.417, 0.18, 0.969, 1.095),
            (0.364, 0.418, 0.183, 0.962, 1.106),
            (0.504, 0.419, 0.184, 0.982, 1.088),
            (0.625, 0.422, 0.185, 1.038, 1.024),
            (0.706, 0.42, 0.189, 1.083, 0.926),
            (0.774, 0.42, 0.193, 1.132, 0.816),
            (0.812, 0.419, 0.199, 1.157, 0.622),
            (0.838, 0.419, 0.204, 1.16, 0.415),
            (0.856, 0.416, 0.205, 1.161, 0.0),
            (0.938, 0.412, 0.217, 1.145, 0.0),
            (1.095, 0.395, 0.243, 1.08, 0.0),
            (1.212, 0.353, 0.27, 0.994, 0.0),
            (1.331, 0.269, 0.312, 0.879, 0.0),
            (1.409, 0.163, 0.373, 0.77, 0.0),
            (1.451, 0.087, 0.447, 0.657, 0.0),
            (1.462, 0.022, 0.521, 0.594, 0.0),
        ]
    )
    p = [
        (z, w + 0.013 * np.exp(-(((z - 0.148) / 0.494) ** 2)), lo, hi, arc)
        for z, w, lo, hi, arc in p
    ]
    top = speedster(a, k, p, chrome, (0.526, 0.622, 1.318), (0.998, 1.356, 0.273, 1.02))
    belly(a, k, 0.245, 0.158, 0.145, 0.102)
    # Narrow centre keel and a finned cover for the straight-six.
    chassis.flutes(a,.158,.104,1.272,.071,count=1,metal=iron)
    chassis.sump(a,[0,.15,-.573],.216,.384,.029,fins=6)
    chassis.sump(a,[0,.153,.579],.195,.272,.024,gun)
    for s in (-1,1):
        tube(a,iron,[[s*.063,.165,.732],[s*.078,.162,.956],
                     [s*.065,.239,1.089],[0,.339,1.237]],.031,7)
        for z in (-.267,.45):
            chassis.bolt(a,s*.068,.141,z,.019,s*.786)
    bearing_plates(a, k)
    # The silver surround has a separate rake and raised vertical slats.
    q = rot_x(0.213)
    c = np.array([0.0, 0.445, -1.416])
    # Cast shroud, continuous with the tube skin under the swept grille.
    turn(
        a,
        rouge,
        c,
        [
            (-0.237, 0.237),
            (-0.143, 0.286),
            (-0.061, 0.274),
            (-0.022, 0.259),
            (0.002, 0.235),
        ],
        -q[2],
        20,
    )
    badge(a, chrome, [0.0, 0.713, -1.312], -X, q[1], 0.066, 0.034, 0.016, 0.018, 2)
    turn(
        a,
        chrome,
        c,
        [
            (-0.085, 0.237),
            (-0.034, 0.249),
            (-0.012, 0.246),
            (0.018, 0.213),
            (0.018, 0.199),
        ],
        -q[2],
        20,
    )
    turn(a, carpet, c, [(-0.03, 0.219), (0.012, 0.202), (0.011, 0.0)], -q[2], 20)
    for j in range(-4, 5):
        h = sqrt(0.212**2 - (0.044 * j) ** 2)
        p0 = c + X * j * 0.044 - q[2] * 0.019
        tube(a, chrome, [p0 - h * q[1], p0 - 0.009 * q[2], p0 + h * q[1]], 0.0125, 6)
    # Bent polycarbonate wind deflector with a fine stainless surround.
    edge = a.deflector + 0.016 * Y - 0.008 * Z
    rail = edge.copy()
    rail[:, 0] *= 0.948
    rail[:, 1] = 0.965 + 0.204 * np.sqrt(np.clip(1 - (rail[:, 0] / 0.345)**2, 0, 1))
    rail[:, 2] += 0.105
    a.grid(pane, [edge, rail], flip=True)
    tube(a, chrome, edge, 0.015, 6)
    tube(a, chrome, rail, 0.009, 5)
    for i in [-1, 1]:
        stud(a, gun, edge[0 if i < 0 else -1] - 0.044 * Y, Y, 0.028, 0.06, 8)
        tube(a, gun, [edge[0 if i < 0 else -1], rail[0 if i < 0 else -1]], 0.018, 5)
        for t in [0.0, 0.089]:
            pts = np.array(
                [
                    (0.24 * i, 0.514 + t, 0.041),
                    (0.411 * i, 0.514 + t, 0.044),
                    (0.446 * i, 0.514 + t, 0.074),
                    (0.452 * i, 0.514 + t, 0.117),
                    (0.453 * i, 0.514 + t, 0.46),
                    (0.432 * i, 0.514 + t, 0.512),
                ]
            )
            tube(a, chrome, pts, 0.038, 7)
            stud(a, gunlight, pts[1], X * i, 0.058, 0.018)
        lamp(a, [0.26 * i, 0.53, 1.352], unit(Z + X * 0.561 * i), 0.071, scarlet, 12)
        # Jewel LEDs beside the grille maintain its upright pre-war profile.
        lamp(a, [i * 0.253, 0.449, -1.397], unit(-Z + X * i * 0.39), 0.059, clear, 12)
    tube(a, chrome, [(0.304, 0.826, -0.079), (0.385, 0.98, -0.132)], 0.016, 6)
    a.ball(chrome, (0.391, 0.995, -0.137), (0.073, 0.073, 0.043), 12, 7)
    stud(a, gunlight, (0.391, 0.995, -0.113), Z, 0.061, 0.017, 12)
    pipe(a, (0.0, 0.339, 1.382), 0.054)
    return finished(a)


mustard = sw("Mustard", 0xFFBD03, 0.28, 0.126)
biscuit = stock(
    "Fresh bun", "shop", 3, 0.463, 0.13, colour=0xF09D45, gain=1.07, bump=0.18
)
baked = sw("Crust", 0xB65A27, 0.494, 0.129)
seam = sw("Tied ends", 0x821708, 0.375, 0.148)


def piping(a, top):
    # Each bend marks a turn of the squeeze bottle. Join neighbouring
    # circles with their common inside tangent so the bead never pinches.
    centres = np.array(
        [
            [-0.084, -1.032],
            [0.100, -0.812],
            [-0.092, -0.607],
            [0.086, -0.378],
            [-0.107, -0.154],
            [0.070, 0.044],
        ]
    )
    radii = [0.080, 0.085, 0.078, 0.081, 0.078, 0.079]
    sweep = []
    a0 = -0.38
    for i, ((cx, cz), r) in enumerate(zip(centres, radii)):
        side = np.sign(cx)
        a1 = 0.39
        if i + 1 < len(centres):
            d = centres[i + 1] - centres[i]
            length = np.linalg.norm(d)
            u = d / length
            ratio = (r + radii[i + 1]) / length
            normal = ratio * u - side * np.sqrt(1 - ratio**2) * np.array([-u[1], u[0]])
            a1 = np.arctan2(normal[1], side * normal[0])
        angles = np.linspace(a0, a1, round(3.2 * (a1 - a0)) + 1)
        arc = np.column_stack((cx + side * r * np.cos(angles), cz + r * np.sin(angles)))
        if sweep:
            sweep.extend(np.linspace(sweep[-1], arc[0], 5)[1:-1])
        sweep.extend(arc)
        a0 = -a1
    q = [[x, top(x, z) + 0.052 + 0.004 * sin((z + 1.057) * 16.88), z] for x, z in sweep]
    hood = a.leaves["bonnet"]
    tube(hood, mustard, q, 0.063, 10)
    for e in [0, -1]:
        hood.ball(mustard, q[e], (0.0635,) * 3, 10, 6)


def frank():
    k = 5
    g = gauge(k)
    d = DESIGNS[k]
    a = Mechanism("Top Dog")
    p = [
        (-1.403, 0.062, 0.676, 0.844, 0.0),
        (-1.388, 0.146, 0.557, 0.919, 0.0),
        (-1.326, 0.238, 0.467, 1.011, 0.0),
        (-1.214, 0.302, 0.436, 1.097, 0.0),
        (-1.055, 0.339, 0.44, 1.145, 0.0),
        (-0.77, 0.359, 0.447, 1.165, 0.0),
        (-0.441, 0.367, 0.459, 1.202, 0.0),
        (-0.089, 0.369, 0.476, 1.234, 0.0),
        (0.102, 0.375, 0.492, 1.257, 0.0),
        (0.157, 0.376, 0.504, 1.263, 0.0),
        (0.188, 0.377, 0.51, 1.265, 0.0),
        (0.195, 0.377, 0.513, 1.264, 0.407),
        (0.229, 0.377, 0.517, 1.264, 0.696),
        (0.305, 0.377, 0.516, 1.27, 0.939),
        (0.415, 0.376, 0.517, 1.279, 1.104),
        (0.561, 0.378, 0.526, 1.298, 1.115),
        (0.702, 0.382, 0.529, 1.309, 1.033),
        (0.785, 0.383, 0.53, 1.326, 0.852),
        (0.853, 0.383, 0.533, 1.346, 0.584),
        (0.892, 0.383, 0.537, 1.351, 0.296),
        (0.898, 0.382, 0.538, 1.354, 0.0),
        (1.039, 0.379, 0.542, 1.378, 0.0),
        (1.189, 0.359, 0.551, 1.358, 0.0),
        (1.321, 0.321, 0.599, 1.309, 0.0),
        (1.405, 0.245, 0.691, 1.25, 0.0),
        (1.451, 0.154, 0.788, 1.13, 0.0),
        (1.478, 0.041, 0.901, 1.02, 0.0),
    ]
    # A plump, slightly off-centre casing. The meat creases and the
    # garnish fade into the surface, and the steering wheel stays clear.
    p = [
        (z, w * (1.105 - 0.064 * np.exp(-(((z - 0.528) / 0.33) ** 2))), lo, hi, arc)
        for z, w, lo, hi, arc in p
    ]
    top = speedster(
        a, k, p, chrome, (0.887, 0.728, 0.916), (1.133, 1.598, 0.252, 0.883)
    )
    bearing_plates(a, k)
    # Close the two pinched ends with a small twist of darker lacquer.
    for sign0 in [-1.0, 1.0]:
        c = np.array(
            [0.0, 0.76 if sign0 < 0 else 0.954, -1.383 if sign0 < 0 else 1.458]
        )
        stud(a, seam, c, Z * sign0, 0.036, 0.023, 8)
        stud(a, frank_red, c + Z * sign0 * 0.021, Z * sign0, 0.021, 0.011, 7)
    piping(a, top)
    # Two halves of a toasted bun. Leave a slot for the red casting and a
    # curved recess by each tyre so it can turn at full lock.
    belly(a, k, 0.358, 0.193, 0.347, 0.205)
    # Rolled grill plate under the bun with transverse ribs and raised
    # brackets for the three chromed headers on each side.
    chassis.sump(a,[0,.193,.018],.448,1.184,.032,fins=9)
    for side in (-1,1):
        a.box(iron,[side*.264,.191,.028],[.053,.052,1.58])
        for z in (-.496,.503):
            chassis.bolt(a,side*.264,.164,z,.022,side*.87)
    for i in [-1.0, 1.0]:
        half = Assembly("Bun")
        stations = []
        for z, r, h in [
            (-1.306, 0.035, 0.067),
            (-1.274, 0.082, 0.135),
            (-1.231, 0.131, 0.192),
            (-1.184, 0.174, 0.259),
            (-1.121, 0.222, 0.298),
            (-1.018, 0.266, 0.333),
            (-0.866, 0.269, 0.357),
            (-0.641, 0.272, 0.384),
            (-0.361, 0.298, 0.385),
            (-0.01, 0.31, 0.405),
            (0.393, 0.297, 0.431),
            (0.497, 0.283, 0.444),
            (0.599, 0.275, 0.446),
            (0.765, 0.264, 0.436),
            (0.951, 0.248, 0.433),
            (1.104, 0.244, 0.421),
            (1.178, 0.222, 0.386),
            (1.238, 0.197, 0.318),
            (1.274, 0.162, 0.245),
            (1.308, 0.115, 0.172),
            (1.334, 0.063, 0.1),
            (1.343, 0.012, 0.02),
        ]:
            center = 0.596 + 0.055 * z + 0.016 * np.cos(z * 1.6)
            stations.append([z, r, center - h, center + h])
        loft(half, biscuit, stations, power=2.04, sides=18)
        # Round the inboard edge under the seat well without narrowing the outer crust.
        for mat, (pos, norm, uv, tri) in half.batches():
            z = pos[:, 2]
            w = np.clip((0.477 - np.abs(z - 0.549)) / 0.139, 0.0, 1.0)
            inside = np.clip((pos[:, 0] * (-i) + 0.025) / 0.167, 0.0, 1.0)
            pos[:, 1] -= w * inside * np.clip(pos[:, 1] - 0.671, 0.0, 0.6)
            cut = np.clip((0.51 - np.abs(z - d.f)) / 0.168, 0.0, 1.0) * np.clip(
                (0.901 - pos[:, 1]) / 0.245, 0.0, 1.0
            )
            pos[:, 0] -= (
                i * 0.116 * cut * np.clip((pos[:, 0] * i + 0.068) / 0.232, 0.0, 1.0)
            )
            # Keep the split bun below the cassette and clock spring.
            # Continue the inner crumb down to the mounting plate.
            local = np.abs(pos[:, 0] + 0.313 * i)
            relief = np.clip((0.353 - local) / 0.084, 0.0, 1.0) * np.clip(
                (0.941 - z) / 0.122, 0.0, 1.0
            )
            pos[:, 1] -= relief * np.maximum(0.0, pos[:, 1] - 0.69)
            a.mesh(mat, pos + X * 0.313 * i, norm, uv, tri)
        for j in range(3):
            offset = j * 0.118
            p = [
                (i * 0.529, 0.719, 0.061 + offset),
                (i * 0.669, 0.716, 0.058 + offset),
                (i * 0.689, 0.666, 0.047 + offset),
                (i * 0.684, 0.591, 0.026 + offset),
                (i * 0.678, 0.42, -0.004 + offset),
                (i * 0.659, 0.354, -0.082 + offset),
                (i * 0.647, 0.343, -0.147 + offset),
                (i * 0.634, 0.341, -0.318 + offset),
            ]
            q = np.array(p) + Y * (-j * 0.063)
            q[:4, 1] += j * 0.052
            q[:, 2] = -0.056 - q[:, 2]
            q[-2:, 0] += i * 0.031
            q[-1] = [i * 0.69, 0.32 - j * 0.045, 0.307]
            tube(a, chrome, q, 0.037, 8)
            stud(a, chrome, q[1] - 0.042 * i * X, i * X, 0.056, 0.075, 10)
        # Three primaries join a short, outward-canted collector. Its flame
        # can clear the rear wheel at full droop and is visible in chase view.
        tip = np.array([i * 0.719, 0.319, 0.422])
        axis = unit(np.array([i * 0.493, 0.02, 1.0]))
        turn(
            a,
            chrome,
            tip,
            [
                (-0.207, 0.083),
                (-0.097, 0.094),
                (-0.014, 0.077),
                (0.003, 0.073),
                (0.003, 0.055),
                (-0.06, 0.049),
            ],
            axis,
            14,
        )
        stud(a, carpet, tip - axis * 0.031, axis, 0.056, 0.004, 12)
        # A chromed frame turns under the bun to carry both headlights.
        a.bar(
            gunlight,
            (i * 0.256, 0.302, -1.03),
            (i * 0.305, 0.337, -1.379),
            0.041,
            8,
            False,
        )
        a.bar(
            chrome,
            (i * 0.421, 0.347, -1.379),
            (i * 0.399, 0.47, -1.241),
            0.039,
            8,
            False,
        )
        lamp(a, (i * 0.422, 0.455, -1.394), -Z, 0.137, clear, 16)
        a.bar(
            chrome,
            (i * 0.346, 0.481, 1.269),
            (i * 0.356, 0.602, 1.376),
            0.045,
            8,
            False,
        )
        lamp(a, (i * 0.352, 0.614, 1.374), Z, 0.107, scarlet, 14)
    pressed_bumper(a, 0.967, 0.336, -1.373, 0.117)
    pressed_bumper(a, 0.973, 0.443, 1.291, 0.112)
    return finished(a)


def arches(a, d):
    for sign0 in [-1, 1]:
        for end, s in enumerate([d.f, d.b]):
            # A rolled edge tracing the outside of a stamped steel guard. The
            # underside clears both full steering and one-wheel compression.
            v = np.linspace(-pi / 2, pi / 2, 17)
            t = np.cos(v) ** 0.848
            z = np.sin(v)
            sections = []
            for x, width, top, bottom in [
                (0.474, 0.536, 1.31, 0.983),
                (0.728, 0.524, 1.295, 0.978),
                (0.758, 0.525, 1.296, 0.981),
                (0.775, 0.541, 1.326, 0.987),
                (0.781, 0.579, 1.385, 0.999),
                (0.763, 0.619, 1.458, 1.022),
                (0.705, 0.642, 1.525, 1.046),
                (0.581, 0.644, 1.559, 1.058),
                (0.416, 0.627, 1.505, 1.049),
            ]:
                # The far end turns into the back of the tail lamp housing,
                # or rolls round the side of the main headlight.
                end_bend = (0.086 if end else 0.122) * (1 - t) ** 2.45
                lateral = sign0 * (x - end_bend)
                y = bottom + (top - bottom) * t
                if end:
                    y -= (top - 1.23) * 0.156 * t
                flare = np.clip((width - 0.542) * 11.0, 0.0, 1.0)
                # Deep outer corners around the lamps, shorter inner wheel well.
                outside = np.clip((z if end else -z) * 4.0, 0.0, 1.0)
                width = (
                    width - 0.048 * (1 - flare) * t + 0.038 * flare * outside * t**1.25
                )
                sections.append(np.c_[lateral, y, s + width * z])
            q = np.array(sections)
            distances = np.r_[
                0, np.linalg.norm(np.diff(q[3], axis=0), axis=-1).cumsum()
            ]
            across = np.r_[
                0, np.mean(np.linalg.norm(np.diff(q, axis=0), axis=-1), axis=1).cumsum()
            ]
            uv = np.stack(np.meshgrid(distances / 1.76, across / 1.76), axis=-1)
            a.grid(plum, q[1:], uv[1:], flip=sign0 > 0)
            a.grid(ink, q[:2], flip=sign0 > 0)
            # Keep the axles exposed below the lifted pickup, with a
            # continuous inner apron above the two spring hangers.
            inner = q[0].copy()
            # Press the tower inboard of the full coil envelope, including
            # the damper's lateral swing as one side of the axle drops.
            inset = np.clip((0.26 - abs(inner[:, 2] - s)) / 0.115, 0, 1)
            inner[:, 0] = sign0 * (0.377 - 0.246 * inset)
            bottom = inner.copy()
            bottom[:, 1] = 0.954
            bottom[:, 0] = sign0 * (0.343 - 0.218 * inset)
            skin(a, base, [bottom, inner, q[0]], sign0 > 0)
            chip(a, q[3] + X * 0.004 * sign0, 53 + end, 16, 0.008, sign0 * X)
            for i in [0, -1]:
                edge = q[:, i]
                fan(a, plum, edge, edge.mean(axis=0) + [0.0, -0.013, 0.0], -Y)


def grape():
    k = 3
    d = DESIGNS[k]
    g = gauge(k)
    a = Mechanism("Grape Stomper")
    # Slim ladder chassis. The axles sit under it with a differential pumpkin
    # and separate spring seats. Wheel cut-outs continue behind the fenders.
    for i in [-1, 1]:
        a.box(gun, (i * 0.179, 0.9, 0.012), (0.126, 0.216, 2.45))
    for z in [d.f, d.b]:
        # A stepped inner wheel house follows the curve of the fender.
        # The long lower edge of the opening clears the axle on rebound.
        a.box(base, (0.0, 1.117, z), (0.374, 0.319, 0.863))
        a.box(base, (0.0, 1.051, z), (0.347, 0.301, 0.647))
        block(a, gun, (0.0, 0.968, z), (0.359, 0.207, 0.328), 0.044)
        a.ball(gun, (0.0, 0.562, z), (0.162, 0.168, 0.146), 9, 5)
        a.bar(gun, (-0.167, 0.543, z), (0.167, 0.543, z), 0.078, 8, False)
        for i in [-1, 1]:
            tube(
                a,
                gunlight,
                [(i * 0.164, 0.929, z + 0.236), (i * 0.176, 1.124, z)],
                0.03,
                6,
            )
            stud(
                a, gun, [i * d.pin_x(), d.top - 0.016, z], Y, d.axle * 1.436, 0.066, 12
            )
    # Reinforce the side rails and give the red coils a dark backing plate.
    for i in [-1, 1]:
        block(a, gun, (i * 0.205, 0.869, 0.0), (0.154, 0.241, 1.896), 0.041)
        for z in [d.f, d.b]:
            block(a, base, (i * 0.191, 1.147, z), (0.125, 0.314, 0.461), 0.038)
            tube(
                a,
                gun,
                [(i * 0.219, 0.88, z * 0.453), (i * 0.261, 0.817, z * 0.81)],
                0.068,
                7,
            )
    a.bar(gun, (0.0, 0.569, d.f), (0.0, 0.553, d.b), 0.053, 8)
    block(a, gun, (0.0, 0.847, -0.012), (0.519, 0.275, 0.549), 0.061)
    block(a, base, (0.0, 0.712, -0.043), (0.49, 0.166, 0.671), 0.042)
    chassis.sump(a,[0,.629,-.043],.451,.538,.036,fins=6)
    for s in (-1,1):
        for z in (-.287,.199):
            chassis.bolt(a,s*.196,.624,z,.034,s*.633)
    # A real, hollow pickup bed. Raised stake pockets, a rolled lip,
    # crosswise tailgate and stamped ribs on its recessed floor.
    # Bridge the seam between the cab floor and the bed cross member.
    a.box(gun, (0.0, 1.152, 0.302), (0.692, 0.16, 0.184))
    block(a, plum, (0.0, 1.282, 0.859), (1.132, 0.106, 1.061), 0.047)
    for i in range(-3, 4):
        a.box(plum, (i * 0.124, 1.342, 0.839), (0.033, 0.017, 0.876))
    for i in [-1, 1]:
        block(a, plum, (i * 0.526, 1.408, 0.844), (0.102, 0.388, 1.173), 0.048)
        block(a, plum, (i * 0.532, 1.604, 0.844), (0.139, 0.063, 1.178))
        tube(a, lilac, [(i * 0.598, 1.608, 0.291), (i * 0.598, 1.608, 1.386)], 0.011, 5)
        chip(
            a,
            [(i * 0.612, 1.603, 0.312), (i * 0.612, 1.603, 1.399)],
            51 + int(i),
            11,
            0.008,
            X * i,
        )
        block(a, plum, (i * 0.501, 1.28, 1.365), (0.197, 0.477, 0.155), 0.072)
        lamp(a, [i * 0.506, 1.283, 1.444], Z, 0.071, scarlet, 12)
    flatbed(a)
    pressed_bumper(a, 1.409, 0.979, 1.432, 0.174)
    block(a, plum, (0.0, 1.074, 1.35), (1.173, 0.179, 0.159), 0.073)
    # Cast bonnet, a shoulder that tapers in, and a lighter lavender spine.
    zs = [
        -1.396,
        -1.367,
        -1.297,
        -1.234,
        -1.171,
        -1.065,
        -0.917,
        -0.781,
        -0.711,
        -0.643,
        -0.558,
    ]
    ys = (
        [1.36, 1.475, 1.559, 1.608]
        + [float(g.heights(0.171, z)) - 0.007 for z in zs[4:-2]]
        # Roll down into the scuttle ahead of the glass, including the trim.
        + [1.655, 1.612]
    )
    widths = [0.267, 0.32, 0.383, 0.438, 0.453, 0.467, 0.469, 0.472, 0.482, 0.49, 0.5]
    power_wagon(a, zs, widths, ys)
    for i in [-1, 1]:
        # The nose is a rounded wing with the headlight sunk into a bezel.
        wing = Assembly("Guard")
        loft(
            wing,
            plum,
            [
                (-1.372, 0.087, 1.111, 1.45),
                (-1.339, 0.159, 1.036, 1.512),
                (-1.271, 0.203, 1.012, 1.546),
                (-1.202, 0.237, 1.14, 1.569),
                (-1.079, 0.246, 1.238, 1.578),
                (-0.926, 0.262, 1.26, 1.58),
                (-0.732, 0.257, 1.27, 1.577),
                (-0.585, 0.193, 1.288, 1.567),
                (-0.448, 0.086, 1.303, 1.493),
            ],
            power=2.74,
            sides=15,
        )
        a.join(wing, (i * 0.477, 0.0, 0.0))
        lamp(a, [i * 0.474, 1.349, -1.377], -Z, 0.129, clear, 16)
        lamp(a, [i * 0.468, 1.142, -1.413], -Z, 0.053, amber, 12)
        tube(
            a, plum, [(i * 0.373, 1.128, -1.348), (i * 0.428, 1.133, -1.324)], 0.073, 8
        )
    block(a, plum, (0.0, 1.1, -1.27), (1.138, 0.19, 0.272), 0.085)
    c = np.array([0.0, 1.262, -1.388])
    badge(a, chrome, c, -X, Y, 0.783, 0.357, 0.14, 0.026, 3)
    badge(a, base, c - Z * 0.022, -X, Y, 0.739, 0.308, 0.112, 0.014, 3)
    for j in range(4):
        h = (j - 1.5) * 0.084
        w = 0.779 - 0.051 * abs(j - 1.5)
        # Roll the back of each bar into the dark radiator pressing.
        badge(a, chrome, c - Z * 0.034 + Y * h, -X, Y, w, 0.039, 0.018, 0.024, 2)
    badge(a, chrome, [0.0, 1.487, -1.362], -X, Y, 0.173, 0.039, 0.016, 0.018, 2)
    pressed_bumper(a, 1.409, 0.989, -1.432, 0.18)
    for i in [-1, 1]:
        for z in [1.435, -1.434]:
            stud(
                a,
                gunlight,
                [i * 0.388, 1.011, z + np.sign(z) * 0.067],
                Z * np.sign(z),
                0.021,
                0.008,
                8,
            )
    stepside(a)
    cabin(a, k, 0.567, 0.461, -0.631, -0.427, 0.16, 0.253, 1.595, 2.01, -0.109, 0.047)
    arches(a, d)
    tube(a, lilac, [(-0.513, 1.607, -0.595), (0.513, 1.607, -0.595)], 0.023, 8)
    for i in [-1, 1]:
        pipe(a, (i * 0.363, 1.01, 1.376), 0.052)
    return finished(a)


PIVOT = (0.0, 0.466, -1.035)
LIFT = 0.735


def popup():
    a = Assembly("Pop-ups")
    # Both pods rotate about a cross shaft behind the reflectors.
    b = rot_x(-0.427)
    for i in [-1, 1]:
        # A painted lid matches the slope of the bonnet in both directions.
        # The leading edge sits over the whole lens with the bucket down.
        u, z = np.meshgrid(np.linspace(-1, 1, 5), [-.245, -.198, -.085, .027])
        x = i * .391 + .116 * u
        y = .447 * z - i * .0057 * u + .0018 * (1 - u**2)
        cover = np.stack([x,y,z], axis=-1)
        skin(a, clementine, cover, True)
        rim = edge(cover)
        bottom = rim - .015 * Y
        skin(a, clementine, [rim, bottom])
        fan(a, ink, bottom, bottom.mean(axis=0), -b[1])
        c = np.array([i * .391, 0., 0.])
        # Return the front seal under the lid. Its step blocks the glint
        # of glass through the seam as the camera passes over the nose.
        front = bottom[:cover.shape[1]]
        seal = front + .018 * Z - .033 * Y
        seat = c + (u[0] * .109)[:,None] * X - .235*b[2] - .015*b[1]
        skin(a, ink, [front,seal,seat])
        # A curved shroud stays behind the lower lip for the whole sweep.
        # Carry its sides all the way back to the pivot so that a raised
        # light still has a housing when viewed through the recess.
        profile = [(0., -.008), (-.238, -.008), (-.235, -.022),
                   (-.235, -.12)]
        profile += [(-.264 * cos(t), -.264 * sin(t))
                    for t in np.linspace(.498, .959, 6)]
        profile += [(-.04, -.082), (.004, -.026), profile[0]]
        shell = np.array([[c + dz*b[2] + dy*b[1] + x*X for x in (-.11, .11)]
                          for dz, dy in profile])
        skin(a, rim_black, shell)
        for side, sign in ((shell[:,0], -1), (shell[:,1], 1)):
            fan(a, ink, side, c + sign*.11*X - .15*b[2] - .078*b[1], sign*X)
        badge(
            a,
            chrome,
            c - b[2] * 0.235 - b[1] * 0.072,
            -X,
            b[1],
            0.209,
            0.094,
            0.012,
            0.008,
        )
        badge(
            a,
            clear,
            c - b[2] * 0.244 - b[1] * 0.072,
            -X,
            b[1],
            0.191,
            0.078,
            0.01,
            0.006,
        )
    return a


def tango():
    k = 4
    m = clementine
    d = DESIGNS[k]
    g = gauge(k)
    from wedge import locker, scissor, quarterlights, access, press_top

    a = Mechanism("Tangerine")
    front = -1.477
    back = 1.46
    # Longitudinal crease stations. A slight tooth to the lower front spoiler.
    stations = [(front, 0.454, 0.255), (-1.438, 0.496, 0.279)]
    for s, w in [
        (-1.38, 0.519),
        (-1.298, 0.548),
        (-1.197, 0.57),
        (-1.023, 0.599),
        (-0.879, 0.61),
        (-0.78, 0.612),
        (-0.66, 0.615),
        (-0.525, 0.609),
    ]:
        stations.append((s, w, float(g.heights(0.0, s))))
    stations.extend(
        [
            (-0.369, 0.607, 0.631),
            (-0.113, 0.598, 0.64),
            (0.196, 0.597, 0.655),
            (0.448, 0.596, 0.67),
            (0.698, 0.606, 0.703),
            (0.944, 0.63, 0.717),
            (1.028, 0.621, 0.717),
            (1.174, 0.613, 0.691),
            (1.355, 0.596, 0.666),
            (1.416, 0.576, 0.651),
            (back, 0.516, 0.612),
        ]
    )
    z0, w0, h0 = np.array(stations).T
    H = PchipInterpolator(z0, h0)
    W = PchipInterpolator(z0, w0)
    axles = [
        (s, d.radius(j), d.radius(j) + d.up + 0.040) for j, s in [(0, d.f), (2, d.b)]
    ]
    arches_z = [
        s + float(sin(t)) * a
        for s, r, a in axles
        for t in np.linspace(-pi / 2, pi / 2, 15)
    ]
    zs = sorted(
        set(
            z0.tolist()
            + [-1.317, -0.996, -0.329, 0.536]
            + arches_z
            + [s + side * (a + 0.022) for s, r, a in axles for side in (-1, 1)]
        )
    )
    rows = []
    for z in zs:
        w = float(W(z))
        h = float(H(z))
        s, radius, arch = min(axles, key=lambda axle: abs(z - axle[0]))
        offset = abs(z - s)
        lo = (
            0.114 + 0.173 * float(saturation((z - 1.237) / 0.221))
            if offset > arch + 0.0004
            else radius + sqrt(max(0.0, arch**2 - offset**2))
        )
        h = max(h, lo + 0.053)
        flare = 1.0 - saturation((offset - arch) / 0.113)
        w1 = w + 0.035 * flare - 0.079 * saturation((z - 1.247) / 0.203)
        q = [
            (w1 - 0.065, lo + 0.011),
            (w1 - 0.021, lo),
            (w1 + 0.011, lo + 0.017),
            (w1 + 0.009, lo + 0.035),
            (w1 - 0.002, lo + 0.043),
            (w - 0.004, h - 0.054),
            (w - 0.021, h - 0.031),
            (min(w - 0.056, 0.513), h - 0.013),
            (0.268, h - 0.001),
            (0.0, h),
        ]
        rows.append([(x, y, z) for x, y in q] + [(-x, y, z) for x, y in q[-2::-1]])
    p = np.asarray(rows)
    # Each pop-up bucket has a real opening. Hold a perimeter clear through
    # the complete arc of the leading edge, then add a recessed dark pocket.
    start = zs.index(-1.317)
    end = zs.index(-0.996)
    q = p[start : end + 1]
    q[:, 7, 0] = 0.514
    q[:, -8, 0] = -0.514
    mask = np.ones((len(p) - 1, p.shape[1] - 1), bool)
    mask[start:end, [7, -8]] = False
    locker(a, p, zs, mask)
    scissor(a, p, zs, mask)
    access(a, p, zs, mask)
    a.grid(m, p, cells=mask, crease=np.deg2rad(86.0))
    for s in [-1, 1]:
        a.box(ink, (s * 0.391, 0.188, -1.161), (0.249, 0.014, 0.325))
        # A short return closes the dark gap aft of the lamp hinge.
        aft = q[-1, 7:9].copy()
        aft[:, 0] *= s
        a.grid(m, [aft, aft - [0, 0.006, 0.004]], flip=s > 0)
        # A painted apron under the piston door fills the leading edge
        # of the cutout. Its recessed lip clears the lens throughout the arc.
        leading = q[0, 7:9].copy()
        leading[:, 0] *= s
        ledge = leading + [0.0, 0.009, 0.028]
        lip = ledge + [0.0, -0.035, 0.002]
        a.grid(m, [leading, ledge, lip], flip=s < 0)
        for x in [0.268, 0.514]:
            edge = q[:, 7 if x > 0.4 else 8].copy()
            edge[:, 0] *= s
            low = edge.copy()
            low[:, 1] = 0.188
            a.grid(ink, [edge, low], flip=(x > 0.4) == (s > 0))
        for i in [0, -1]:
            edge = q[i, 7:9].copy()
            edge[:, 0] *= s
            low = edge.copy()
            low[:, 1] = 0.188
            a.grid(ink, [edge, low], flip=(i == 0) == (s < 0))
    for i, s in [(0, -Z), (-1, Z)]:
        fan(a, m, p[i, :: int(s[2])], [0.0, 0.458 if i == -1 else 0.243, p[i, 0, 2]], s)
    # Continuous flat underfloor between the wheel wells.
    block(a, ink, (0.0, 0.146, -0.003), (0.594, 0.078, 2.505))
    for sign0 in [-1, 1]:
        for s, radius, arch in axles:
            lip = p[np.abs(p[:,0,2]-s) <= arch+.0001, 0 if sign0 > 0 else -1]
            wheelhouse(a,d,sign0,s,lip,.14,depth=.272,top=d.top+.028)
    # Low moulded aerodynamic floor with two fences either side of the keel.
    for front, rear, height in [(-1.392, -.981, .131), (-.401, .627, .131), (1.305, 1.423, .196)]:
        # Tuck the flange into the turned edge at both ends. A constant
        # width would emerge through the body as it narrows at the nose.
        sections = []
        for z, low, high in ((front, .116, height), (rear, .117, height + .009)):
            lip = np.interp(z, p[:, 0, 2], p[:, 0, 0])
            sections.append((z, lip + .027, low, high))
        chassis.pan(a, sections)
    chassis.backbone(a,d,.107,.301,rivets=.032)
    chassis.flutes(a,.107,.141,1.297,.123, count=3, step=.065)
    chassis.sump(a,[0,.104,.671],.373,.455,.027, fins=6)
    # Low radiator duct behind the chin, picked up by the crossmember.
    # The fences under the engine climb towards the four exhaust tips.
    chassis.shield(a,.092,-1.334,-.792,.286,vents=4)
    chassis.sump(a,[0,.109,1.172],.506,.244,.017,iron)
    for x in (-.208,-.113,0.,.113,.208):
        a.box(gunlight,[x,.120,1.202],[.014,.054,.277],rot_x(-.192))
    for s in [-1, 1]:
        # The front spring lands under the arch liner. The taller rear arch
        # carries a shelf off the inner wheelhouse at the same pickup height.
        a.box(base, (s * d.pin_x(), d.top + 0.009, d.f), (0.072, 0.018, 0.076))
        a.box(base, (s * 0.321, d.top + 0.009, d.b), (0.088, 0.018, 0.076))
    # A shallow, wraparound greenhouse. Narrow black seals around the glass.
    low = 0.639
    l = np.array([-0.489, low, -0.562])
    r = l.copy()
    r[0] *= -1.0
    lt = np.array([-0.357, 0.872, 0.108])
    rt = lt.copy()
    rt[0] *= -1.0
    window(a, [r, l, lt, rt], m, frame=0.033, r=0.033, bow=0.022)
    press_top(a)
    u = np.linspace(-1.0, 1.0, 9)
    scuttle = np.c_[0.489 * u, np.full_like(u, 0.627), -0.562 - 0.023 * (1.0 - u * u)]
    tube(a, m, scuttle, 0.033, 7)
    for corner in [scuttle[0], scuttle[-1]]:
        a.ball(m, corner, (0.034, 0.034, 0.034), 8, 5)
    # Turn the windscreen rail down onto the nose and back into the dash.
    skin(a, m, [scuttle - 0.062 * Y - 0.009 * Z, scuttle, scuttle - 0.086 * Y + 0.062 * Z], True)
    dash(a, k, 0.49, -0.41, 0.558, 0.622, 0.388)
    for s in [-1, 1]:
        a0 = np.array([s * 0.489, low, -0.562])
        a1 = np.array([s * 0.357, 0.872, 0.108])
        b0 = np.array([s * 0.496, 0.627, 0.444])
        b1 = np.array([s * 0.361, 0.866, 0.558])
        t0 = np.array([s * 0.507, 0.717, 0.928])
        t1 = np.array([s * 0.487, 0.801, 0.926])

        quarterlights(a, s, a0, a1, b0, b1, t0, t1)
        # Recessed sidelights share the upper rail of each brake duct
        # with an amber direction indicator.
        c = np.array([s * .335, .232, -1.477])
        badge(a, rim_black, c, -X, Y, .165, .029, .008, .007)
        badge(a, clear, c - Z*.008 - X*s*.026, -X, Y, .096, .015, .005, .004)
        badge(a, amber, c - Z*.008 + X*s*.052, -X, Y, .05, .017, .005, .005)
    # Spoiler supports bridge the working engine cover.
    for s in [-1, 1]:
        block(
            a, m, (s * 0.403, 0.81, 1.222), (0.072, 0.328, 0.141), 0.024, rot_x(0.635)
        )
    press_top(a, wing=True)
    # Rear diffuser, recessed outlets and a contrasting ridge at bumper height.
    # Keep the trailing edge aligned with the bumper. The tyre reaches
    # z=1.295 when the chassis pitches and rolls on landing.
    a.box(base, (0.0, 0.165, 1.251), (0.59, 0.072, 0.146))
    block(a, base, (0.0, 0.274, 1.38), (0.857, 0.137, 0.141), 0.029)
    block(a, m, (0.0, 0.343, 1.427), (1.019, 0.089, 0.111), 0.038)
    for x in [-0.123, -0.042, 0.042, 0.123]:
        a.box(gun, (x, 0.209, 1.367), (0.012, 0.077, 0.134))
    badge(a, ink, (0.0, 0.47, 1.454), X, Y, 1.038, 0.226, 0.025, 0.014)
    for s in [-1, 1]:
        for i in range(3):
            badge(
                a,
                scarlet if i < 2 else amber,
                (s * (0.276 + i * 0.09), 0.47, 1.467),
                X,
                Y,
                0.083,
                0.162,
                0.012,
                0.007,
            )
        for dx in [0.244, 0.349]:
            pipe(a, (s * dx, 0.218, 1.466), 0.051)
    for i in range(3):
        a.box(gunlight, (0.0, 0.452 + i * 0.038, 1.471), (0.434, 0.009, 0.007))
    front_z = -1.479
    for i in [-1, 0, 1]:
        badge(
            a,
            ink,
            (i * 0.335, 0.185, front_z),
            -X,
            Y,
            0.166 if i else 0.438,
            0.082,
            0.012,
            0.008,
        )
        for y in (.173,.196):
            a.box(gun, [i*.335,y,front_z-.009], [.149 if i else .423,.006,.004])
    block(a, m, (0.0, 0.113, -1.376), (0.989, 0.052, 0.224), 0.02)
    return finished(a)
