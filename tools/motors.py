"""Six power units, from cleanly separated dry takes to gear-matched loop banks.
Run with the craft environment. Reads original local takes only. No API calls.
"""

import induction
from soundkit import (
    Library,
    cut,
    eq,
    fade,
    mix,
    np,
    time,
    transient,
    unbend,
    unit,
)

KEYS = ("button", "parcel", "comet", "grape", "tango", "frank")
NAMES = (
    "Button",
    "Special Delivery",
    "Red Racer",
    "Grape Stomper",
    "Tangerine",
    "Top Dog",
)
BANDS = ("idle", "low", "mid", "high")
# Target exhaust frequencies are *not* shared across cars. The small
# four fires twice a turn and the truck four times. For the twelve we
# listen next to one of the two six-cylinder banks. Adjacent clips have
# the same crank speed at the same point in Voice::turns.
RATIO = 1.8
TAKES = [
    # clip, idle shaft RPM, pulses per rev, then (in, out, seconds:Hz).
    # Read the repeating pressure cycle, not necessarily the loudest
    # partial. Follow any drift in the original pull with a sample clock.
    (
        "works",
        1250,
        2,
        [
            (0.69, 3.38, [(0.75, 52.3), (2, 53.1), (3.25, 55)]),
            (6.34, 9.78, [(6.4, 65), (7.5, 72), (8.48, 73), (9.71, 80.8)]),
            (11.54, 15.54, [(11.54, 90), (12, 92), (13.66, 93.64), (15.3, 95)]),
            (17.04, 21.14, [(17.1, 194), (18.3, 195.2), (20.3, 196.6)]),
        ],
    ),
    (
        "panel",
        990,
        3,
        [
            (0.35, 3.61, [(1.9, 58)]),
            (5.16, 8.851, [(5.5, 80), (6.22, 82), (7.83, 80), (8.7, 85)]),
            (
                12.07,
                14.986,
                [(12.14, 149), (13, 166), (13.67, 177), (14.41, 202), (14.9, 167)],
            ),
            (
                17.91,
                20.367,
                [(17.91, 271.5), (18.24, 276), (19.7, 277.8), (20.31, 278)],
            ),
        ],
    ),
    (
        "spyder",
        1480,
        3,
        [
            (0.46, 3.46, [(0.64, 109), (2, 107), (3.1, 110)]),
            (
                5.14,
                7.83,
                [
                    (5.14, 113),
                    (5.7, 145),
                    (6, 162),
                    (6.6, 192),
                    (7.19, 223),
                    (7.6, 244),
                ],
            ),
            (
                10.02,
                13.65,
                [(10.06, 167), (10.53, 174), (11, 183.5), (11.77, 193), (12.47, 197)],
            ),
            (15.24, 20.77, [(15.66, 395), (17.96, 393), (19.566, 389), (20.37, 391)]),
        ],
    ),
    (
        "baja",
        877,
        4,
        [
            (0.308, 3.73, [(0.61, 72), (1.2, 69), (2.6, 68), (3.51, 70)]),
            (4.22, 6.51, [(4.26, 90), (4.92, 91), (6.31, 107)]),
            (
                9.13,
                13.87,
                [
                    (9.28, 185),
                    (10.31, 186),
                    (11.74, 183.5),
                    (12.69, 190.6),
                    (13.8, 191),
                ],
            ),
            (16.88, 20.72, [(17, 388), (17.93, 392.1), (18.94, 397.5), (20.53, 398)]),
        ],
    ),
    (
        "wedge",
        1325,
        4,
        [
            (0.48, 3.82, [(1, 60.5), (3, 64)]),
            (5.48, 9.3, [(5.74, 139), (7.47, 138.3), (8.5, 139.5), (9.2, 138.4)]),
            (
                10.82,
                15.64,
                [(10.98, 193.5), (11.69, 194.64), (13.5, 192.64), (15.34, 195)],
            ),
            (
                17.46,
                20.11,
                [(17.6, 483), (18.31, 500), (18.86, 504), (19.46, 511), (20, 520)],
            ),
        ],
    ),
    (
        "coupe",
        1150,
        3,
        [
            (0.267, 3.817, [(1, 64), (3, 65)]),
            (5.64, 9.24, [(5.77, 100), (6.61, 103), (8.9, 104)]),
            (10.09, 14.61, [(10.1, 176.8), (12.1, 178), (13.3, 180), (14.57, 185)]),
            (
                16.71,
                21.55,
                [
                    (17, 388),
                    (17.85, 389),
                    (18.36, 386),
                    (18.76, 382),
                    (19.5, 386),
                    (21.05, 386),
                ],
            ),
        ],
    ),
]


