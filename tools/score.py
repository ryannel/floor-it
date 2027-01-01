"""Print the six soundtrack cues, playable loops and complementary layer pairs.

Only the original, locally saved Sound takes are inputs. Segment positions are
bars on each take's own downbeat, so a change can be auditioned by ear. Run
with --review for the joins, --album for the longer standalone recordings.
"""

import argparse
import json
import subprocess as sp
from dataclasses import dataclass

import numpy as np
from scipy import fft, ndimage, signal
from scipy.io import wavfile
from soundkit import (
    ASSETS,
    ROOT,
    SR,
    TAKES,
    db,
    digest,
    eq,
    fade,
    pcm,
    pow10,
    ramp,
    rms,
    weight,
    write,
)

MUSIC = ASSETS / "music"
OUT = ROOT / "captures/audio"
AUDITION = ROOT / "target/musical"
RECORD = OUT / "Saturday Morning"


@dataclass(frozen=True)
class Tune:
    key: str
    title: str
    home: str
    bpm: int
    # Position of the first bar, then the bars from the recording to keep.
    downbeat: float
    sections: tuple
    # Actual pickup to use in the full-length release.
    lead: float
    summary: str


SCORE = (
    Tune(
        "minutes",
        "No School Today",
        "Toy box",
        120,
        1.971,
        ((5, 29),),
        0.,
        "A picked bass riff, dry breakbeat and the guitar sound of a morning with no plans.",
    ),
    Tune(
        "pocket",
        "Carpet Burn",
        "Pillow Fort",
        150,
        6.395,
        ((None, 64),),
        0.,
        "A filtered break opens into a full kit and racing guitar octaves. The drums drop to half time before the home stretch.",
    ),
    Tune(
        "breakfast",
        "Toast to Go",
        "Breakfast Dash",
        162,
        1.441,
        ((-0.5, 8), (16, 48)),
        0.62,
        "Low sax, a very springy guitar, slap bass and a piano that takes over halfway.",
    ),
    Tune(
        "socks",
        "Saturday Socks",
        "Dandelion Downs",
        138,
        1.702,
        ((-0.91, 4), (12, 56)),
        0.0,
        "Bubbling organ, high guitar, a round bass line and handclaps out in the sun.",
    ),
    Tune(
        "wings",
        "Top Shelf",
        "Up & Away",
        172,
        0.779,
        ((-0.47, 8), (16, 65)),
        0.0,
        "A little swing band. The reeds swoop under the trumpets, the snare gets a solo.",
    ),
    Tune(
        "bubble",
        "Rubber Armada",
        "Bubble Rapids",
        146,
        1.235,
        ((-0.5, 8), (16, 40)),
        0.21,
        "A pan tune with soft brass replies. Samba players get the bridge to themselves.",
    ),
)


def load(t):
    rate, d = wavfile.read(TAKES / (t.key + ".wav"))
    assert d.shape[1] == 2 and d.dtype == np.int16 and rate == SR
    # Very gentle cleanup and room for the powertrain. Preserve stereo phase.
    x = eq(d.astype(np.float64) / 32768.0, 22.0, SR / 2, n=2)
    if t.key in ("socks", "bubble"):
        # The upper mids of the organ and pans can swamp an approaching obstacle.
        b, a = signal.iirpeak(2620 if t.key == "socks" else 1820, 1.01, fs=SR)
        x -= 0.221 * signal.lfilter(b, a, x, axis=0)
    return x


def bars(t, x):
    # Some takes have a pickup cut directly against the first sample.
    if x is None:
        return 0
    return round(SR * (t.downbeat + x * 240 / t.bpm - 0.069))


def assemble(t, x):
    """Use one unbroken final crossfade around the loop. No per-lap fade out."""
    sections = [(bars(t, a), bars(t, b)) for a, b in t.sections]
    loop = 0
    # A pickup belongs to the first play only. Cut back into the groove.
    if sections[0][0] < bars(t, 0):
        loop = bars(t, 0) - sections[0][0]
    parts = []
    joins = []
    for i, (a, b) in enumerate(sections):
        nxt = sections[(i + 1) % len(sections)][0]
        if i + 1 == len(sections):
            nxt += loop
        overlap = min(nxt, round(0.057 * SR))
        assert a >= 0 and a < b <= len(x) and overlap > SR * 0.018
        part = x[a:b].copy()
        h = ramp(np.linspace(0, 1, overlap))[:, None] * np.pi / 2
        part[-overlap:] = part[-overlap:] * np.cos(h) + x[nxt - overlap : nxt] * np.sin(
            h
        )
        parts.append(part)
        joins.append(sum(len(u) for u in parts))
    y = np.concatenate(parts)
    if loop:
        y[:loop] = fade(y[:loop], 0.011, 0.0)
    return y, loop, joins


def level(y):
    return db(rms(weight(y))) - 0.691 + 3.0103


def adjust(x, db_goal):
    gain = pow10(db_goal - level(x))
    # Protect a few isolated snare peaks. Leave the groove untouched.
    y = x * gain
    f = np.abs(y)
    return np.where(
        f < 0.715, y, np.sign(y) * (0.715 + 0.156 * np.tanh((f - 0.715) / 0.156))
    )


