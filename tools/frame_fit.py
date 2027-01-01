"""Solve an honest perspective camera from the folded tray rim in the supplied painting.

Landmarks are in pixels at 1672 by 941. No source pixels enter the render.
"""

from scipy.optimize import least_squares
from workshop import *


def solve():
    targets = [
        (-1, -1, 1, 128, 121),
        (1, -1, 1, 1453, 17),
        (-1, 1, 1, 85, 817),
        (1, 1, 1, 1642, 667),
        (-1, 1, -1, 94, 914),
        (1, 1, -1, 1616, 771),
        (-1, -1, -1, 143, 214),
        (1, -1, -1, 1445, 139),
        (-1 / 3, 1, 1, 654, 765),
        (1 / 3, 1, 1, 1157, 717),
        (-1 / 3, -1, 0, 622, 165),
        (1 / 3, -1, 0, 1051, 141),
        (-1 / 3, 0, 0, 647, 429),
        (1 / 3, 0, 0, 1103, 401),
        (-1, 0, 0, 109, 467),
        (1, 0, 0, 1546, 368),
    ]

    def screen(x, p):
        yaw, alt, dist, cx, cy, f, halfdepth, rim, inner = x
        right = rot_y(yaw)[0]
        up = (rot_x(-alt) @ rot_y(yaw))[1]
        back = np.cross(right, up)
        return np.array([cx, cy]) + f * np.array([right @ p, -up @ p]) / (
            dist - back @ p
        )

    def loss(x):
        yaw, alt, dist, cx, cy, f, halfdepth, rim, inner = x
        return np.hstack(
            [
                screen(x, [6.135 * r, {-1: -0.14, 0: inner, 1: rim}[h], halfdepth * s])
                - [a, b]
                for r, s, h, a, b in targets
            ]
            + [[2 * (inner - 0.43), 4 * (rim - 0.91)]]
        )

    fit = least_squares(
        loss,
        [-0.115, 0.675, 23.0, 830.0, 500.0, 2431.0, 4.1, 0.94, 0.46],
        bounds=(
            [-0.31, 0.42, 14.0, 690.0, 370.0, 1510.0, 3.34, 0.62, 0.27],
            [0.1, 1.12, 45.0, 960.0, 610.0, 5450.0, 5.8, 1.64, 0.72],
        ),
    )
    print("camera", np.round(fit.x, 4), "rms", np.round(np.std(fit.fun), 2))
    print("residuals", np.rint(fit.fun[:-2]).astype(int).reshape(-1, 2).tolist())
    for i in range(6):
        x = (i % 3 - 1) * 4.09
        z = (i // 3 - 0.5) * fit.x[6]
        print(
            i,
            np.round(screen(fit.x, [x, 0.73, z]), 2),
            np.round(screen(fit.x, [x, 0.0, z]), 2),
        )


if __name__ == "__main__":
    solve()
