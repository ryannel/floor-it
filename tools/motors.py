"""Six power units, from cleanly separated dry takes to gear-matched loop banks.
Run with the craft environment. Reads original local takes only. No API calls.
"""

from soundkit import (
    Library,
    cut,
    eq,
    fade,
    mix,
    notch,
    np,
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
# For adjacent loops the same amount of phase travel must produce the same pitch.
# Anchor the idle firing note first. Advance by 8:5 per band. The in-game tach
# interpolates on exactly the same logarithmic scale.
RATIO = 1.6
# Each region has its own RPM, harmonic balance and throttle load. Fund. includes
# subharmonics where a bank of cylinders is more prominent than the main note.
TAKES = [
    (
        66.0,
        [
            (1.55, 4.52, 83.0),
            (5.58, 8.17, 166.0),
            (9.06, 11.50, 167.0),
            (12.14, 15.10, 187.0),
        ],
    ),
    (
        53.0,
        [
            (1.92, 4.49, 75.6),
            (5.63, 8.11, 76.0),
            (9.08, 11.41, 74.0),
            (13.45, 14.98, 183.0),
        ],
    ),
    (
        83.0,
        [
            (1.45, 4.46, 103.0),
            (5.19, 7.16, 125.0),
            (7.98, 11.51, 149.0),
            (13.47, 15.04, 398.0),
        ],
    ),
    (
        48.0,
        [
            (1.84, 4.69, 49.0),
            (5.62, 8.22, 72.7),
            (8.44, 11.36, 72.5),
            (12.48, 14.64, 110.0),
        ],
    ),
    (
        82.5,
        [
            (1.98, 4.49, 74.4),
            (5.74, 7.99, None),
            (8.5, 10.81, None),
            (11.09, 14.11, None),
        ],
    ),
]
# Measured half-second marks in the V6 sweep. Warp the source clock, leaving
# intake hiss, firing irregularities and the acoustic space in the recording.
V6 = [
    (5.5, 84.0),
    (6.0, 100.5),
    (6.5, 117.0),
    (7.0, 132.0),
    (7.5, 145.0),
    (8.0, 158.0),
    (8.5, 171.0),
    (9.0, 186.0),
    (9.5, 203.0),
    (10.0, 221.0),
    (10.5, 245.0),
    (11.0, 267.0),
    (11.5, 292.0),
    (12.0, 315.0),
    (12.5, 343.0),
    (13.0, 363.0),
    (13.5, 380.0),
    (14.0, 397.0),
    (14.25, 403.0),
]


def gear(i, j):
    name = KEYS[i]
    if i == 5:
        return windup(j)
    idle, takes = TAKES[i]
    a, b, source = takes[j]
    firing = idle * RATIO**j
    if source:
        x = cut(name, a, b, firing / source, low=28.0)
    else:
        x = unbend(cut(name, a, b), [(t - a, f) for t, f in V6], firing)
    if i == 0:
        # Keep the worn intake and tap of the valves in front of the upper whistle.
        for f in [firing, firing * 2.0, firing * 3.0, firing * (6.0 if j > 0 else 4.0)]:
            x = notch(x, f, 3.0, 0.43)
        x += 0.21 * eq(x, 320.0, 3500.0)
        if j >= 2:
            # Thin diecast bonnet above a small, round exhaust. The upper take
            # alone has an abrasive whistle at the fifth and eighth harmonics.
            body = unit(cut("button", 1.65, 4.52, firing / 166.0, 53.0, 850.0))
            top = unit(eq(x, 46.0, 1300.0 if j == 2 else 944.0) + 0.129 * x)
            size = min(len(body), len(top))
            x = top[:size] + (0.44 if j == 2 else 0.81) * body[:size]
    elif i == 1:
        x = eq(x, 35.0, 4400.0) + 0.36 * eq(x, 325.0, 1320.0)
    elif i == 2:
        x = x + 0.36 * eq(x, 500.0, 4900.0)
    elif i == 3:
        # Retain low fundamentals, add a little saturation to project on laptop speakers.
        x = unit(x)
        x = x + 0.48 * eq(np.tanh(x * 1.28 + 0.28), 145.0, 1900.0)
    else:
        x = notch(x, firing, 2.0, 0.40) + 0.44 * eq(x, 710.0, 4500.0)
    return x


def windup(j):
    if j == 0:
        # The winding key is loud but the wound escapement is almost silent. Build the
        # tiny idle movement with two actual clicks, at slightly uneven intervals.
        click = unit(transient(cut("frank", 5.822, 5.996, 1.27, 230.0, 8200.0)))
        pawl = unit(transient(cut("runninggear", 0.055, 0.231, 0.94)))
        room = unit(cut("roller", 3.459, 6.122, 0.87, 181.0, 7100.0))
        return mix(
            (0, 0.104, room),
            *[
                (
                    0.127 + i * 0.337 + (i % 2) * 0.036,
                    0.72 if i % 2 else 0.98,
                    pawl if i % 2 else click,
                )
                for i in range(7)
            ],
        )
    a, b, s = [(6.39, 8.94, 0.76), (9.05, 11.88, 0.94), (12.1, 14.94, 1.212)][j - 1]
    drive = unit(cut("frank", a, b, s, 120.0, 9400.0))
    whirr = unit(cut("roller", 3.51, 5.92, s * 0.74, 160.0, 7200.0))
    size = min(len(drive), len(whirr))
    return eq(drive[:size], 96.0, 3710.0) + (0.37 + j * 0.13) * eq(
        whirr[:size], 119.0, 4850.0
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
    lift = [
        (14.962, 16.182, 1.35),
        (14.81, 16.34, 1.53),
        (15.11, 16.477, 1.32),
        (14.573, 16.219, 1.35),
        (14.075, 15.88, 1.83),
        (14.757, 15.71, 1.09),
    ]
    snap = [
        (4.542, 5.34, 1.238),
        (4.5, 5.4, 1.167),
        (4.51, 5.234, 1.25),
        (11.469, 12.148, 0.926),
        (4.56, 5.407, 1.537),
        (1.54, 2.38, 1.7),
    ]
    shift = [
        (2.14, 2.62, 1.31),
        (4.22, 4.81, 1.13),
        (2.14, 2.55, 1.057),
        (4.222, 4.814, 0.89),
        (2.14, 2.48, 1.68),
        (11.788, 12.119, 1.07),
    ]
    for i, name in enumerate(KEYS):

        def emit(key, x, detail, source=name, name=name, i=i, **kw):
            bank.add(name + "_" + key, x, source, NAMES[i] + " • " + detail, **kw)

        for j, key in enumerate(BANDS):
            emit(
                key,
                gear(i, j),
                key + " • " + ("gear train" if i == 5 else "loaded engine"),
                "frank + roller + runninggear" if i == 5 else name,
                loop=True,
                target=-18.7 if i == 5 else -17.9,
            )
        emit(
            "start",
            fade(cut(name, *start[i]), 0.002, 0.175),
            "key wind" if i == 5 else "starter catches",
            threshold=-38.0,
        )
        emit(
            "lift",
            fade(cut(name, *lift[i]), 0.029, 0.165),
            "overrun on throttle release",
            threshold=-42.0,
        )
        emit("blip", fade(cut(name, *snap[i]), 0.012, 0.092), "short downshift blip")
        lever = unit(transient(cut("runninggear", *shift[i])))
        if i == 5:
            lever = mix(
                (0.0, 0.73, lever),
                (0.025, 0.85, unit(transient(cut("roller", 14.38, 14.834, 1.5)))),
            )
        emit(
            "shift",
            lever,
            "gate and linkage",
            "runninggear" + (" + roller" if i == 5 else ""),
        )


if __name__ == "__main__":
    bank = Library("motors")
    engines(bank)
    bank.save()