def parts(x, loop):
    """Transient and bass bed plus a complementary pitched layer.

    One soft mask shared by both channels, using a moving median along time
    versus frequency. Work in overlapped blocks to keep memory bounded.
    From the lead-in to the last snare both layers use the same sample clock.
    """
    window, hop = 2048, 512
    radius = 9
    extra = window + radius * hop
    pad = lambda a: np.concatenate([a[-extra:], a, a[loop : loop + extra]])
    y = pad(x.astype(np.float32))
    w = np.hanning(window + 1)[:-1].astype(np.float32)
    frames = np.lib.stride_tricks.sliding_window_view(y, window, axis=0)[::hop]
    f = fft.rfftfreq(window, d=1 / SR)
    bass = ramp((f - 110.0) / 132.0)[None, :].astype(np.float32)
    out = np.zeros_like(y)
    for k in range(radius, len(frames) - radius, 332):
        count = min(len(frames) - radius - k, 332)
        g = frames[k - radius : k + count + radius] * w
        z = fft.rfft(g, axis=2)
        power = np.mean(np.abs(z) ** 2, axis=1)
        harmonic = ndimage.median_filter(power, (17, 1))[radius : radius + count]
        percussion = ndimage.median_filter(power[radius : radius + count], (1, 13))
        mix = (harmonic + 1.0e-9) / (harmonic + percussion + 2.0e-9)
        mask = ndimage.gaussian_filter(mix, (0.8, 0.63)) * bass
        # A little spill is preferable to a hollow cymbal on a layer solo.
        result = (
            fft.irfft(z[radius : radius + count] * mask[:, None, :], axis=2)
            * w
            * (2 / 3)
        )
        for j, r in enumerate(result):
            start = (k + j) * hop
            out[start : start + window] += r.T
    lead = out[extra : extra + len(x)].astype(np.float64)
    # Share any tiny endpoint discrepancy smoothly between layers, leaving
    # their sum sample-for-sample identical even around an intro loop point.
    n = 192
    lead[-n:] += (lead[loop] - lead[-1]) * ramp(np.linspace(0, 1, n))[:, None]
    return (x - lead, lead)


def release(t, x):
    """Longer listening edition. Keep the written stop or mix a short out."""
    if t.key in ("minutes", "pocket", "socks"):
        return fade(x, 0.003, 0.48)
    return fade(
        x[round(t.lead * SR) :], 0.008, 240.0 * (4 if t.key != "wings" else 5) / t.bpm
    )


def album(index, t, x):
    path = RECORD / (f"{index:02} " + t.title + ".wav")
    write(path, adjust(release(t, x), -16.0))
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-i",
            path,
            "-map_metadata",
            "-1",
            "-c:a",
            "libmp3lame",
            "-q:a",
            "1",
            "-metadata",
            "album=Floor It! • Saturday Morning",
            "-metadata",
            "title=" + t.title,
            "-metadata",
            "track=" + str(index),
            path.with_suffix(".mp3"),
        ],
        check=True,
    )
    sp.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-xerror",
            "-i",
            path.with_suffix(".mp3"),
            "-f",
            "null",
            "-",
        ],
        check=True,
    )


def cue(index, t, review=False, album_too=False, dry=False):
    x = load(t)
    raw, loop, joins = assemble(t, x)
    y = adjust(raw, -17.15 if t.key != "minutes" else -18.3)
    print(
        t.title,
        round(len(y) / SR, 3),
        round(level(y), 2),
        round(db(np.max(abs(y))), 2),
        flush=True,
    )
    if album_too:
        album(index, t, x)
    if review:
        # Hear each edit from roughly a bar before to a bar after the join.
        demo = []
        for j in joins:
            to = j if j != len(y) else loop
            demo.append(
                fade(
                    np.concatenate([y[j - 2 * SR : j], y[to : to + 2 * SR]]), 0.12, 0.22
                )
            )
        write(AUDITION / (t.key + "-edits.wav"), np.concatenate(demo))
        write(AUDITION / (t.key + ".wav"), y)
    if dry:
        return
    stems = []
    d = parts(y, loop)
    total = np.zeros_like(y)
    for name, p in zip(("rhythm", "tune"), d, strict=True):
        assert np.isfinite(p).all() and np.max(np.abs(p)) < 1.0
        path = MUSIC / (t.key + "_" + name + ".wav")
        write(path, p)
        decoded = pcm(p).astype(float) / 32767.0
        total += decoded
        stems.append(
            dict(
                asset=str(path.relative_to(ASSETS)),
                sha256=digest(path),
                part=name,
                k_db=round(level(decoded), 2),
                join=round(
                    float(
                        np.max(abs(decoded[loop] - decoded[-1]))
                        / rms(np.diff(decoded, axis=0))
                    ),
                    3,
                ),
            )
        )
    delta = db(rms(total - y))
    assert delta < -90.0
    desc = MUSIC / (t.key + ".music.ron")
    layers = json.dumps([s["asset"].split("/")[-1] for s in stems])
    desc.write_text(f"Music(loop_from: {loop / SR:.9f}, layers: {layers})\n")
    return dict(
        name=t.title,
        cue=t.key,
        course=t.home,
        description=t.summary,
        bpm=t.bpm,
        assets=stems,
        frames=len(y),
        loop_from=loop,
        joins=joins,
        reconstruction_db=round(delta, 4),
        duration=round(len(y) / SR, 5),
        k_db=round(level(total), 2),
        peak_db=round(db(np.max(abs(total))), 2),
    )


def score(review=False, album_too=False, dry=False):
    records = [cue(i + 1, t, review, album_too, dry) for i, t in enumerate(SCORE)]
    if not dry:
        (ROOT / "evidence/score.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--review", action="store_true")
    p.add_argument("--album", action="store_true")
    p.add_argument("--dry", action="store_true")
    opts = p.parse_args()
    score(opts.review, opts.album, opts.dry)
