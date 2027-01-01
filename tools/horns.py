"""Horns, passing motors and a big fairground bumper. All edits from local dry takes."""

from motors import KEYS, NAMES
from runninggear import shell, smear, tick
from soundkit import SR, eq, fade, mix, np, pitch, ramp, unit

CODES = KEYS + (
    "skipper",
    "scoops",
    "orbit",
    "chomp",
    "cabbie",
    "whistle",
    "alarm",
    "static",
    "matchstick",
    "kickflip",
    "dodgem",
    "sunset",
    "soapbox",
    "rally",
)
TITLES = NAMES + (
    "Skipper",
    "Scoops",
    "Orbit",
    "Chomp",
    "Cabbie",
    "Whistle",
    "Five Alarm",
    "Static",
    "Matchstick",
    "Kickflip",
    "Dodgem",
    "Sunset",
    "Splinter",
    "Blue Streak",
)


def glide(x, knots):
    """Match the speed of a motor winding up then dropping back to rest."""
    when, rate = np.asarray(knots).T
    if max(rate) > 1.07:
        x = eq(x, 0, 21300.0 / max(rate), 5)
    cursor = np.cumsum(np.interp(np.arange(round(when[-1] * SR)) / SR, when, rate))
    return unit(fade(np.interp(cursor, np.arange(len(x)), x, right=0.0), end=0.078))


def race_call(i, x):
    """Short punchy gestures timed to the overtake, no long drones or hushed run-up."""

    def part(end, start=0.0, speed=1.0, tail=0.026):
        return fade(pitch(x[round(SR * start) : round(SR * end)], speed), 0.003, tail)

    if i == 0:
        return part(0.432)
    if i == 1:
        return mix(
            (0.0, 1.0, part(0.157)),
            (0.205, 1.0, part(0.277, 0.0, 0.938)),
            (0.431, 0.51, part(0.754, 0.653)),
        )
    if i == 2:
        return part(0.607, 0.0, 1.074, 0.095)
    if i == 3:
        return mix(
            (0.0, 1.0, part(0.372, 0.0, 1.01, 0.058)),
            (0.365, 0.72, part(0.255, 0.0, 1.164, 0.061)),
        )
    if i == 4:
        return part(0.518, 0.013, 1.016)
    if i == 5:
        return part(0.345, 0.0, 0.972)
    if i == 6:
        return part(0.558, 0.0, 1.04, 0.046)
    if i == 7:
        return part(0.712, 0.025, 1.159, 0.162)
    if i == 8:
        return part(0.642, 0.0, 1.172, 0.092)
    if i == 9:
        return part(0.695, 0.007, 1.239, 0.136)
    if i == 10:
        return part(0.524)
    if i == 11:
        return part(0.532, 0.021, 1.052, 0.085)
    if i == 12:
        return part(0.539, 0.0, 0.959, 0.095)
    if i == 13:
        return part(0.42, 0.0, 1.057, 0.069)
    if i == 14:
        return mix(
            (0.0, 1.0, part(0.164, 0.0, 1.11)), (0.177, 0.92, part(0.282, 0.0, 1.29))
        )
    if i == 15:
        return part(0.486, 0.0, 0.986, 0.084)
    if i == 16:
        return part(0.886, 0.0, 1.345, 0.045)
    if i == 17:
        return part(0.618, 0.0, 1.039, 0.109)
    if i == 18:
        return part(0.574, 0.0, 1.037, 0.13)
    if i == 19:
        return part(0.482, 0.0, 1.023)
    raise ValueError(i)


