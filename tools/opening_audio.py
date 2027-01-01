"""Foley mix for the garage reel. Cue numbers are frames of each 120-frame take."""

import json
import subprocess as sp
from math import cos, sin, pi
from soundkit import ROOT, SR, ASSETS, fade, rms, digest, pitch, write, db, np
from scipy.io import wavfile

WORK = ROOT / "target/lids"
MOVIE = WORK / "panels.mp4"
OUT = ROOT / "captures/Floor It - Open up.mp4"
N = 30 * SR
TOYS = ("button", "parcel", "comet", "grape", "tango", "frank")


def read(path):
    rate, x = wavfile.read(ASSETS / (path + ".wav"))
    assert rate == SR
    return x.astype(float) / 32768.0


def programme():
    rhythm, tune = (read("music/minutes_" + k)[:N] for k in ("rhythm", "tune"))
    assert rhythm.shape == tune.shape == (N, 2)
    music = fade(rhythm + 0.927 * tune, 0.008, 1.003)
    bed = read("roomsound/bedroom")
    air = np.tile(bed, (4, 1))[:N]
    return music * (0.0631 / rms(music)) + fade(air, 0.081, 0.44) * (0.0091 / rms(air))


def foley():
    y = np.zeros((N, 2))
    cues = []

    def lay(t, clip, pan, level, speed=1.0, length=None):
        j = round(t * SR)
        x = read(clip if "/" in clip else "contact/" + clip)
        if length:
            x = fade(x[: round(length * SR)], 0.012, 0.133)
        z = pitch(x, speed)
        angle = (1.0 + pan) * pi / 4.0
        part = y[j : j + len(z)]
        part += (
            z[: len(part), None] * np.array([cos(angle), sin(angle)])[None, :] * level
        )
        cues.append(
            dict(frame=round(t * 24, 2), clip=clip, pan=pan, level=level, rate=speed)
        )

    def move(n, pan, rate, release, flex, stop, travel=29):
        lay(i * 5.0 + (n - 1) / 24, release, pan, 0.507, rate)
        lay(i * 5.0 + (n + travel * 0.33) / 24, flex, pan, 0.204, rate * 1.243)
        lay(i * 5.0 + (n + travel - 1) / 24, stop, pan, 0.361, rate * 0.943)

    for i, name in enumerate(TOYS):
        # Actual cuts and openings in tools/openings.py, including the
        # damped tailgate and the two directions of scissor-door travel.
        if i == 0:
            move(10, -0.36, 1.097, "open", "hinge", "soft")
            move(17, 0.31, 0.981, "open", "hinge", "soft")
            move(27, 0.06, 0.902, "gate", "strut", "gate")
            move(65, 0.0, 1.02, "catch", "strut", "soft", 33)
        elif i == 1:
            move(12, 0.38, 0.919, "gate", "pawl", "soft")
            move(22, -0.38, 1.073, "gate", "pawl", "soft")
            lay(6.39, "parcel_loose", 0.22, 0.234)
        elif i == 2:
            move(14, -0.24, 1.06, "catch", "strut", "soft")
        elif i == 3:
            move(14, 0.0, 0.795, "gate", "strut", "gate")
            lay(16.77, "grape_loose", 0.12, 0.33)
            move(65, -0.04, 0.846, "catch", "strut", "soft", 33)
        elif i == 4:
            move(10, -0.44, 1.22, "open", "strut", "soft", 36)
            move(17, 0.44, 1.119, "open", "strut", "soft", 36)
            move(65, 0.03, 1.071, "catch", "strut", "pawl", 33)
        else:
            move(14, 0.05, 1.184, "pawl", "spring", "soft")
            # Tooth clicks speed up as the wheel starts to turn, then
            # spread apart as the spring train eases to a halt.
            for j in range(17):
                n = 64.0 + 55.0 / pi * np.arccos(1.0 - 2.0 * (j + 0.5) / 17.0)
                lay(
                    25.0 + n / 24,
                    "switch",
                    0.16,
                    0.154 + (j % 3) * 0.033,
                    1.31 + (j % 2) * 0.24,
                )
            lay(29.72, "pawl", 0.113, 0.325, 0.85)
        if 1 <= i <= 4:
            lay(i * 5.0 + 2.74, "motors/" + name + "_start", 0.12, 0.343, 1.067, 1.14)
            lay(i * 5.0 + 3.26, "motors/" + name + "_idle", 0.06, 0.185, 1.123, 1.63)
    return fade(y, 0.002, 0.058), cues


def main():
    e = ROOT / "evidence/opening-film.json"
    source = json.loads(e.read_text())
    assert digest(MOVIE) == source["silent"]
    fx, cues = foley()
    x = programme() + fx
    master = x * min(0.777 / np.max(abs(x)), 0.114 / rms(x))
    track = WORK / "garage.wav"
    write(track, master)
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-i",
            MOVIE,
            "-i",
            track,
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-movflags",
            "+faststart",
            OUT,
        ],
        check=True,
    )
    sp.run(
        ["ffmpeg", "-v", "error", "-xerror", "-nostdin", "-i", OUT, "-f", "null", "-"],
        check=True,
    )
    info = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type,nb_frames,duration,sample_rate,channels",
                "-of",
                "json",
                OUT,
            ]
        )
    )["streams"]
    assert len(info) == 2 and all(abs(float(s["duration"]) - 30) < 0.025 for s in info)
    assert (
        int(info[0]["nb_frames"]) == 720
        and int(info[1]["sample_rate"]) == SR
        and info[1]["channels"] == 2
    )
    source.update(
        music="Two More Minutes", master=digest(OUT), audio=digest(track), cues=cues
    )
    e.write_text(json.dumps(source, indent=2) + "\n")
    print(OUT, len(cues), round(db(np.max(abs(master))), 1), "dBFS")


if __name__ == "__main__":
    main()
