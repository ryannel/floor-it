"""Orbit. Deep drawn tin, lithographed stars and a clear lift-up observatory."""

from rival_press import *

# Lateral and vertical radii measured against the rocket's centreline.
STATIONS = np.array(
    [
        [-1.132, 0.397, 0.191, 0.193],
        [-1.064, 0.408, 0.223, 0.223],
        [-0.873, 0.438, 0.294, 0.282],
        [-0.677, 0.473, 0.334, 0.322],
        [-0.49, 0.494, 0.369, 0.352],
        [-0.338, 0.505, 0.393, 0.372],
        [-0.106, 0.536, 0.43, 0.392],
        [0.17, 0.54, 0.445, 0.397],
        [0.469, 0.531, 0.426, 0.386],
        [0.699, 0.51, 0.405, 0.363],
        [0.887, 0.495, 0.39, 0.336],
        [1.121, 0.496, 0.372, 0.295],
        [1.187, 0.499, 0.36, 0.282],
        [1.224, 0.502, 0.338, 0.252],
    ]
)
SHAPE = PchipInterpolator(STATIONS[:, 0], STATIONS[:, 1:], axis=0)


def point(z, t, h=0.0):
    y, w, r = SHAPE(z)
    # The outer edge of the steered tyre sweeps back past the side flash.
    # Roll the chine in beneath the canopy so its brass follows the body.
    waist = .044 * np.exp(-((z+.282)/.161)**2) * sin(t)**8
    return np.array([(w + h - waist) * sin(t), y + (r + h) * cos(t), z])


def fuselage(a):
    front = -0.333
    aft = 0.627
    points = []
    rim = []
    stations = np.r_[
        np.linspace(-1.132, front, 10, endpoint=False),
        (front + aft) / 2 - 0.5 * (aft - front) * np.cos(np.linspace(0, pi, 21)),
        np.linspace(aft, 1.224, 9)[1:],
    ]
    for z in stations:
        y, w, r = SHAPE(z)
        half = 0.296 * np.sqrt(
            max(0.0, 1.0 - ((z - (front + aft) / 2) / ((aft - front) / 2)) ** 2)
        )
        alpha = np.arcsin(half / w)
        p = np.array([point(z, t) for t in np.linspace(alpha, tau - alpha, 31)])
        points.append(p)
        if front - 1e-5 <= z <= aft + 1e-5:
            rim.append(p[0])
    skin(a, midnight, np.array(points), True)
    fan(a, midnight, points[0], [0, 0.397, -1.132], -Z)
    fan(a, midnight, points[-1][::-1], [0, 0.502, 1.224], Z)
    q = np.vstack((rim, np.array(rim[-2:0:-1]) * [-1, 1, 1], rim[0]))
    ring = q[::-1]
    # The opening is part of the body topology. The return and the
    # skylight use the same set of lip stations.
    # The coaming rolls into a tapered, padded cockpit.  On the port
    # side +Z across the row and -Y down the wall give the inward +X.
    def inset(width, length):
        p = ring.copy()
        p[:, 0] *= width
        p[:, 2] = 0.147 + (p[:, 2] - 0.147) * length
        return p

    lip = inset(0.953, 0.968) - 0.026 * Y
    foot = inset(0.86, 0.90)
    foot[:, 1] = 0.434
    low = inset(0.775, 0.875)
    low[:, 1] = 0.403
    skin(a, gun, [ring, lip])
    skin(a, leather, [lip, foot, low])
    fan(a, base, low, [0, 0.403, 0.147], Y)
    tube(a, caramel, lip - 0.013 * Y, 0.006, 4)
    tube(a, chrome, ring + Y * 0.006, 0.022, 6)
    tube(a, rim_black, ring + Y * 0.021, 0.011, 4)
    lid = a.leaf("bubble", "Bubble canopy", [0, 0.918, 0.63], X, np.deg2rad(64))
    tube(lid, gunlight, ring + Y * 0.043, 0.012, 5)
    layers = []
    for t in np.linspace(0.0, pi / 2, 10, endpoint=False):
        p = ring.copy()
        p[:, 0] *= cos(t)
        p[:, 2] = 0.152 + (p[:, 2] - 0.152) * cos(t)
        p[:, 1] = (ring[:, 1] + 0.045) * (1.0 - sin(t)) + 1.214 * sin(t)
        layers.append(p)
    lid.grid(pane, layers)
    fan(lid, pane, layers[-1], [0.0, 1.214, 0.152], Y)
    for s in (-1, 1):
        inset_hinge(a, lid, s * 0.032, Y * 0.012 - Z * 0.011, -Y * 0.017 - Z * 0.008, radius=0.002, half=0.004)
    return ring


