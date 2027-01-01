"""Saturday morning. Mono object cues shared by both seats, short toy flybys."""

from runninggear import tick, smear
from soundkit import mix, pitch


def record(bank):
    key = tick("rewind", 2.67, 3.15, 1.17)
    catch = tick("rewind", 10.91, 11.39, 1.13)
    whir = tick("rewind", 8.67, 9.95, 1.84, 146.0, 13810.0)
    ping = tick("rewind", 0.1, 0.89, 1.063, 171.0, 6811.0)
    bank.add(
        "clock",
        mix((0.0, 0.88, ping), (0.735, 0.58, ping)),
        "rewind",
        "Seven o’clock • second lap warning",
    )
    bank.add(
        "snooze",
        mix((0.0, 1.0, key), (0.077, 0.45, pitch(catch, 0.79))),
        "rewind",
        "Alarm button clicks down",
    )
    bank.add(
        "rewind",
        mix((0.0, 1.0, key), (0.033, 0.56, whir), (0.688, 0.93, catch)),
        "rewind",
        "Cassette key, fast wind and auto stop",
    )
    bank.add(
        "television",
        tick("rewind", 13.01, 13.98, 1.17),
        "rewind",
        "Picture tube comes to life",
    )
    bank.add(
        "arcade",
        tick("rewind", 15.91, 16.8, 1.083, 124.0, 10120.0),
        "rewind",
        "Bonus chirp on the video ramp",
    )
    bank.add(
        "whistle",
        tick("rails", 0.148, 1.019, 1.01, 182.0, 14042.0),
        "rails",
        "Two toots before the level crossing",
    )
    bank.add(
        "clickety",
        smear("rails", 2.81, 8.177, 1.11, 92.0, 14511.0),
        "rails",
        "Toy railway • motion along the rails",
        loop=True,
    )
    bank.add(
        "steam",
        tick("rails", 8.59, 9.062, 1.0, 110.0, 13700.0),
        "rails",
        "A wisp over the boiler",
    )
    # Keep the leading air and tyre sounds short so the identity of the
    # passing toy coincides with the edge of the player's screen.
    for name, a, b, speed, voice in [
        ("skipper", 0.16, 1.92, 1.272, None),
        ("scoops", 2.82, 4.77, 1.321, (10.91, 12.22, 1.36)),
        ("orbit", 5.85, 7.59, 1.196, None),
        ("chomp", 8.03, 9.33, 1.048, (15.98, 17.24, 1.08)),
        ("cabbie", 10.85, 12.51, 1.274, (13.81, 14.76, 1.08)),
        ("whistle", 13.36, 15.74, 1.518, (8.59, 9.062, 1.29)),
    ]:
        swoop = tick("pitlane", a, b, speed, 78.0, 12600.0)
        if voice:
            swoop = mix((0.0, 0.95, swoop), (0.093, 0.64, tick("rails", *voice)))
        bank.add(
            "pass_" + name,
            swoop,
            "pitlane + rails" if voice else "pitlane",
            name.title() + " • close pass",
            threshold=-26.0,
        )