def pull(i, j, firing):
    clip, _, _, regions = TAKES[i]
    a, b, pitch = regions[j]
    return unbend(cut(clip, a, b, low=28), [(s - a, f) for s, f in pitch], firing)


def loaded(i, j):
    _, idle, pulses, _ = TAKES[i]
    firing = idle * pulses / 60 * RATIO**j
    take = unit(pull(i, j, firing))
    # A second perspective picks up the lower orders separately. Two
    # banks and four strokes give a different rhythm in the cabin than
    # the complete set of pulses at the collector. Keep the two in tune
    # but use a different section of the pull so it is not a sub-octaver.
    body_firing = firing / ([1, 1, 1.0, 2][j] if i in (0, 1, 3, 5) else [1, 1, 2, 2][j])
    donor = [0, 0, 1, 2][j]
    lower = pull(i, donor, body_firing) if j >= 2 else take
    if i == 0 and j == 2:
        lower = pull(i, 1, body_firing * 0.5)
    n = min(len(take), len(lower))
    take = take[:n]
    lower = lower[:n]
    # Gentle compression of the collector, an uncompressed valve tick
    # and a deliberately narrow chest resonance. Leave room for tyre air.
    bass = unit(eq(lower, 48.0, 181.0 + 19 * j, 3))
    throat = unit(eq(take, 139.0, 563.0 + 61 * j))
    grit = unit(eq(take, 546.0, 4710.0))
    air = unit(eq(take, 3576.0, 13504.0))
    mass = [0.83, 1.13, 0.68, 1.14, 0.86, 0.92][i]
    cutthrough = [0.64, 0.52, 0.71, 0.46, 0.54, 0.58][i]
    # Project the exhaust attack through a small laptop speaker.
    close = np.tanh(0.98 * bass + 0.47 * throat + 0.18) - 0.15
    bloom = unit(0.34 * bass + 0.56 * close)
    bright = (0.44 + 0.19 * j) * cutthrough * grit + (0.062 + 0.034 * j) * air
    engine = mass * bloom + 0.67 * throat + bright + 0.38 * take
    return induction.body(i, j, engine, idle * RATIO**j)


def launch(bank):
    # The shoulders of the transient are more important than its peak.
    # Engage with a short thud, then let the live tyres and engine take
    # over. Reserve the rising pressure surge for the boost button.
    gear = unit(transient(cut("dogs", 0.1, 0.48, 0.81, 46, 5800)))
    catch = unit(transient(cut("ignition", 8.06, 8.35, 1.14, 146.0, 7100.0)))
    bank.add(
        "clutch",
        mix((0.0, 1.0, gear), (0.023, 0.16, catch)),
        "dogs + ignition",
        "Clutch grabs, shaft takes up the slack",
    )
    whoom = unit(fade(cut("charge", 0.227, 0.94, 1.17, 47, 1330), 0.007, 0.094))
    rise = unit(fade(cut("charge", 3.685, 4.52, 1.36), 0.022, 0.03))
    bank.add(
        "rocket",
        mix((0.0, 0.77, whoom), (0.025, 0.75, rise)),
        "charge",
        "Push into the seat followed by intake howl",
    )
    rush = fade(cut("charge", 19.478, 20.268, 1.19, 68, 9500), 0.08, 0.165)
    bank.add("rush", rush, "charge", "Close boosted pass")
    bank.add(
        "pressure",
        cut("charge", 10.7, 13.114, 1.027, 41.0, 4500.0),
        "charge",
        "Warm supercharger pressure",
        loop=True,
    )


