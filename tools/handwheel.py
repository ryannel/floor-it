"""One shared cockpit steering wheel. It replaces the tiny casting only in use."""

from foundry import *
from deliver import pack


def handwheel():
    a = Assembly("Leather, nickel and enamel")
    strop = sw("Ivory wrap", 0xFFE6A5, 0.39, 0.15)
    oxide = sw("Horn red", 0xD5170B, 0.25, 0.22)
    crest = sw("Race yellow", 0xFFBD00, 0.46, 0.12)
    centre = tau / 4
    # True round face normals. Keep continuous curvature across the crimp.
    angles = np.linspace(centre - 0.079, centre - 0.079 + tau, 45)
    angles[1] = centre + 0.079
    for j, (lo, hi) in enumerate(zip(angles, angles[1:])):
        q, w = np.meshgrid([lo, hi], np.linspace(0, tau, 9))
        r = 0.127 + (0.008 if j == 0 else 0)
        normal = np.stack(
            [np.cos(q) * np.cos(w), np.sin(q) * np.cos(w), np.sin(w)], axis=-1
        )
        p = np.stack([np.cos(q), np.sin(q), np.zeros_like(q)], axis=-1) + normal * r
        uv = np.stack([q * 0.83, w / tau], axis=-1)
        a.grid(crest if j == 0 else leather, p, uv, normal)
        if j == 0:
            continue
        # Thread crosses the inner lip, slightly in front of the hide.
        theta = (lo + hi) * 0.5
        u = X * cos(theta) + Y * sin(theta)
        t = np.cross(Z, u)
        decal(a, nick, 0.939 * u + Z * 0.121, t * 0.069 + u * 0.019, -u * 0.014)
    for i in range(3):
        q = tau * i / 3 + 0.5
        u = X * cos(q) + Y * sin(q)
        side = np.cross(Z, u)
        # Pressed aluminium with recessed black inserts and nickel collars.
        a.box(gunlight, u * 0.598, (0.704, 0.161, 0.067), [u, side, Z])
        for rad, width in ((0.497, 0.053), (0.661, 0.044), (0.79, 0.033)):
            p = u * rad + Z * 0.034
            stud(a, chrome, p, Z, width, 0.009, 8)
            stud(a, carpet, p + Z * 0.009, Z, width * 0.77, 0.0025, 8)
        stud(a, polished, u * 0.261 + Z * 0.111, Z, 0.031, 0.015, 6)
    turn(
        a,
        rim_black,
        [0, 0, 0],
        [
            (-0.109, 0.0),
            (-0.109, 0.258),
            (-0.067, 0.313),
            (0.077, 0.313),
            (0.114, 0.278),
            (0.114, 0.0),
        ],
        Z,
        20,
    )
    turn(a, chrome, [0, 0, 0], [(0.115, 0.217), (0.139, 0.204), (0.146, 0.182)], Z, 24)
    stud(a, oxide, Z * 0.12, Z, 0.202, 0.0265, 24)

    # The slanted F is enamel inlay. All six cars share this horn.
    def inlay(x, y, w, h):
        decal(a, chalk, X * x + Y * y + Z * 0.149, X * w, Y * h + X * h * 0.176)

    inlay(-0.038, 0, 0.065, 0.222)
    inlay(0.048, 0.087, 0.121, 0.05)
    inlay(0.017, 0.004, 0.09, 0.044)
    return a


if __name__ == "__main__":
    save(pack(handwheel()), "moving", "handwheel")
