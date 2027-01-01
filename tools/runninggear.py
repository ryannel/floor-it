"""Foley edit list. The tyre and contact stems share sources, not a single master gain.
Take offsets are dry. Tiny follow-through impacts belong to the part that rattles.
"""

from motors import KEYS, NAMES
from soundkit import SR, Library, cut, fade, mix, np, settle, transient, unit


def tick(key, a, b, rate=1.0, lo=38.0, hi=15600.0):
    return unit(transient(cut(key, a, b, rate, lo, hi)))


def smear(key, a, b, rate=1.0, lo=48.0, hi=14900.0):
    return unit(settle(cut(key, a, b, rate, lo, hi)))


def stack(*layers):
    length = min(len(row[1]) for row in layers)
    return sum(g * x[:length] for g, x in layers)


def resonant(x, freq, tau=0.041):
    # Three short modes excited by the actual knock. Compact, hollow and bright
    # bodies have different ring times. Lengthen the clip so it can decay.
    from scipy import signal

    t = np.arange(round(SR * tau * 5)) / SR
    response = np.exp(-t / tau) * sum(
        g * np.sin(2 * np.pi * f * freq * t)
        for g, f in [(1.0, 1.0), (0.64, 1.52), (0.32, 2.73)]
    )
    return unit(signal.fftconvolve(x, response))


def shell(x, hz, strength=0.39, tau=0.046):
    return mix((0, 1.0, unit(x)), (0, strength, resonant(x, hz, tau)))


def vehicle(bank, i):
    body = [317, 176, 405, 132, 279, 498][i]
    shape = [1.126, 0.95, 1.09, 0.748, 1.04, 1.287][i]
    tread = [
        (4.44, 6.83),
        (0.54, 3.04),
        (4.33, 6.92),
        (8.21, 10.69),
        (4.46, 6.81),
        (0.38, 3.242),
    ][i]

    def emit(key, x, source, detail, **kwargs):
        bank.add(KEYS[i] + "_" + key, x, source, NAMES[i] + " • " + detail, **kwargs)

    tyre = smear("tread", *tread, shape)
    if i == 3:
        # Accentuate regular tread blocks on a much larger rolling diameter.
        tyre *= 1.0 + 0.23 * np.sin(2.0 * np.pi * 36 * np.arange(len(tyre)) / SR)
    # Retain the little differences between the six sets of toy
    # wheels over the full-size tyre sound in the driver's imagination.
    tread_close = smear(
        "ride", 0.89 + 0.31 * i, 4.889 + 0.31 * i, shape * 1.04, 43, 2110
    )
    planks = smear("ride", 7.01, 11.72, shape * 1.33, 108, 1790)
    rolling = stack(
        (1.0, tread_close),
        (0.52, planks),
        ([0.065, 0.121, 0.048, 0.205, 0.032, 0.143][i], tyre),
    )
    emit("roll", rolling, "ride + tread", "rolling on boards", loop=True)
    for key, a, b, skid, cutoff, caption in [
        ("spin", 18.306, 20.911, 0.927, 6640.0, "starting wheelspin"),
        ("break", 6.73 + i * 0.074, 10.48, 0.913, 6270.0, "sliding in a turn"),
        ("brake", 9.29, 11.124, 0.703, 5340.0, "braking scrub"),
    ]:
        # Keep a chesty scrub under the higher squeal. The change in
        # grip and speed will move the pitch during actual contact.
        tone = smear("grip", a, b, skid * (0.43 + 0.56 * shape), 132.0, cutoff)
        scrub = smear("grip", 0.573, 3.396, 0.87 * shape, 106.0, 1521.0)
        layers = [
            (1.0, tone),
            ([0.58, 0.81, 0.39, 0.985, 0.37, 0.71][i], scrub),
            (0.08, tyre),
        ]
        emit(key, stack(*layers), "grip + tread", caption, loop=True, target=-18.7)
    emit(
        "bite",
        fade(cut("grip", 14.341, 14.755, 1.19 * shape, 220, 4460), 0.005, 0.063),
        "grip",
        "rubber grips again",
    )
    scrape = smear("skids", 2.932, 5.887, 1.205 * shape, 167, 7950)
    chatter = smear("tin", 9.491, 12.148, 0.793 * shape, 95, 1423)
    emit(
        "scrape",
        stack((1.0, scrape), (0.717, chatter)),
        "skids + tin",
        "side against the rail",
        loop=True,
    )
    responses = [
        ("cargo", 0.356, 1.227, 1.174, "mud flaps and lamp mounts"),
        ("cargo", 7.58, 8.81, 1.093, "boxes sliding on felt"),
        ("tin", 13.29, 14.602, 0.817, "wire rim and exposed link"),
        ("runninggear", 9.058, 10.403, 0.819, "coil spring and bed"),
        ("runninggear", 11.748, 12.003, 0.742, "wing and headlight stop"),
        ("cargo", 13.319, 14.039, 1.324, "small spring snapping back"),
    ]
    src, a, b, s, detail = responses[i]
    tail = tick(src, a, b, s)
    if i == 3:
        tail = mix((0.0, 1.0, tail), (0.117, 0.39, tick("cargo", 5.09, 5.899, 0.91)))
        src += " + cargo"
    emit("loose", tail, src, detail)
    tap = (
        tick("cargo", 10.615, 10.978, 1.561)
        if i == 5
        else tick("tin", 0.414, 0.871, shape)
    )
    dent = tick("tin", 2.09, 2.772, shape * 0.94)
    clunk = tick("runninggear", 12.194, 13.189, shape)
    alloy = tick("tin", 4.327, 5.57, shape)

    def voice(x):
        return shell(
            x, body, 0.446 if i in (1, 3) else 0.29, 0.069 if i == 1 else 0.043
        )

    emit("tap", voice(tap), "cargo" if i == 5 else "tin", "bumper kiss")
    emit(
        "hit",
        voice(mix((0, 1.0, dent), (0.027, 0.47, clunk))),
        "tin + runninggear",
        "panel hit",
    )
    bodyweight = tick("cargo", 2.292, 2.912, shape * 0.90)
    emit(
        "crash",
        voice(mix((0, 1.0, alloy), (0.013, 1.85, bodyweight), (0.05, 0.756, clunk))),
        "cargo + tin + runninggear",
        "hard broadside and loose fittings",
    )
    impact = tick("cargo", 0.10, 0.893, shape)
    damp = tick("runninggear", 6.611, 6.98, shape)
    emit(
        "land",
        voice(mix((0, 1.0, bodyweight if i == 3 else impact), (0.031, 0.37, damp))),
        "cargo + runninggear",
        "tyres touch down and springs compress",
    )
    # A puff from the intake and then the car's own exhaust texture.
    # The common pressure wave belongs to motors. Keep a little more of
    # the model rocket's crackle on Special Delivery.
    air = tick("charge", 6.91, 7.898, shape * 1.65, 137.0, 9240.0)
    throat = unit(
        fade(cut("jet", 10.843, 11.386, shape * 1.026, 73.0, 3211.0), 0.019, 0.091)
    )
    burst = mix((0.005, 0.517, air), (0.0, 0.68 if i == 1 else 0.27, throat))
    emit("ignite", burst, "charge + jet", "intake opening")
    air = smear("wind", 4.755, 7.838, shape * 0.784, 57.0, 1930.0)
    jet = smear("jet", 2.01, 5.62, shape * 0.71, 134.0, 6390.0)
    flame = stack((1.0, air), (0.774 if i == 1 else 0.38, jet))
    if i == 1:
        flame *= 1.0 + 0.21 * np.sin(2.0 * np.pi * 31 * np.arange(len(flame)) / SR)
    emit(
        "burn",
        flame,
        "wind + jet",
        "rocket under pressure" if i == 1 else "exhaust at full boost",
        loop=True,
    )
    vent = unit(
        fade(cut("charge", 16.444, 17.211, shape * 1.26, 95.0, 6401.0), 0.028, 0.138)
    )
    end = unit(fade(cut("jet", 8.13, 8.51, shape * 1.308, 121.0, 5933.0), 0.012, 0.11))
    emit(
        "spit",
        mix((0.0, 0.88, vent), (0.023, 0.266, end)),
        "charge + jet",
        "bypass valve releases pressure",
    )