def engines(bank):
    start = [
        (0.51, 1.79, 1.03),
        (0.51, 1.85, 0.99),
        (0.252, 1.31, 1.023),
        (0.181, 1.822, 1.08),
        (0.538, 1.431, 1.197),
        (0.35, 1.176, 1.0),
    ]
    snap = [
        (3.77, 4.143, 1.148),
        (4.13, 4.44, 1.205),
        (4.02, 4.466, 1.276),
        (6.637, 7.122, 1.37),
        (4.167, 4.542, 1.315),
        (4.31, 4.66, 1.18),
    ]
    shift = [
        (0.116, 0.38, 1.09),
        (0.978, 1.313, 0.957),
        (2.081, 2.4, 1.21),
        (1.0, 1.298, 0.751),
        (0.119, 0.373, 1.28),
        (2.045, 2.343, 0.985),
    ]
    for i, name in enumerate(KEYS):

        def emit(key, x, detail, source=name, name=name, i=i, **kw):
            bank.add(name + "_" + key, x, source, NAMES[i] + " • " + detail, **kw)

        for j, key in enumerate(BANDS):
            emit(
                key,
                loaded(i, j),
                key + " • loaded engine",
                TAKES[i][0],
                loop=True,
                target=-18.15,
            )
        inlet, source = induction.open_throttle(i)
        emit("inlet", inlet, "airbox under load", source, loop=True, target=-18.48)
        emit(
            "start",
            fade(cut(name, *start[i]), 0.002, 0.175),
            "key wind" if i == 5 else "starter catches",
            threshold=-38.0,
        )
        # Separate the little burble on the overrun from the gear
        # mechanism. Do not double the engine sweep on a gear change.
        clip = TAKES[i][0]
        off = [21.893, 21.334, 21.775, 21.634, 21.25, 21.848][i]
        tail = unit(fade(cut(clip, off, off + 0.484, 0.94, 77.0, 6590.0), 0.008, 0.111))
        air = unit(
            fade(cut("charge", 16.627, 17.146, 1.38, 88.0, 4800.0), 0.033, 0.105)
        )
        emit(
            "lift",
            mix(
                (0.0, 0.93, tail), (0.024, [0.38, 0.69, 0.14, 0.12, 0.19, 0.05][i], air)
            ),
            "overrun and compressor flutter",
            clip + " + charge",
        )
        in_gear = [0.94, 0.76, 1.23, 0.71, 1.129, 1.01][i]
        acc = unit(fade(cut(clip, *snap[i]), 0.026, 0.092))
        drop = unit(
            transient(cut("dogs", 12.855, 13.277, in_gear * 1.35, 53.0, 4157.0))
        )
        emit(
            "blip",
            mix((0.02, 0.52, acc), (0.0, 0.48, drop)),
            "heel-and-toe",
            clip + " + dogs",
        )
        knock = unit(transient(cut("dogs", *shift[i], low=47.0, high=5417.0)))
        lever = unit(
            transient(cut("dogs", 3.723, 4.154, in_gear * 1.47, 230.0, 6134.0))
        )
        emit(
            "shift",
            mix((0.0, 1.0, knock), (0.012, 0.247, lever), (0.045, 0.171, tail)),
            "shift cut, gate, exhaust catch",
            "dogs + " + clip,
        )
        # The loudest car over the stripe keeps travelling through
        # the microphone right into the slow-motion shot. Let the
        # collector's pitch drop with distance, then fall into air.
        exit = loaded(i, 3)
        t = time(1.40)
        rate = np.interp(
            t,
            [0.0, 0.134, 0.31, 0.52, 0.935, 1.4],
            [1.046, 1.016, 0.874, 0.649, 0.592, 0.51],
        )
        body = np.interp(np.cumsum(rate), np.arange(len(exit)), exit)
        body = unit(body) * np.exp(-1.73 * t)
        fabric = unit(
            fade(cut("instant", 16.097, 16.844, 1.198, 135.0, 6550.0), 0.041, 0.133)
        )
        emit(
            "stripe",
            mix((0.0, 1.0, fade(body, 0.004, 0.217)), (0.08, 0.229, fabric)),
            "exhaust passes the flag",
            clip + " + instant",
        )


if __name__ == "__main__":
    bank = Library("motors")
    engines(bank)
    launch(bank)
    bank.save()
