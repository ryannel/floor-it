"""Print the dry sound library. The source recordings are read locally, offline."""

import math
import numpy as np
from house_audio import house
from motors import engines, launch
from runninggear import wheels
from score import score
from soundkit import Library, SR, eq, mix, ramp, time, unit


def circuits():
    """Deliberately simple non-musical sounds, recognisable over a busy field."""
    bank = Library("sounds")
    tau = math.tau
    rng = np.random.default_rng(20261230)

    def noise(t, low, high):
        return unit(eq(rng.standard_normal(len(t)), low, high))

    t = time(0.426)
    contact = noise(t, 340.0, 4210.0) * np.exp(-t / 0.0084)
    speaker = 0.79 * np.sin(t * tau * 561.0) + 0.264 * np.sin(t * tau * 1312.0)
    beep = ramp(t / 0.002) * (speaker * np.exp(-t / 0.13) + 0.269 * contact)
    bank.add("count", beep, "circuit", "Toy countdown speaker")
    t = time(0.685)
    freq = 154.0 + 667.0 * ramp(t / 0.504)
    air = 0.521 * noise(t, 341.0, 3177.0) + 0.376 * noise(t, 91.0, 251.0)
    lift = 0.324 * np.sin(np.cumsum(freq) * tau / SR)
    bank.add(
        "zip",
        (air + lift) * ramp(t / 0.059) * np.exp(-t / 0.234),
        "circuit",
        "Air lifts off a ramp",
        preroll=0.002,
    )
    # Let the launch signal outlast one tick of the tiny speaker.
    # A relay closes, a spring gate snaps open and the PA sustains.
    # Step the shallow pitch sag from elapsed time so its octave stays
    # stable across playback rates. No sequenced notes are involved.
    t = time(0.82)
    f = 995.0 + 34.0 * np.exp(-t / 0.021) - 5.0 * t
    phase = np.cumsum(f) * tau / SR
    body = np.tanh(
        1.37 * np.sin(phase) + 0.203 * np.sin(2.0 * phase) + 0.097 * np.sin(3.0 * phase)
    )
    speaker = (
        (body + 0.19 * np.sin(phase * 1.003))
        * ramp(t / 0.004)
        * (1.0 - ramp((t - 0.166) / 0.31))
        * np.exp(-t / 0.63)
    )
    coil = 0.46 * noise(t, 384.0, 5500.0) * np.exp(-t / 0.018)
    air = 0.236 * noise(t, 94.0, 607.0) * ramp(t / 0.022) * np.exp(-t / 0.122)
    thump = (
        1.47
        * np.sin(tau * (64.0 * t + 1.6 * (1.0 - np.exp(-t / 0.021))))
        * np.exp(-t / 0.097)
    )
    bank.add(
        "green",
        mix(
            (0.0, 1.0, speaker + coil + air + thump),
            (0.092, 0.154, speaker),
            (0.161, 0.071, speaker),
        ),
        "circuit",
        "Starting gate and sustained green signal",
    )
    bank.save()


if __name__ == "__main__":
    drives = Library("motors")
    engines(drives)
    launch(drives)
    drives.save()
    wheels()
    house()
    circuits()
    score()
