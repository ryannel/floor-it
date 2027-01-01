"""Print the dry sound library. The source recordings are read locally, offline."""

import math
import numpy as np
from house_audio import house
from motors import engines, launch
from runninggear import wheels
from score import score
from soundkit import Library, SR, eq, ramp, time, unit


def circuits():
    """Two deliberately simple non-musical sounds, recognisable over a busy field."""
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
