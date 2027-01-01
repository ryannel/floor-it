"""Offline sample editing for Floor It! All timecodes are in seconds, relative to the dry takes.
Keep deterministic PCM so the private source pack can be rebuilt with the studio environment.
"""

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
TAKES = ROOT / "art/audio/raw"
SR = 48_000


def pcm(data):
    return np.rint(np.clip(data, -1.0, 1.0) * 32767.0).astype("<i2")


def write(path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(path, SR, pcm(x))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def time(s):
    return np.arange(round(s * SR)) / SR


def db(amp):
    return 20 * np.log10(1.0e-10 + abs(amp))


def pow10(gain):
    return 10 ** (gain / 20.0)


def rms(x):
    return np.sqrt(np.mean(np.square(x)))


def eq(x, low=37.0, high=15500.0, n=2):
    if low <= 0:
        edge, kind = high, "lowpass"
    elif high >= SR / 2:
        edge, kind = low, "highpass"
    else:
        edge, kind = [low, high], "bandpass"
    return signal.sosfilt(
        signal.butter(n, edge, fs=SR, output="sos", btype=kind), x, axis=0
    )


def notch(x, frequency, width=2.0, depth=0.59):
    b, a = signal.iirnotch(frequency, width, fs=SR)
    return (1.0 - depth) * x + depth * signal.lfilter(b, a, x)


def weight(x):
    # BS.1770 K-weighting at 48 kHz. No programme gate for individual notes and transients.
    return signal.sosfilt(
        [
            [
                1.53512485958697,
                -2.69169618940638,
                1.19839281085285,
                1.0,
                -1.69065929318241,
                0.73248077421585,
            ],
            [1.0, -2.0, 1.0, 1.0, -1.99004745483398, 0.99007225036621],
        ],
        x,
        axis=0,
    )


def ramp(t):
    x = np.clip(t, 0.0, 1.0)
    return (3.0 - 2.0 * x) * x * x


def fade(x, start=0.001, end=0.041):
    gain = np.ones(len(x))
    a, b = min(round(start * SR), len(x)), min(round(end * SR), len(x))
    if a:
        gain[:a] *= ramp(np.linspace(0.0, 1.0, a))
    if b:
        gain[-b:] *= ramp(np.linspace(1.0, 0.0, b))
    return (x.T * gain).T


def pitch(x, speed):
    if speed == 1.0:
        return x
    # Anti-alias before shifting up.
    if speed > 1.09:
        x = eq(x, 0.0, 22050.0 / speed, 5)
    return np.interp(np.arange(0.0, len(x) - 1, speed), np.arange(len(x)), x)


@lru_cache(maxsize=7)
def raw(name):
    sr, x = wavfile.read(TAKES / (name + ".wav"))
    assert sr == SR and x.dtype == np.int16
    return (x.mean(1) if x.ndim == 2 else x.astype(float)) / 32768.0


def cut(name, a, b, speed=1.0, low=40.0, high=15800.0):
    x = raw(name)[round(a * SR) : round(b * SR)]
    assert len(x) > 600, (name, a, b)
    return eq(pitch(x, speed), low, high)


def unit(x):
    return x / max(1e-10, rms(x))


def mix(*clips):
    """Layer (time, relative gain, audio) on a common sample grid."""
    total = max(round(t * SR) + len(x) for t, _, x in clips)
    out = np.zeros(total)
    for t, amp, x in clips:
        j = round(t * SR)
        out[j : j + len(x)] += amp * x
    return out


def unbend(x, knots, target):
    # The instantaneous firing frequency of a rising take defines a new source clock.
    t = np.arange(len(x)) / SR
    knot, frequency = np.asarray(knots).T
    rate = np.interp(t, knot, frequency) / target
    if rate.min() < 0.86:
        x = eq(x, 0.0, 20200.0 * rate.min(), 5)
    phase = np.cumsum(rate)
    return np.interp(np.arange(phase[-1]), phase, x)


def settle(x, amount=0.57, window=0.16):
    e = np.sqrt(np.maximum(0.0, uniform_filter1d(x * x, size=round(SR * window))))
    return x * np.clip((rms(x) / (1.0e-9 + e)) ** amount, 0.50, 2.1)


def join(x, overlap=0.18, search=0.132):
    """Find a loudness-matched return with aligned harmonics, then crossfade over it.
    Keep the sample immediately after the tail as sample zero. This also survives
    fractional-pitch playback without padding or a fade to silence once per loop.
    """
    n = min(round(SR * overlap), len(x) // 4)
    d = min(round(SR * search), len(x) // 4)
    assert n > 256 and d > 0
    a = x[:n]
    tail = x[-n - d :]
    energies = np.cumsum(np.r_[0.0, tail * tail])
    energy = energies[n:] - energies[:-n]
    cross = signal.correlate(tail, a, mode="valid", method="fft")
    corr = cross / np.sqrt(np.dot(a, a) * energy + 1e-16)
    quality = corr - 0.27 * np.abs(np.log(np.maximum(1.0e-9, energy / np.dot(a, a))))
    # When possible choose a low instantaneous slope at the exact wrap.
    k = len(x) - n - d
    quality -= 0.039 * abs(np.diff(x[k - 1 : k + d + 1])) / max(rms(np.diff(x)), 1e-8)
    j = int(np.argmax(quality))
    end = k + j
    out = x[:end].copy()
    f = ramp(np.linspace(0.0, 1.0, n))
    g = np.sqrt(
        f * f + (1.0 - f) ** 2 + 2.0 * f * (1.0 - f) * np.clip(corr[j], -0.42, 1.0)
    )
    out[:n] = (x[end : end + n] * (1.0 - f) + a * f) / g
    return out


def stereo_join(x, overlap=0.82):
    # Both ears use the same cut. Hide the crossfade within a steady part of the room tone.
    n = round(SR * overlap)
    budget = min(round(0.328 * SR), len(x) // 6)
    assert len(x) > n * 2 + budget
    end = len(x) - n - budget
    deriv = np.linalg.norm(np.diff(x[end - 1 : end + budget], axis=0), axis=-1)
    end += int(np.argmin(deriv))
    out = x[:end].copy()
    f = ramp(np.linspace(0.0, 1.0, n))[:, None] * np.pi / 2.0
    out[:n] = np.sin(f) * x[:n] + np.cos(f) * x[end : end + n]
    return out


def transient(x, rise=0.0007, tail=0.042, threshold=-33.0, preroll=0.004):
    level = abs(x)
    i = np.flatnonzero(level >= level.max() * pow10(threshold))
    if not len(i):
        raise ValueError("silent take")
    return fade(
        x[max(0, i[0] - round(preroll * SR)) : min(len(x), i[-1] + round(0.115 * SR))],
        rise,
        tail,
    )


def master(x, loop, target):
    x = x - x.mean(axis=0) if loop else x
    z = weight(x)
    if loop:
        level = rms(z)
    else:
        block = min(len(x), 5760)
        level = np.sqrt(np.max(uniform_filter1d(z * z, size=block, mode="constant")))
    gain = min(pow10(target + 0.691) / (level + 1e-9), 1.27 / np.max(abs(x)))
    x = x * gain
    # Only round the loudest transients, preserving soft contact and engine texture.
    y = np.abs(x)
    return np.sign(x) * np.where(y > 0.59, 0.59 + 0.30 * np.tanh((y - 0.59) / 0.30), y)


class Library:
    def __init__(self, folder):
        self.folder = folder
        self.entries = {}

    def add(self, name, x, source, detail, loop=False, target=None, **params):
        assert name not in self.entries, name
        if loop and x.ndim == 2:
            x = stereo_join(x, **params)
        elif loop:
            x = join(settle(x), **params)
        else:
            x = transient(x, **params)
        x = master(x, loop, target if target else (-17.9 if loop else -13.1))
        assert np.all(np.isfinite(x)) and np.max(np.abs(x)) > 0.015, name
        path = ASSETS / self.folder / (name + ".wav")
        write(path, x)
        v = pcm(x).astype(float) / 32768.0
        rec = {
            "asset": str(path.relative_to(ASSETS)),
            "purpose": detail,
            "from": source,
            "loop": loop,
            "duration": round(len(v) / SR, 5),
            "peak_db": round(db(np.max(np.abs(v))), 2),
            "k_db": round(db(rms(weight(v))) - 0.691, 2),
            "sha256": digest(path),
        }
        if loop:
            rec["join_step"] = round(
                float(np.max(abs(v[-1] - v[0])) / rms(np.diff(v, axis=0))), 3
            )
        else:
            rec["onset_ms"] = round(np.argmax(abs(v) > np.max(abs(v)) * 0.04) / 48.0, 2)
        self.entries[name] = rec

    def save(self):
        path = ROOT / "evidence" / (self.folder + ".json")
        path.write_text(json.dumps(list(self.entries.values()), indent=2) + "\n")
        print(
            self.folder,
            len(self.entries),
            "stems,",
            round(sum(r["duration"] for r in self.entries.values()), 2),
            "seconds",
        )
