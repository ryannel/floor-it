"""The course is built from stationery, paper and the things in a toy chest."""

from math import ceil
from house import *
import roadway as surface
from roadway import Course, Coating, lays
from track_stock import ruler
from paths import WAYS, belt, MOON, RAIL, TOWN, TV, SNOOZE, REWIND
from thrum_pipeline.asset.fabrication.sweep import ribbon

teal = sw("Felt pen", 0x14487C, 0.54)
pale_blue = sw("Tape ends", 0x27A5ED, 0.78)
pen = sw("Magic marker", 0x16131E, 0.87)
glue = sw("Glue", 0xFFCF96, 0.6)
note = sw("Lemon post-it", 0xFFDB51, 0.76, light=0.21)
celery = sw("Glow sticker", 0xC6EB61, 0.49, light=0.48)
bulb = sw("Light", 0xFFAB41, 0.29, 0.04, light=0.94)
chesnut = sw("Leather", 0x85481E, 0.71)
amber = sw("Boost pad", 0xFF6812, 0.29, 0.12, light=0.25)
foam = sw("Band", 0xFFF9F4, 0.38, 0.07, light=0.19)
wood = oak(7, 1)


def cut(a, m, c, p, x=X, y=Y):
    p = np.asarray(p)
    points = np.array(c) + p[:, :1] * x + p[:, 1:2] * y
    # convex polygon supplied in either winding
    normal = unit(np.cross(x, y))
    f = np.array([[0, i, i + 1] for i in range(1, len(p) - 1)])
    if np.cross(points[1] - points[0], points[2] - points[0]) @ normal < 0:
        f = f[:, ::-1]
    a.mesh(m, points, np.tile(normal, (len(p), 1)), p, f)


def chevron(a, m, c, x, y):
    # Rightward arrow, two overlapping brush strokes.
    for sign in (-1, 1):
        cut(
            a,
            m,
            c,
            [
                (-0.5, 0.48 * sign),
                (-0.135, 0.48 * sign),
                (0.488, 0.0),
                (0.094, -0.01 * sign),
            ],
            x,
            y,
        )


def hazard_sign(a, bend, sz, colour, letter, tilt=0.0):
    block(a, Y * sz * 0.5, sz, 0.0, colour, letter)
    b = rot_x(-0.114) @ rot_z(tilt)
    c = np.array([0.0, sz * 1.448, 0.0])
    x, y, z = b
    a.box(note, c, (sz * 1.11, sz * 1.012, 0.051), b)
    chevron(a, pen, c + z * 0.032, x * sz * 0.737 * bend, y * sz * 0.821 * bend)
    a.box(glue, (0.0, sz * 0.971, 0.462 * sz), (0.587, 0.241, 0.124))
    for sign in (1, -1):
        a.bar(
            chesnut,
            X * 0.385 * sz * sign + Y * 0.706 * sz,
            X * 0.385 * sz * sign + Y * 1.63 * sz - Z * 0.148,
            0.065,
            7,
        )


def placard(direct):
    """Notebook paper on a folded cereal carton, hinged at floor level."""
    from markers import doodle
    a = Assembly("Folding turn card")
    edge = kraft()
    a.box(edge, (0.,1.515,0.), (1.548,3.019,.063))
    a.box(tape, (0.,.236,.047), (1.778,.471,.019))
    b = rot_z(-.074*direct)
    c = Y*3.301
    a.box(edge,c,(3.586,3.372,.062),b)
    # The glued strip holds, the bottom two corners have curled away.
    u,v = np.meshgrid(np.linspace(0,1,11), np.linspace(0,1,13))
    z = .057+.034*np.sin(3.2*v)+(.209+.144*(u-.5)*direct)*v**6
    p = np.stack(((u-.5)*3.544,(.5-v)*3.413,z),axis=-1)
    a.grid(doodle(), c+p@b, np.stack((u if direct>0 else 1.-u,v),axis=-1),flip=True)
    for k in (-1,1):
        a.box(tape,c+(k*1.193*X+1.566*Y+.108*Z)@b,(.864,.306,.032),rot_z(.163*k)@b)
    save(a, "moving", "foldright" if direct > 0 else "foldleft")


