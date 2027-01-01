"""Parts the children have left in the way. +Y up, the duck looks down -Z.
The rounded apple and ball roll around their geometric centres. The duck's
origin stays on the waterline. The brass nozzle is 1.64 above the lawn.
"""

from rooms import (
    X,
    Y,
    Z,
    apple,
    ball,
    china,
    chrome,
    cord,
    cyl,
    duck,
    foam,
    hoop,
    line,
    pack,
    part,
    rose,
    rounded,
    sky_blue,
    sunny,
    sw,
)
from workshop import Assembly, cos, np, save, sin, tau


def loose_objects():
    a = Assembly("A rolling Pink Lady")
    # Keep the leaf separate from the stem and the contact point under the skin.
    part(a, apple, -Y * 0.977, np.eye(3), rose, 1.0)
    save(pack(a), "moving", "pinklady")

    a = Assembly("Paddling duckling")
    duck(a, sunny)
    save(pack(a), "moving", "duckling")

    a = Assembly("Inflatable beach ball")
    ball(a, np.zeros(3), 1.0)
    # Patch and the little circular plug a child uses to inflate it.
    cyl(a, china, Y, 0.106, 0.022, Y, 14)
    cyl(a, sky_blue, Y * 1.019, 0.066, 0.022, Y, 13)
    save(pack(a), "moving", "beachball")


def garden():
    """Vintage cast blue sprinkler, rubber hose, ferrules and brass fan."""
    a = Assembly("Mum's sprinkler")
    brass = sw("Cast brass", 0xFFA733, 0.211, 0.678)
    rubber = sw("Hose", 0x008058, 0.499, 0.084)
    for i in (-1, 1):
        rounded(a, sky_blue, (i * 0.57, 0.114, 0.0), (0.328, 0.29, 2.45), 0.108)
        rounded(a, chrome, (0.0, 0.25, i * 0.795), (1.45, 0.194, 0.28), 0.082)
    rounded(a, sky_blue, (0.0, 0.551, 0.0), (1.572, 0.664, 1.787), 0.214)
    for i in (-1, 1):
        for j in (-1, 1):
            cyl(a, chrome, (0.553 * i, 0.896, 0.62 * j), 0.075, 0.041, Y, 8)
    line(
        a,
        rubber,
        [
            (0.53, 0.49, 0.0),
            (1.63, 0.49, 0.0),
            (2.34, 0.18, -0.28),
            (3.53, 0.171, -0.85),
            (6.1, 0.185, -0.931),
            (8.44, 0.15, 0.726),
            (11.98, 0.17, 0.45),
            (15.58, 0.25, -2.61),
        ],
        0.151,
        11,
    )
    cyl(a, brass, X * 1.115 + Y * 0.49, 0.26, 0.818, X, 14)
    for j in range(6):
        hoop(
            a,
            chrome if j == 5 else brass,
            X * (0.808 + j * 0.122) + Y * 0.49,
            0.278,
            0.046,
            X,
            14,
            4,
        )
    cyl(a, brass, (0.0, 1.218, 0.0), 0.243, 0.898, Y, 14)
    for k in range(3):
        hoop(a, cord, (0.0, 0.956 + k * 0.158, 0.0), 0.25, 0.042, Y, 14, 4)
    rounded(a, brass, (0.0, 1.55, 0.0), (0.61, 0.43, 1.379), 0.12)
    for i in range(-2, 3):
        cyl(a, chrome, (-0.307, 1.64, i * 0.237), 0.101, 0.206, (-0.88, 0.474, 0.0), 9)
        cyl(a, cord, (-0.41, 1.693, i * 0.237), 0.057, 0.04, (-0.88, 0.474, 0.0), 9)
    save(pack(a), "moving", "sprinkler")


def prize():
    """A floating hoop of shiny gold stars. It has no solid crossbar."""
    a = Assembly("Gold foil")
    foil = sw("Shiny gold", 0xFF9F03, 0.188, 0.489, light=0.56)
    specular = sw("Glitter", 0xFFDF31, 0.287, 0.13, light=0.91)
    for i in range(12):
        t = i * tau / 12
        pos = 3.111 * (X * sin(t) + Y * cos(t))
        pts = []
        for j in range(10):
            ang = t + tau * j / 10
            pts.append(
                pos + (X * sin(ang) + Y * cos(ang)) * (0.407 if j % 2 == 0 else 0.203)
            )
        for j in range(10):
            u, v = pts[j], pts[(j + 1) % 10]
            for side in (-1, 1):
                p = pos + Z * side * 0.143
                f = np.array([[0, 1, 2]] if side < 0 else [[0, 2, 1]])
                points = np.asarray([u, v, p])
                normal = np.cross(points[f[0, 1]] - u, points[f[0, 2]] - u)
                normal /= np.linalg.norm(normal)
                a.mesh(
                    foil if j % 2 else specular,
                    points,
                    np.repeat(normal[None], 3, 0),
                    np.zeros((3, 2)),
                    f,
                )
        ang = t + tau / 24
        a.ball(foam, 3.111 * (X * sin(ang) + Y * cos(ang)), (0.086, 0.086, 0.086), 7, 4)
    save(pack(a), "moving", "goldring")


if __name__ == "__main__":
    loose_objects()
    garden()
    prize()