def horns(bank):
    def honk(i, x, source, tag, level=-14.4):
        bank.add(
            "horn_" + CODES[i],
            race_call(i, x),
            source,
            TITLES[i] + " • " + tag,
            target=level,
            threshold=-31.0,
            preroll=0.003,
            tail=0.034,
        )

    honk(0, tick("buttons", 0.044, 0.864, 1.046), "buttons", "Twin peeps")
    honk(
        1,
        mix(
            (0, 1.0, tick("buttons", 2.85, 3.86, 0.936)),
            (0.636, 0.118, tick("rewind", 2.672, 2.836, 0.94)),
        ),
        "buttons + rewind",
        "Van buzzer",
    )
    # Spin the reed up from a growl. On release the flywheel coasts down.
    brass = glide(
        tick("buttons", 5.492, 6.431, 1.0, 53.0, 7410.0),
        [
            (0.0, 0.51),
            (0.13, 1.21),
            (0.23, 1.235),
            (0.4, 0.76),
            (0.78, 0.47),
            (0.91, 0.36),
        ],
    )
    honk(
        2,
        mix(
            (0, 1.0, brass),
            (0.02, 0.233, pitch(brass, 1.346)),
            (0.0, 0.156, tick("snarl", 2.935, 3.456, 1.235)),
        ),
        "buttons + snarl",
        "Winding klaxon",
    )
    honk(
        3,
        mix(
            (0.002, 0.563, tick("buttons", 7.939, 9.651, 1.312)),
            (0, 0.86, tick("snarl", 13.165, 14.22, 0.462)),
            (0.054, 0.51, tick("snarl", 14.457, 15.59, 0.632)),
        ),
        "buttons + snarl",
        "Monster air horns",
        -13.6,
    )
    honk(4, tick("buttons", 10.553, 11.861, 1.211), "buttons", "Italian fanfare")
    honk(
        5,
        tick("buttons", 13.136, 14.432, 1.122),
        "buttons",
        "Hot dog cart squeaker",
        -15.3,
    )
    honk(6, tick("badge", 0.143, 1.821, 1.354), "badge", "Beach jeep")
    honk(
        7,
        mix(
            (0.0, 1.0, tick("badge", 2.933, 4.411, 0.879)),
            (0.043, 0.267, tick("badge", 2.943, 4.33, 1.31)),
        ),
        "badge",
        "Ice cream counter bell",
    )
    honk(8, tick("badge", 5.418, 6.85, 1.132), "badge", "Space ray", -15.5)
    honk(
        9,
        mix(
            (0, 1.0, tick("badge", 7.907, 9.403, 0.964)),
            (0.02, 0.45, tick("buttons", 7.939, 9.651, 1.63)),
        ),
        "badge + buttons",
        "Dinosaur growl",
    )
    honk(10, tick("badge", 10.536, 11.632, 1.036), "badge", "Two impatient jabs")
    honk(
        11,
        mix(
            (0.0, 0.43, tick("badge", 13.289, 13.653, 1.563)),
            (0.079, 1.0, tick("badge", 13.746, 14.913, 0.712)),
            (0.0, 0.38, tick("rails", 8.585, 9.107, 0.796)),
        ),
        "badge + rails",
        "Steam whistle",
    )
    honk(
        12,
        mix(
            (0, 1.0, tick("racers", 12.079, 13.33, 1.073)),
            (0.034, 0.304, tick("racers", 12.079, 13.31, 1.343)),
            (0.0, 0.627, fade(tick("snarl", 13.165, 14.22, 0.889)[:9890])),
            (0.274, 0.54, fade(tick("snarl", 13.165, 14.22, 0.772)[:10563])),
        ),
        "racers + snarl",
        "Fire horn and bell",
    )
    chirp = fade(tick("snarl", 0.229, 0.76, 0.939)[:5332])
    honk(
        13,
        mix(
            (0.0, 0.98, chirp),
            (0.141, 0.932, pitch(chirp, 1.306)),
            (0.211, 0.298, tick("snarl", 0.865, 1.753, 1.581)),
            (0.305, 0.19, tick("racers", 13.815, 14.408, 1.488)),
        ),
        "snarl + racers",
        "Controller and servo",
        -15.6,
    )
    honk(
        14,
        mix(
            (0.0, 0.527, tick("snarl", 2.919, 4.145, 1.094)),
            (0.0, 1.0, tick("buttons", 2.897, 3.861, 0.758)),
        ),
        "snarl + buttons",
        "Hot rod snarl",
    )
    pea = glide(
        tick("badge", 13.75, 14.54, 1.0, 305.0, 10400.0),
        [(0.0, 1.16), (0.05, 1.183), (0.226, 1.326), (0.345, 1.31), (0.423, 1.182)],
    )
    honk(
        15,
        mix(
            (0.0, 0.58, tick("boards", 13.386, 13.67, 1.38)),
            (
                0.019,
                1.0,
                pea * (0.72 + 0.28 * np.cos(np.arange(len(pea)) * 2 * np.pi * 39 / SR)),
            ),
            (0.297, 0.431, tick("snarl", 5.42, 5.984, 1.386)),
        ),
        "badge + boards + snarl",
        "Skatepark whistle",
        -15.37,
    )
    honk(
        16,
        tick("fairground", 11.993, 13.264, 1.056),
        "fairground",
        "Fairground squeeze bulb",
    )
    honk(17, tick("snarl", 8.113, 10.392, 1.539), "snarl", "Wagon chord", -15.6)
    honk(18, tick("snarl", 10.618, 12.129, 1.122), "snarl", "Bicycle bell")
    trumpet = tick("snarl", 13.154, 14.183, 1.087)
    honk(
        19,
        mix(
            (0.0, 0.94, fade(trumpet[: int(0.173 * SR)])),
            (0.229, 0.945, tick("snarl", 14.499, 15.708, 1.146)),
            (0.568, 0.139, tick("rails", 8.607, 9.07, 1.464)),
        ),
        "snarl + rails",
        "Rally blasts",
    )