def hinge(a):
    a.box(kraft(), (0.0, 0.038, 0.477), (1.82, 0.045, 1.025))
    for i in (-1,1):
        a.box(tape, (0.77*i, 0.079, 0.637), (1.62, 0.035, 0.58), rot_y(0.13*i))


def turn_signs(a, w):
    cards = []
    used = -60.0
    letters = ("ZIP", "GO!", "ABC", "WOW", "RUN", "POP", "ACE", "ZAP", "FUN", "YAY")
    j = 0
    for s in np.arange(16.0, w.length - 11.0, 3.45):
        if (
            abs(w.turn(s)) < 0.021
            or s - used < 58.0
            or w.start - 2.0 < s < w.end + 8.0
            or (
                w.k == 0
                and (
                    MOON[0] - 46.0 < s < MOON[1]
                    or REWIND - 44.0 < s < REWIND + 26.0
                    or SNOOZE[0] - 52.0 < s < SNOOZE[0] + 31.0
                    or TV - 78.0 < s < TV - 21.0
                    or abs(s - RAIL) < 15.0
                    or TOWN[0] < s < TOWN[1]
                )
            )
            or any(abs(s - l.lip) < 12.0 for l in w.jumps)
        ):
            continue
        direct = sign(w.turn(s))
        used = s
        for i in range(2 if w.k == 0 else 3):
            t = s + (5.82 if w.k == 0 else 3.82) * i
            b = w.frame(s - 2.0) if abs(w.turn(s)) < 0.04 else w.frame(t - 5.0)
            point = w.point(t, -direct * (9.82 + i * 0.119))
            if w.k == 0:
                # The two eyes see the same card from different sides of the
                # tape. Face the approach, including the previous bend, not
                # the tangent at the hinge. Stagger the pair past the crest.
                if j == 0:
                    t += 6.7 + 1.4 * i
                    point = w.point(t, -direct * 9.94)
                near = w.point(t - 13.0) - point
                far = w.point(t - 32.0) - point
                normal = unit(near * 0.075 + far * 0.031)
                q = rot_y(np.arctan2(normal[0], normal[2]))
                # Even from a wide approach, retain four fifths of the
                # arrow width in projection. Check both split-screen lines.
                for back in (13., 20., 26., 32.):
                    for lane in (-4., 0., 4.):
                        sight = w.point(t - back, lane) - point
                        sight[1] = 0.
                        if unit(sight) @ q[2] < .8:
                            raise ValueError(f"Edge-on turn card at {t} from {back} in lane {lane}")
                yaw = float(np.arctan2(q[2,0], q[2,2]))
                part(a, hinge, point, q)
                cards.append([point[0], point[2], yaw, direct, t])
                continue
            part(
                a,
                hazard_sign,
                point,
                rot_y(0.234 * direct) @ b,
                direct,
                3.142,
                (i + 2 * j) % 5,
                letters[j % len(letters)][i if direct > 0 else 2 - i],
                0.066 * (i - 1),
            )
        j += 1
    if w.k == 0:
        assert 0 < len(cards) <= 40
        for direct in (-1,1):
            placard(direct)
        lines = ["// Turn-card hinges from tools/play.py in bedroom metres.",
                 f"pub const FOLDS: [[f32; 5]; {len(cards)}] = ["]
        for c in cards:
            lines.append("    ["+", ".join(f"{float(x):.6f}" for x in c)+"],")
        (HOME / "src/rules/folds.rs").write_text("\n".join(lines)+"\n];\n")


