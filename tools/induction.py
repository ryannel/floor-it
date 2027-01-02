"""Tune each exhaust by modelling pressure pulses at the collector."""

from scipy import signal
from scipy.ndimage import gaussian_filter1d
from soundkit import SR, cut, eq, np, unit

# Per-cylinder contribution at the close mic and extra path from each
# primary to the collector in milliseconds. One complete four-stroke cycle.
TUBES = [
    ([1.00, 0.47, 0.86, 0.54], [0.06, 0.19, 0.15, 0.35]),
    ([1.00, 0.34, 0.61, 0.72, 0.26, 0.52], [0.08, 0.46, 0.66, 0.03, 0.52, 0.62]),
    ([1.0, 0.51, 0.64, 0.98, 0.69, 0.38], [0.19, 0.25, 0.23, 0.06, 0.10, 0.27]),
    (
        [1.0, 0.27, 0.85, 0.98, 0.21, 0.97, 0.18, 0.27],
        [0.02, 0.52, 0.09, 0.04, 0.57, 0.07, 0.61, 0.54],
    ),
    (
        [1.0, 0.61, 0.39, 0.66, 0.93, 0.58, 0.37, 0.73],
        [0.03, 0.22, 0.33, 0.15, 0.01, 0.25, 0.34, 0.18],
    ),
    ([1.0, 0.55, 0.29, 0.88, 0.79, 0.42], [0.46, 0.0, 0.37, 0.56, 0.01, 0.26]),
]


def resonator(x, hz, q=1.7):
    b, a = signal.iirpeak(hz, q, fs=SR)
    return unit(signal.lfilter(b, a, x))


def exhaust(i, j, n, speed):
    random = np.random.default_rng(4137 + i * 391 + j * 61)
    strength, arrival = TUBES[i]
    n = n + SR // 4
    period = 120 / speed * SR / len(strength)
    count = int(n / period) + 1
    # Combustion is irregular at idle and steadier when pulling.
    rate = np.cumsum(
        period * (1.0 + random.normal(0.0, (0.046, 0.044, 0.036, 0.03)[j], count))
    )
    t = rate + np.resize(arrival, count) * SR / 1000
    spark = np.zeros(n)
    impulses = np.resize(strength, count) * (
        1.0 + random.normal(0.0, [0.36, 0.41, 0.42, 0.4][j], count)
    )
    at = t.astype(int)
    frac = t - at
    ok = at + 1 < n
    spark[at[ok]] = impulses[ok] * (1 - frac[ok])
    spark[at[ok] + 1] = impulses[ok] * frac[ok]
    # At exhaust opening a steep pressure front is followed by a low
    # pressure wave and reflections in the primaries. Air starts turbulent.
    length = [0.89, 1.3, 0.73, 1.66, 0.814, 0.998][i]
    low = [109, 96, 138, 88, 121, 94][i]
    tap = np.arange(round(SR * 0.046)) / SR

    def pop(t):
        up = np.maximum(t, 0.0)
        return (np.exp(-up / 0.0019) - np.exp(-up / 0.000161)) - 0.412 * (
            np.exp(-up / 0.0046) - np.exp(-up / 0.00155)
        )

    dt = 2 * length / 530.0
    pressure = (
        pop(tap)
        - 0.52 * pop(tap - dt)
        + 0.24 * pop(tap - 2.03 * dt)
        - 0.08 * pop(tap - 3 * dt)
    )
    stream = unit(signal.oaconvolve(spark, pressure)[:n])
    blast = unit(
        eq(random.normal(size=n), 130.0, 4600.0) * (0.44 + abs(stream) ** 0.73)
    )
    damp = eq(stream + 0.38 * blast, 46.0, 2900.0)
    floor = resonator(damp, low, 1.39)
    hiss = unit(eq(random.normal(size=n), 68, 620.0, 3))
    roil = unit(eq(hiss * (0.19 + abs(stream) ** 1.4), 56, 420, 2))
    bell = resonator(damp, low * 1.68, 1.21)
    bark = resonator(damp + 0.36 * blast, low * 3.15, 1.65)
    crunch = unit(eq(blast, 615.0, 7300.0))
    pipe = (
        0.76
        * np.tanh(
            0.84 * floor + 0.77 * bell + 0.54 * bark + 0.51 * damp + 0.13 + 0.6 * roil
        )
        + 0.17 * roil
        + 0.16 * stream
    )
    return unit(eq(pipe, 38.0, 4700.0))[SR // 4 :], crunch[SR // 4 :]


def spread(x):
    # A distant microphone can overstate one sustained order. Keep the
    # moving rasp around it while taking the peak off the narrow whistle.
    f, p = signal.welch(x, fs=SR, nperseg=6144)
    shape = gaussian_filter1d(p, 1.5)
    body = gaussian_filter1d(p, 11.0)
    gain = np.minimum(1.0, np.power((body + 1e-14) / (shape + 1e-14), 0.88))
    freq = np.fft.rfftfreq(len(x), 1.0 / SR)
    return np.fft.irfft(np.fft.rfft(x) * np.interp(freq, f, gain), n=len(x))


def body(i, j, take, rpm):
    x = unit(take)
    y = spread(x)
    pressure, air = exhaust(i, j, len(x), rpm)
    breath = unit(eq(y, 338, 5700.0, 2))
    clean = unit(eq(y, 53.0, 2561.0, 2))
    # Each toy has its own balance of intake, bark and collector.
    nose, bark, bass, ragged, rasp = [
        (0.37, 0.278, 1.08, 0.085, 0.064),
        (0.53, 0.256, 1.14, 0.074, 0.081),
        (0.59, 0.418, 0.963, 0.136, 0.049),
        (0.62, 0.209, 1.11, 0.116, 0.138),
        (0.47, 0.354, 1.0, 0.112, 0.034),
        (0.69, 0.286, 0.94, 0.096, 0.134),
    ][i]
    # Retain the individual dry idle chatter. Bring the pipes forward
    # once the valves are open and the crank comes off its stop.
    close = nose * clean + bark * breath + bass * pressure + ragged * air + rasp * x
    return 0.69 * close + 0.54 * x if j == 0 else close


def open_throttle(i):
    carriers = [
        ("intake", 4.64, 7.86, 1.14),
        ("ignition", 9.16, 12.37, 0.86),
        ("headers", 13.1, 16.91, 1.128),
        ("intake", 4.55, 7.5, 0.75),
        ("headers", 12.81, 15.92, 1.027),
        ("intake", 4.48, 7.9, 0.99),
    ]
    y = spread(cut(*carriers[i], low=57, high=7800))
    throaty = unit(eq(y, 67, 595, 2))
    bark = unit(eq(y, 437, 2106, 2))
    grit = unit(eq(y, 1581, 6400, 2))
    x = unit(throaty + 0.59 * bark + 0.26 * grit)
    return unit(0.49 * x + np.tanh(0.98 * x)), carriers[i][0]