def pit_wall(bank):
    def send(i, x, source):
        bank.add(
            "pass_" + CODES[i], x, source, TITLES[i] + " • close pass", threshold=-26.0
        )

    send(12, tick("racers", 0.148, 2.38, 1.326), "racers")
    send(
        13,
        mix(
            (0.0, 1.0, tick("racers", 3.42, 5.184, 1.036)),
            (0.15, 0.215, tick("racers", 13.892, 14.403, 1.01)),
        ),
        "racers",
    )
    send(14, tick("racers", 6.344, 8.936, 1.594), "racers")
    # Wheels on a skateboard go quiet VERY quickly off the plank.
    deck = glide(
        smear("bearing", 6.326, 8.581, 1.18, 190.0, 10920.0),
        [(0.0, 1.644), (0.314, 1.529), (0.57, 1.26), (1.151, 1.071)],
    )
    t = np.arange(len(deck)) / SR
    wheels = deck * ramp(t / 0.331) * (1.0 - ramp((t - 0.412) / 0.67))
    clack = tick("boards", 13.374, 13.8, 1.973)
    send(
        15,
        mix(
            (0.0, 0.945, wheels),
            (0.226, 0.338, clack),
            (0.345, 0.466, pitch(clack, 0.93)),
        ),
        "bearing + boards",
    )
    send(
        16,
        mix(
            (0.035, 0.942, tick("fairground", 0.439, 1.699, 1.045)),
            (0.0, 0.369, tick("roller", 9.381, 10.883, 1.509, 127.0, 7891.0)),
        ),
        "fairground + roller",
    )
    send(17, tick("fairground", 3.209, 5.61, 1.348), "fairground")
    send(
        18,
        mix(
            (0.0, 1.0, tick("fairground", 6.016, 7.433, 1.031)),
            (0.247, 0.241, tick("boards", 13.321, 13.9, 1.05)),
        ),
        "fairground + boards",
    )
    send(
        19,
        mix(
            (0.0, 0.926, tick("pitlane", 0.162, 1.992, 1.397)),
            (0.089, 0.441, tick("fairground", 8.915, 10.287, 1.782, 307.0, 13360.0)),
        ),
        "pitlane + fairground",
    )
    bank.add(
        "rubber",
        mix(
            (0.0, 1.0, tick("skirt", 0.104, 0.742, 0.84)),
            (0.022, 0.573, tick("skirt", 3.49, 4.361, 1.079)),
        ),
        "skirt",
        "Dodgem • rubber skirt compresses",
    )
    bank.add(
        "rubber_bank",
        mix(
            (0.0, 1.0, shell(tick("skirt", 1.787, 2.484, 0.789), 176.0, 0.435, 0.052)),
            (0.028, 0.754, tick("skirt", 7.147, 7.932, 1.149)),
            (0.172, 0.327, tick("skirt", 8.928, 9.649, 1.134)),
        ),
        "skirt",
        "Dodgem • banks off another car",
    )


def auditions():
    """A roll call in vehicle order, with time marks that can be dropped on a timeline."""
    import csv
    from scipy.io import wavfile
    from soundkit import ASSETS, ROOT, digest, write

    folder = ROOT / "captures/audio"
    parts, rows, clock = [], [], 0
    for i, (key, title) in enumerate(zip(CODES, TITLES, strict=True)):
        file = ASSETS / "course" / f"horn_{key}.wav"
        rate, samples = wavfile.read(file)
        assert rate == SR and samples.ndim == 1
        rows.append(
            (
                title,
                f"{clock / SR:.4f}",
                f"{len(samples) / SR:.4f}",
                file.name,
                digest(file),
            )
        )
        tail = np.zeros(round((0.55 if i in (5, 11) else 0.235) * SR))
        parts.extend((samples.astype(float) / 32768.0, tail))
        clock += len(samples) + len(tail)
    assert len(set(row[4] for row in rows)) == len(rows) == 20
    write(folder / "Twenty horns.wav", np.concatenate(parts))
    with (folder / "Twenty horns.csv").open("w", newline="") as out:
        sheet = csv.writer(out)
        sheet.writerow(("Toy", "At (seconds)", "Length", "File", "SHA256"))
        sheet.writerows(rows)


if __name__ == "__main__":
    auditions()