def strip(a, w, start, end, x, width, m, height=0.037, step=1.65):
    hills = surface.in_hills(w, (start + end) * 0.5)
    if hills:
        step = min(step, 0.357)
    v = np.linspace(start, end, max(2, int(ceil((end - start) / step)) + 1))
    low = []
    high = []
    for t in v:
        h = height(t) if callable(height) else height
        for edge, lane in [(low, x - 0.5 * width), (high, x + 0.5 * width)]:
            extra = surface.bumps(w, t, lane) if hills else 0.0
            if w.k == 0 and not callable(height):
                extra += 0.076 * belt(t, *TOWN, 2.0)
            edge.append(w.point(t, lane, h + extra))
    with lays(a, Coating.RAMP if callable(height) else Coating.TAPE):
        ribbon(a, m, v, low, high, metres=(width * 2.7, 4.0))


def street(a, w):
    from kerbs import rails
    if w.k < 3:
        rails(a, w)
    # A strip on the parquet is a few hundredths of the tyre radius.
    # The wheel sweep uses these triangles too. A thick decal turns
    # the seam into an unintended bump stop at launch.
    paper = 0.008 if w.k == 0 else 0.037
    if w.k == 0:
        from markers import strips
        strips(a,w)
    for side in (-1, 1):
        for i, s in enumerate(np.arange(1.0, w.length, 5.6)):
            # Short torn pieces of tape mark both sides, through both forks.
            # Keep the turns legible without enclosing the car in a road.
            # Pairs of isolated tiles mark a crossing on the open floor.
            open_floor = w.k < 3 and not (w.start-6 < s < w.end+4 or w.k==0 and MOON[0]-6<s<MOON[1]+4)
            if w.k != 0 and (not open_floor or i%3!=2):
                span=2.28 if open_floor else 4.16
                strip(a, w, s, s + span, side * 7.52, 0.524, tape if i % 3 else pale_blue, paper)
            if (
                w.start + 4.0 < s < w.end - 5.0
                or w.k == 0
                and MOON[0] + 3.0 < s < MOON[1] - 5.0
            ):
                strip(a, w, s, s + 3.75, side * 0.334, 0.512, tape, 0.012 if w.k==0 else 0.052)
    for i, s in enumerate(np.arange(2.0, w.length, 11.3)):
        if w.k == 0 and (MOON[0] - 6.0 < s < MOON[1] + 4.0 or abs(s - RAIL) < 4.0):
            continue
        if not w.start - 10.0 < s < w.end + 10.0 and not any(
            l.foot() - 3.0 < s < l.lip + 4.0 for l in w.jumps
        ):
            if w.k<3:
                if i%2==0 and (w.k!=0 or (s > 6 and not TOWN[0]<s<TOWN[1])):
                    if w.k == 0:
                        from markers import arrow
                        arrow(a,w,s,i)
                    else:
                        t=w.frame(s)
                        chevron(a,pale_blue,w.point(s,0.,.044),-t[2]*1.18,-t[0]*2.33)
            else:
                strip(a, w, s, s + 2.67, 0.02, 0.823, tape, 0.032)
    # A staggered grid with paper squares.
    checks = 18 if w.k == 0 else 10
    for i in range(-checks, checks):
        for k in range(3):
            strip(
                a,
                w,
                -1.0 + k * 0.74,
                -0.26 + k * 0.74,
                0.74 * i + 0.37,
                0.744,
                pen if (k + i) % 2 else pale,
                0.009 if w.k==0 else 0.057,
            )
    for j in w.jumps:
        if w.k != 4:
            jump(a, w, j)
    turn_signs(a, w)
    if w.k != 2:
        bridge(a, w, -1 if w.k == 0 else 1)


