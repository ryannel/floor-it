"""Foley edit list. The tyre and contact stems share sources, not a single master gain.
Take offsets are dry. Tiny follow-through impacts belong to the part that rattles.
"""

from motors import KEYS, NAMES
from soundkit import SR, Library, cut, eq, fade, mix, np, pitch, settle, transient, unit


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
    ground = smear("bearing", 6.33, 9.85, shape * 0.90, 74.0, 3600.0)
    rolling = stack(([0.38, 0.54, 0.32, 0.71, 0.22, 0.944][i], tyre), (1.0, ground))
    emit("roll", rolling, "tread + bearing", "rolling on boards", loop=True)
    for key, a, b, skid, cutoff, caption in [
        ("spin", 2.99, 4.84, 0.846, 4140.0, "starting wheelspin"),
        ("break", 5.21, 7.636, 1.005, 3970.0, "sliding in a turn"),
        ("brake", 10.634, 11.67, 0.654, 2520.0, "braking scrub"),
    ]:
        hiss = smear("rubber", a, b, skid * shape, 80.0, cutoff)
        if i == 5:
            hiss = eq(hiss, 310.0, 2810.0)
        cushion = unit(pitch(tyre, 0.807))
        layers = [(1.0, hiss), ([0.22, 0.19, 0.167, 0.432, 0.115, 0.267][i], cushion)]
        src = "rubber + tread"
        if key == "spin":
            layers.append(
                (0.68, smear("slide", 0.41, 2.117, 0.926 * shape, 173.0, 4410.0))
            )
            src += " + slide"
        if key == "break":
            layers.append(
                (0.415, smear("contactpatch", 6.22, 9.51, 0.592 * shape, 267.0, 3110.0))
            )
            src += " + contactpatch"
        if key == "brake":
            layers.append(
                (2.19, smear("slide", 3.17, 4.86, 0.836 * shape, 87.0, 3710.0))
            )
            src += " + slide"
        emit(key, stack(*layers), src, caption, loop=True, target=-19.2)
    emit(
        "bite",
        tick("rubber", 0.384, 0.921, shape * 0.793, 183.0, 5000.0),
        "rubber",
        "grip regained",
    )
    scrape = smear("tin", 9.91, 12.41, shape * 0.85, 106.0, 8230.0)
    clatter = smear("tread", 8.44, 10.76, shape * 0.692, 90.0, 1510.0)
    emit(
        "scrape",
        stack((1.0, scrape), (0.49, clatter)),
        "tin + tread",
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
    # Compact, full-range burst. The ignition, held flame and release stay separate,
    # including when the longer-burning model rocket is attached to Special Delivery.
    fire = tick("jet", 0.276, 0.817, shape * 0.77)
    swell = unit(
        fade(cut("jet", 10.732, 11.829, shape * 0.896, 63.0, 5390.0), 0.002, 0.13)
    )
    burst = mix((0, 0.77, fire), (0, 1.0, swell))
    if i == 5:
        burst = mix((0, 0.81, burst), (0.02, 0.73, tail))
    emit("ignite", burst, "jet" + (" + cargo" if i == 5 else ""), "burst onset")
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
    spit = tick("jet", 12.409, 13.316, shape)
    vent = unit(
        fade(cut("jet", 8.063, 8.917, shape * 1.214, 96.0, 6941.0), 0.014, 0.302)
    )
    emit(
        "spit",
        mix((0, 0.746, vent), (0.089, 1.0, spit)),
        "jet",
        "pressure release and sparks",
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
        smear("wind", 0.78, 4.44, 0.998),
        "wind",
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