def stripes(a):
    for s in (-1, 1):
        # Tapered pinstripe down the chine and matching rays over the bonnet.
        skin(
            a,
            porcelain,
            [
                [point(z, s * theta, 0.0045) for theta in (0.136, 0.34)]
                for z in np.linspace(-1.132, -0.362, 16)
            ],
            s > 0,
        )
        skin(
            a,
            brass,
            [
                [point(z, s * theta, 0.0048) for theta in (1.58, 1.741)]
                for z in np.linspace(-1.132, 1.206, 35)
            ],
            s > 0,
        )
        skin(
            a,
            porcelain,
            [
                [point(z, s * theta, 0.007) for theta in (1.621, 1.709)]
                for z in np.linspace(-1.132, 1.206, 35)
            ],
            s > 0,
        )
        for z, theta, r in [
            (-0.674, 0.967, 0.088),
            (-0.414, 1.034, 0.095),
            (-0.152, 1.133, 0.096),
            (0.11, 1.174, 0.088),
        ]:
            # Star with its tips sampled on the curved die. The inner ring
            # holds the centre away from the enamel around tight corners.
            def star(g):
                p = []
                for i in range(10):
                    radius = (r if i % 2 == 0 else r * 0.434) * g
                    p.append(
                        point(
                            z + radius * sin(i * tau / 10),
                            s * (theta - radius * cos(i * tau / 10) / SHAPE(z)[2]),
                            0.006,
                        )
                    )
                if s < 0:
                    p.reverse()
                return np.vstack((p, p[0]))

            inner, outer = star(0.57), star(1.0)
            a.grid(porcelain, [outer, inner])
            fan(
                a, porcelain, inner, point(z, s * theta, 0.006), unit([s, 0.52, -0.126])
            )


def fin(a, s):
    # Convex sections bent outward with the flare of the side fins.
    q = []
    peaks = []
    for u in np.linspace(0, 1, 14):
        top = np.array(
            [
                s * (0.337 + 0.059 * u),
                0.732 + 0.637 * (1 - (1 - u) ** 2.71),
                0.218 + 1.201 * u,
            ]
        )
        foot = np.array(
            [s * (0.357 - 0.092 * u), 0.611 + 0.033 * sin(pi * u), 0.261 + 0.877 * u]
        )
        t = 0.079 * (1.0 + u * 0.13)
        profile = []
        for x, y in [
            (-0.41, 0.0),
            (-1, 0.201),
            (-0.386, 0.846),
            (-0.19, 0.998),
            (0.19, 0.998),
            (0.386, 0.846),
            (1.0, 0.201),
            (0.41, 0.0),
            (-0.41, 0.0),
        ]:
            profile.append(top * y + foot * (1 - y) + s * X * x * t)
        q.append(profile)
        peaks.append(top)
    q = np.array(q)
    skin(a, rouge, q, s > 0)
    for j in [0, -1]:
        normal = Z if j else -Z
        v = q[j, :: 1 if (s == 1) == (j == 0) else -1]
        fan(a, rouge, v, v[:-1].mean(axis=0), normal)
    tube(a, chrome, peaks, 0.023, 7)
    button(a, polished, peaks[-1], Z, 0.023, 0.024, 7)
    tube(a, brass, q[:, -3], 0.009, 5)


