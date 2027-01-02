"""Household acoustics and player feedback. Music lives in its own score.
Everything starts with an isolated real-world gesture, or a very small toy circuit.
Stereos are unplaced. A dry mono source gets placed by each player's listener.
"""

import horns
import saturday_audio
from runninggear import shell, smear, stack, tick
from scipy.io import wavfile
from soundkit import (
    SR,
    cut,
    fade,
    TAKES,
    Library,
    eq,
    mix,
    np,
    pitch,
    unit,
)


def bed(n, a, b, lo=91.0, hi=12100.0):
    sr, x = wavfile.read(TAKES / (n + ".wav"))
    assert sr == SR
    y = x[round(SR * a) : round(SR * b)] / 32768.0
    assert y.ndim == 2
    return unit(eq(y, lo, hi))


def rooms():
    bank = Library("roomsound")
    birds = bed("hedges", 0.22, 17.92, 139.0, 13400.0)
    curtain = bed("nursery", 0.46, 13.21, 146.0)
    for j in range(2):
        curtain[:, j] += 0.32 * eq(
            np.roll(birds[: len(curtain), j], j * 941), 256.0, 2717.0
        )
    bank.add(
        "bedroom",
        curtain,
        "nursery + hedges",
        "Window ajar • cloth and a hint of outside",
        loop=True,
        target=-22.2,
    )
    dishes = bed("kitchen", 0.59, 15.85, 69.0)
    bank.add(
        "breakfast",
        dishes,
        "kitchen",
        "By the cabinets • cutlery and fridge hum",
        loop=True,
        target=-22.4,
    )
    bank.add(
        "garden",
        birds,
        "hedges",
        "Under the hedge • breeze and birds",
        loop=True,
        target=-23.3,
    )
    attic = bed("loft", 5.86, 17.48, 119.0, 2300.0)
    airy = bed("nursery", 0.72, 13.997, 161.0)
    attic += 0.58 * airy[: len(attic)]
    bank.add(
        "loft",
        attic,
        "loft + nursery",
        "Over the playroom • tall airy ceiling",
        loop=True,
        target=-22.4,
    )
    drops = bed("tub", 0.09, 17.85, 121.0)
    below = bed("waterline", 0.92, 9.44, 141.0, 2700.0)
    # Let the air above the water carry the room between the little tap drips.
    # Soft-limit individual peaks in the tap source before adding a quieter shared wake.
    drops = unit(np.tanh(drops * 0.18))
    drops += np.concatenate([below, below[::-1], below], axis=0)[: len(drops)] * 0.247
    bank.add(
        "bath",
        drops,
        "tub + waterline",
        "Inside the tub • tiny drips and tiled reflections",
        loop=True,
        target=-22.9,
    )
    bank.save()