def workshop(bank):
    def save(key, take, info):
        bank.add(key, tick(*take), take[0], info)

    for key, take, info in [
        ("switch", ("runninggear", 0.079, 0.32, 1.04), "lamp switch on"),
        ("toggle", ("runninggear", 0.811, 1.144, 1.0), "lamp switch off"),
        ("lamps", ("roller", 9.431, 10.879, 1.69), "retractable lamp servo"),
        ("strut", ("latch", 12.739, 13.774, 1.286), "scissor door strut"),
        ("lift", ("roller", 12.036, 13.671, 1.392), "wheel platform"),
        ("pawl", ("runninggear", 11.742, 12.034, 1.05), "plastic pin"),
        ("open", ("latch", 0.361, 0.992, 1.283), "door catch"),
        ("catch", ("latch", 6.057, 6.642, 1.164), "bonnet or boot release"),
        ("hinge", ("latch", 1.809, 2.568, 1.256), "detent and pivot"),
        ("shut", ("latch", 3.963, 4.506, 1.24), "door closes"),
        ("lid", ("latch", 8.301, 8.871, 1.164), "bonnet latches"),
        ("gate", ("latch", 10.512, 11.161, 1.08), "gate stop"),
        ("soft", ("cargo", 11.01, 11.267, 1.14), "soft stop"),
        ("spring", ("runninggear", 15.13, 15.796, 1.348), "load snaps home"),
        ("strap", ("cargo", 13.329, 14.056, 1.0), "parcel restraint twang"),
        ("slip", ("rubber", 13.053, 13.969, 0.958), "tyre skitters to a stop"),
    ]:
        save(key, take, info)
    bank.add(
        "drum",
        smear("roller", 6.544, 7.988, 0.829),
        "roller",
        "steel drums under tyres",
        loop=True,
    )
    bank.add(
        "aero",
        stack(
            (0.696, smear("wind", 0.78, 4.44, 0.998)),
            (1.0, smear("ride", 19.36, 23.598, 1.26, 48.0, 1430.0)),
        ),
        "wind + ride",
        "buffeting past the screen",
        loop=True,
    )
    bank.add(
        "air",
        smear("wind", 5.649, 8.72, 0.925),
        "wind",
        "open air rushing past",
        loop=True,
    )


def wheels():
    bank = Library("contact")
    for i in range(6):
        vehicle(bank, i)
    workshop(bank)
    bank.save()


if __name__ == "__main__":
    wheels()