def jump(a, w, j):
    from storybooks import book as comic
    # Bent cardboard over book covers, hand-taped on both ends.
    orange_tray = w.k == 0 and abs(j.lip - TV) < 0.05
    if w.k == 0 and not orange_tray:
        from box_ramp import ramp
        return ramp(a, w, j)
    orange = sw("Tangerine orange", 0xFF5711, 0.353, 0.086, 0.07)
    top = orange if orange_tray else kraft()
    edge = sw("Orange edge", 0xED3104, 0.32, 0.11) if orange_tray else kraft(0.36)
    n = 21
    s = np.linspace(j.foot(), j.lip, n)
    h = j.h * ((s - j.foot()) / j.ramp) ** 1.39
    for face, m in [(0.0, top), (-0.269, edge if orange_tray else kraft(0.23))]:
        l = [w.point(t, j.x - j.width * 0.5, y + face + 0.021) for t, y in zip(s, h)]
        r = [w.point(t, j.x + j.width * 0.5, y + face + 0.021) for t, y in zip(s, h)]
        with lays(a, Coating.RAMP):
            ribbon(a, m, s, l, r, metres=(5.0, 5.0), reverse=face < 0)
    for k in (-1, 1):
        x = j.x + k * j.width * 0.5
        l = [w.point(t, x, y + 0.026) for t, y in zip(s, h)]
        ribbon(a, edge, s, l, np.array(l) - Y * 0.3, reverse=k < 0)
        a.hose(top, l, 0.065, 6)
        if orange_tray:
            a.hose(edge, np.array(l) + Y * 0.065, 0.087, 6)
        for t in (j.foot(), j.lip - 1.6):

            def high(q):
                return 0.049 + j.h * max(0, (q - j.foot()) / j.ramp) ** 1.39

            strip(
                a,
                w,
                t - 0.378,
                t + 1.39,
                x - k * 0.72,
                0.772,
                pen if orange_tray else tape,
                high,
                0.44,
            )
    k = j.lip - 1.021
    b = w.frame(k, j.x)
    base = w.point(k, j.x, 0.0)
    for i in range(2):
        height = j.h * 0.338
        if orange_tray:
            pos = base + Y * (i + 0.5) * height
            rounded(
                a,
                base_black := sw("Tape cassette", 0x211C28, 0.48, 0.12),
                pos,
                (j.width - 0.26, height, 2.411),
                0.142,
                b,
                1,
            )
            rounded(
                a,
                paper,
                pos + b[2] * 1.17,
                (j.width * 0.767, height * 0.79, 0.133),
                0.034,
                b,
                1,
            )
            for x in (-1.0, 1.0):
                a.box(
                    base_black,
                    pos + 1.237 * b[2] + 2.071 * x * b[0],
                    (0.476, height * 0.241, 0.038),
                    b,
                )
            continue
        part(
            a,
            comic if w.k == 0 else book,
            base,
            b,
            Y * (i + 0.5) * height,
            (j.width - 0.57, height, 2.13),
            i + 2,
            0.045 * i,
        )
    line(
        a,
        top,
        [
            w.point(j.lip, j.x + u, j.h - 0.096)
            for u in np.linspace(-0.5 * j.width, 0.5 * j.width, 7)
        ],
        0.17,
    )
    for t in (j.lip - 4.1, j.lip - 2.67):
        slope = j.h / j.ramp * 1.39 * ((t - j.foot()) / j.ramp) ** 0.39
        y = j.h * ((t - j.foot()) / j.ramp) ** 1.39
        b = w.frame(t, j.x)
        chevron(
            a,
            foam if orange_tray else orange_pen,
            w.point(t, j.x, y + 0.067),
            (-b[2] + Y * slope) * 1.417,
            -b[0] * 2.97,
        )