def continuous(bank):
    def sustain(key, x, note, source, **kwargs):
        bank.add(key, x, source, note, loop=True, target=-18.7, **kwargs)

    sustain(
        "rug",
        smear("blanket", 0.781, 4.103, 1.179, 97.0, 5310.0),
        "Muffled carpet fibres",
        "blanket",
    )
    sustain(
        "grass",
        stack(
            (1.0, smear("gardenpath", 0.703, 5.117, 1.317, 138.0, 8311.0)),
            (0.519, smear("gardenpath", 5.747, 9.726, 0.961, 192.0, 7212.0)),
        ),
        "Brush through the lawn",
        "gardenpath",
    )
    sustain(
        "leaves",
        smear("gardenpath", 9.492, 14.971, 1.089, 113.0, 8790.0),
        "Dry stems beside the track",
        "gardenpath",
    )
    sustain(
        "tile",
        stack(
            (1.0, smear("bearing", 6.421, 9.842, 1.112, 140.0, 4800.0)),
            (0.267, smear("tread", 0.49, 3.368, 1.24, 312.0, 5531.0)),
        ),
        "Ceramic road noise",
        "bearing + tread",
    )
    sustain(
        "ruler",
        smear("boards", 7.23, 8.769, 0.937, 156.0, 6781.0),
        "Wheels on rulers and board bridges",
        "boards",
    )
    sustain(
        "card",
        stack(
            (1.0, smear("blanket", 5.297, 9.07, 1.318)),
            (0.224, smear("boards", 14.588, 15.598, 0.629, 116.0, 6378.0)),
        ),
        "Wheels over corrugations",
        "blanket + boards",
    )
    sustain(
        "foam",
        smear("waterline", 0.74, 5.86, 0.94, 181.0),
        "White water under the hull",
        "waterline",
    )
    sustain(
        "paddle", smear("waterline", 6.136, 9.749, 1.062), "Paddle wheel", "waterline"
    )
    sustain(
        "sprinkler",
        smear("playthings", 7.879, 9.742, 0.811),
        "Water striking the grass",
        "playthings",
    )
    sustain(
        "apple",
        stack(
            (1.0, smear("bearing", 6.61, 9.79, 0.738, 91.0, 1240.0)),
            (0.439, smear("playthings", 3.121, 4.995, 0.546, 90.0, 2780.0)),
        ),
        "Rolling apple",
        "bearing + playthings",
    )
    sustain(
        "purr",
        smear("bristle", 0.191, 8.018, 1.231, 31.0, 3460.0),
        "Purr under the blanket",
        "bristle",
    )
    sustain(
        "tow",
        smear("wind", 9.94, 12.97, 1.22, 165.0, 4530.0),
        "Catch-up breeze",
        "wind",
    )
    sustain(
        "slipstream",
        smear("wind", 2.836, 4.331, 0.81, 68.0, 2721.0),
        "Draft air",
        "wind",
    )
    sustain(
        "train",
        smear("propeller", 3.51, 7.88, 0.665, 143.0, 4510.0),
        "Train running below",
        "propeller",
    )
    # Keep blade passage distinct from the soft wooden clicks of the model prop.
    for j in range(2):
        drive = smear("propeller", *((3.4, 7.33) if j == 0 else (13.81, 17.94)), 0.95)
        diesel = smear("comet", 7.99, 11.337, 0.63 if j == 0 else 1.16, 46.0, 1872.0)
        wind = smear("wind", 4.97, 7.94, 0.874, 60.0, 4630.0)
        x = stack((0.339, drive), (1.0, diesel), (0.395, wind))
        t = np.arange(len(x)) / SR
        blade = (21.1 if j == 0 else 38.42) * 2.0 * np.pi * t
        x *= 1.0 + 0.29 * np.cos(blade)
        sustain(
            ("prop", "dive")[j],
            x,
            "Wooden propeller • " + ("low power" if j == 0 else "fast pass"),
            "propeller + comet + wind",
        )
    spring = smear("frank", 9.42, 12.06, 0.799, 150.0, 4200.0)
    bath = smear("roller", 4.15, 5.949, 0.764, 156.0, 6500.0)
    sustain(
        "boat",
        stack((0.47, spring), (1.0, bath)),
        "Wind-up bath motor",
        "frank + roller",
    )