def orbit(model):
    a = die(model)
    fuselage(a)
    from dataclasses import replace

    subframe(a, replace(model, exhaust=()))
    # A shallow keel follows the changing section of the rocket. The
    # inspection hatch and cooling slots sit between the axle fairings.
    keel=[]
    for z in np.linspace(-.786,1.077,19):
        w=.294-.117*((z-.19)/1.02)**2
        keel.append([point(z,t,offset) for t,offset in
                     [(pi+w,.0),(pi+.85*w,.014),(pi,.017),
                      (pi-.85*w,.014),(pi-w,.0)]])
    skin(a,gun,keel)
    chassis.sump(a,[0,.135,.041],.185,.477,.026,iron,fins=5)
    for z,h in ((-.454,.131),(.493,.131)):
        chassis.bolt(a,0,h,z,.037,.571)
    for s in (-1,1):
        p=[point(z,pi-s*.486,.003) for z in np.linspace(.339,1.024,14)]
        tube(a,brass,p,.014,5)
    block(a, midnight, (0, 0.293, 0.204), (0.592, 0.208, 1.816), 0.076)
    for z in [model.d.f, model.d.b]:
        for s in (-1, 1):
            turn(
                a,
                rouge,
                [s * 0.317, 0.362, z],
                [(-0.037, 0.164), (0.0, 0.154), (0.052, 0.126)],
                X * s,
                13,
            )
    for s in (-1, 1):
        turn(
            a,
            rouge,
            [s * 0.365, 0.372, model.d.b],
            [(0.0, 0.118), (0.094, 0.108), (0.132, 0.072)],
            s * X,
            11,
        )
        turn(
            a,
            brass,
            [s * 0.412, 0.372, model.d.b],
            [(0.0, 0.132), (0.021, 0.116)],
            s * X,
            11,
        )
    stripes(a)
    gauges(a, model, 0.404, 0.119, -0.017)
    seat(a, [0, 0.478, 0.300], 0.362, 0.453, 0.322, leather, caramel)
    pedals(a, model, 0.403, -0.155, 0.84)
    for s in (-1, 1):
        a.box(iron, [s * 0.12, 0.418, 0.139], [0.026, 0.038, 0.329])
    # Spun nose cone and lamps mounted into the nickel ring.
    p = np.array([0, 0.397, -1.117])
    turn(
        a,
        chrome,
        p,
        [(-0.018, 0.203), (0.024, 0.199), (0.273, 0.079), (0.361, 0.021), (0.382, 0)],
        -Z,
        26,
    )
    turn(
        a,
        gold,
        p,
        [(-0.007, 0.205), (0.004, 0.213), (0.022, 0.207), (0.03, 0.194)],
        -Z,
        26,
    )
    for s in (-1, 1):
        c = np.array([s * model.head[0], *model.head[1:]])
        turn(a, midnight, c, [(-0.161, 0.058), (-0.031, 0.057), (0, 0.045)], -Z, 11)
        lamp(a, c, -Z, 0.044, n=9)
        fin(a, s)
        hot = np.array([s * 0.176, 0.527, 1.495])
        turn(
            a,
            chrome,
            hot,
            [
                (-0.333, 0.146),
                (-0.263, 0.172),
                (-0.208, 0.166),
                (-0.049, 0.145),
                (-0.012, 0.143),
                (0, 0.131),
                (-0.007, 0.119),
            ],
            Z,
            18,
        )
        turn(a, gun, hot, [(-0.009, 0.12), (-0.159, 0.105), (-0.187, 0)], Z, 16)
        turn(
            a,
            brass,
            hot,
            [(-0.303, 0.166), (-0.291, 0.182), (-0.263, 0.178), (-0.246, 0.17)],
            Z,
            16,
        )
        bulb = np.array([s * model.stop[0], *model.stop[1:]])
        turn(a, brass, bulb, [(-0.284, 0.018), (-0.089, 0.061), (-0.023, 0.074)], Z, 11)
        lamp(a, bulb, Z, 0.066, scarlet, 11)
        a.bar(gunlight, [s * 0.156, 0.804, 1.085], [s * 0.143, 0.652, 1.085], 0.035, 7)
    return a