def bridge(a, w, side):
    from storybooks import stack as stories
    s = np.linspace(w.start, w.end, 121)
    x = side * 3.94
    l = [w.point(d, x - 3.85) for d in s]
    r = [w.point(d, x + 3.85) for d in s]
    with lays(a, Coating.RULE):
        if w.k == 0:
            ribbon(a, ruler(), s, l, r, (5.8, 8.8))
        else:
            ribbon(a, wood, s, l, r, (8.0, 12.0))
    ribbon(a, wood, s, l, np.array(l) - Y * 0.481, reverse=True)
    ribbon(a, wood, s, r, np.array(r) - Y * 0.481)
    ribbon(
        a,
        kraft(0.1),
        s,
        np.array(l) - Y * 0.48,
        np.array(r) - Y * 0.48,
        (8.0, 12.0),
        reverse=True,
    )
    for i, d in enumerate(np.arange(w.start + 0.36, w.end - 0.36, 0.661)):
        t = [1.431, 0.523, 0.792, 0.524, 0.787, 0.521][i % 6]
        b = w.frame(d, x)
        with lays(a, Coating.RULE):
            a.box(pen, w.point(d, x - 3.63 + t * 0.5, 0.029), (t, 0.021, 0.081), b)
        if i % 12 == 6:
            decal(
                a,
                label(str(i // 6 + 1)),
                w.point(d, x - 1.732, 0.037),
                b[0] * 0.714,
                -b[2] * 1.031,
            )
    for d in np.arange(w.start + 23.0, w.end - 17.0, 23.244):
        b = w.frame(d, x)
        p = w.point(d, x)
        h = p[1] - 0.371
        if h > 0.0:
            with surface.roadway_parts(a, surface.PIER):
                part(a, stories if w.k == 0 else stack, (p[0], 0.0, p[2]), b, 0.0, 0.0, h, 8.94, 9.43, 4, int(d))
    for d in [w.start + 0.88, w.end - 0.88]:
        b = w.frame(d, x)
        with lays(a, Coating.TAPE):
            a.box(tape, w.point(d, x, 0.043), (7.94, 0.035, 1.237), b)


def flagline(a, span, z, h, drop, n, seed=5):
    r = Random(seed)
    q = np.linspace(-0.5, 0.5, n + 1)
    p = X * (q * span)[:, None] + Z * z + Y * (h - drop * (1.0 - 4.0 * q * q))[:, None]
    line(a, chesnut, p, 0.052, 6)
    for i in range(n):
        u, v = p[i], p[i + 1]
        tip = (
            (u + v) * 0.5
            - Y * r.uniform(1.0, 1.45) * (span / n)
            + Z * r.uniform(-0.478, 0.673)
        )
        points = np.array([u * 0.93 + v * 0.07, tip, v * 0.93 + u * 0.07])
        normal = unit(np.cross(points[1] - points[0], points[2] - points[0]))
        m = paintbox[(i + seed) % 7]
        a.mesh(
            m,
            points,
            np.tile(normal, (3, 1)),
            [[0, 0], [0.5, 1.0], [1, 0]],
            [[0, 1, 2]],
        )
        a.mesh(
            m,
            points,
            np.tile(-normal, (3, 1)),
            [[0, 0], [0.5, 1.0], [1, 0]],
            [[2, 1, 0]],
        )


def gate(a):
    for side in [-1, 1]:
        for j in range(3):
            block(
                a,
                np.array([side * 10.0, (j + 0.5) * 3.0, 0.0]),
                3.0,
                0.07 * j,
                2 + j * side,
                "WIN"[2 - j],
            )
        a.bar(wood, [10.0 * side, 6.0, 0.0], [10.0 * side, 14.0, 0.0], 0.17)
    flagline(a, 20.0, 0.0, 13.97, 1.17, 11, 2)
    a.box(kraft(), (0.0, 10.29, 0.0), (20.35, 2.54, 0.21))
    for side in [-1, 1]:
        decal(
            a,
            label("FLOOR IT!", 0x162340, size=512),
            (0.0, 10.27, side * 0.123),
            X * 11.74 * side,
            Y * 2.29,
        )
        for j in range(4):
            for h in range(3):
                a.box(
                    pale if (j + h) % 2 else pen,
                    (side * (6.81 + j * 0.83), 10.29 + (h - 1) * 0.83, 0.0),
                    (0.834, 0.834, 0.226),
                )