def touches(bank):
    for key, n, a, b, rate, phrase in [
        ("woodtap", "pencil", 0.028, 0.816, 1.08, "Hex pencil flicked sideways"),
        ("woodend", "pencil", 2.18, 3.389, 0.89, "Eraser-end knock"),
        ("woodroll", "pencil", 4.81, 6.977, 1.18, "Pencil tumbling to a stop"),
        ("woodedge", "pencil", 7.967, 9.37, 0.925, "Lacquered edges clacking"),
        ("away", "boards", 0.079, 0.368, 1.19, "Finger on the tray"),
        ("set", "boards", 2.246, 2.957, 1.196, "Toy set down"),
        ("pack", "boards", 4.46, 5.288, 1.329, "Box lid"),
        ("flex", "boards", 5.181, 6.392, 1.464, "Ramp flex"),
        ("trainbell", "tricks", 14.309, 15.964, 0.868, "Clockwork railway bell"),
        ("board", "boards", 13.348, 13.805, 1.41, "Edge of a board"),
        ("seam", "boards", 0.572, 0.714, 0.91, "Tile grout"),
        ("apple_hit", "playthings", 0.182, 0.979, 0.929, "An apple on ceramic"),
        ("jet", "playthings", 11.086, 13.362, 1.341, "Splatter on a wing"),
        ("duck", "playthings", 13.602, 14.701, 1.06, "Rubber duck"),
        ("quack", "playthings", 15.458, 16.87, 1.559, "Rubber duckling"),
        ("mew", "kitten", 4.76, 6.383, 1.09, "Paw warning"),
        ("chirrup", "kitten", 7.48, 8.948, 1.16, "Return lap meow"),
        ("swish", "kitten", 12.589, 13.78, 1.253, "Fur passing overhead"),
        ("gurgle", "waterline", 15.725, 17.252, 0.99, "Bubbles behind a turning boat"),
        ("spray", "waterline", 13.234, 14.812, 0.873, "Splashes against the tile wall"),
        ("splash", "waterline", 10.071, 10.989, 1.033, "Splash down"),
        ("gap", "wind", 13.222, 15.085, 1.194, "Toy flying past"),
        ("bell", "podium", 0.06, 2.181, 1.2, "Final lap"),
        ("hoop", "podium", 2.369, 3.76, 1.09, "Gold in the flying ring"),
        ("chirp", "podium", 5.168, 5.978, 1.052, "Taking the ruler shortcut"),
        ("puff", "podium", 7.596, 7.982, 0.866, "Confetti pop"),
        ("applause", "podium", 9.86, 14.89, 1.034, "Applause"),
        ("charge", "tricks", 14.314, 14.612, 1.297, "Boost ready"),
        ("rattle", "tricks", 14.702, 15.717, 1.194, "Final cheer bell"),
        ("soft_tap", "axle", 9.394, 9.627, 1.296, "First tyre on wood"),
        ("second", "axle", 9.687, 9.994, 1.413, "Rear tyre on wood"),
        ("thud", "axle", 11.446, 12.377, 1.19, "Axle bottoming out"),
        ("compress", "axle", 0.167, 0.74, 1.423, "Lower arm bump"),
        ("release", "axle", 0.741, 1.712, 1.286, "Shock rebound"),
        ("rumble", "axle", 14.073, 15.71, 1.313, "Working across a rough patch"),
        ("crank", "propeller", 0.19, 1.972, 1.121, "Model plane cranking"),
    ]:
        bank.add(key, tick(n, a, b, rate), n, phrase)
    s = tick("cargo", 2.268, 2.99, 0.754)
    paw = tick("kitten", 14.052, 15.205, 0.883)
    bank.add(
        "swat", mix((0, 0.76, paw), (0.018, 1.0, s)), "cargo + kitten", "Padded swat"
    )
    domino = tick("boards", 10.062, 12.652, 1.784)
    knock = tick("boards", 13.392, 14.38, 1.057)
    bank.add(
        "fall",
        mix((0, 0.76, domino), (0.891, 1.0, knock)),
        "boards",
        "Dominoes and the ruler coming down",
    )
    balloon = unit(shell(tick("cargo", 10.61, 10.98, 0.787), 162.0, 1.4, 0.09))
    bank.add(
        "bounce",
        mix((0, 1.0, balloon), (0.306, 0.43, pitch(balloon, 1.18))),
        "cargo",
        "Hollow beach ball",
    )
    spark = tick("podium", 0.053, 0.724, 1.486)
    bead = tick("tricks", 14.361, 14.604, 1.345)
    bank.add(
        "star",
        mix((0, 0.47, spark), (0.05, 0.81, bead)),
        "podium + tricks",
        "Star in lane",
    )
    bank.add(
        "pass",
        mix((0, 0.57, bead), (0.106, 0.76, pitch(bead, 1.52))),
        "tricks",
        "First across the tape",
    )


def stands(bank):
    sustain = smear("bleachers", 1.615, 4.629, 0.892, 105.0, 5813.0)
    bank.add(
        "terrace",
        sustain,
        "bleachers",
        "A crowd grows out of the toys by the tape",
        loop=True,
    )
    # The slow-motion take brings the printed photograph down on the
    # last dash of cheering. Keep the two transients independent.
    up = unit(fade(cut("bleachers", 18.033, 21.476, 1.177, 82.0, 6940.0), 0.037, 0.61))
    claps = unit(
        fade(cut("bleachers", 7.674, 11.774, 0.945, 194.0, 11930.0), 0.29, 0.94)
    )
    bank.add(
        "roar",
        mix((0.0, 1.0, up), (1.286, 0.621, claps)),
        "bleachers",
        "Cheers at the line",
    )
    click = tick("instant", 0.124, 0.47, 0.898, 94.0, 11911.0)
    paper = tick("instant", 11.835, 12.789, 1.382, 168.0, 10650.0)
    bank.add(
        "print",
        mix((0.0, 1.0, click), (0.147, 0.47, paper)),
        "instant",
        "Shutter closes, paper flutters down",
    )


def house():
    rooms()
    bank = Library("course")
    continuous(bank)
    touches(bank)
    stands(bank)
    saturday_audio.record(bank)
    horns.horns(bank)
    horns.pit_wall(bank)
    bank.save()


if __name__ == "__main__":
    house()
