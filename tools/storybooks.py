"""The books that the toys came out of. Printed boards, worn cloth and old paper."""

from functools import lru_cache
from random import Random

import cv2
import numpy as np
from PIL import Image

from shop import HOME, Finish, X, Y, Z, relief, rot_y, sw, part, rounded, rgb, pi
from thrum_pipeline.asset.fabrication.pressing import pressing
from woodtype import alphabet

# The same bedtime stories are acted out on the floor. A small off-register
# key plate, faded corners and brushed buckram link their disparate jackets.
STORIES = (
    ("Up with Pip", 0xAB3D22, 0xFBD051),
    ("Dottie and Pip", 0x256548, 0xF9D666),
    ("A Lift to the Moon", 0x224279, 0xF0B636),
    ("Room for Two", 0x25736D, 0xDB8A52),
    ("Read It Again", 0xAD3025, 0xC5DA83),
    ("Sailing Day", 0x244D84, 0xE66F38),
    ("One More Lap", 0xAA3524, 0xEBB430),
    ("Rain Again!", 0x405385, 0xE8B94A),
    ("All Aboard!", 0x0E635D, 0xE49B28),
)


@lru_cache(None)
def picture(i):
    # Cell margins leave the next illustration on the press sheet.
    with Image.open(HOME / "art/bedroom/bookclub.png") as im:
        w, h = im.size
        x, y = i % 3, i // 3
        return np.array(
            im.convert("RGB").crop(
                (
                    x * w // 3 + 4,
                    y * h // 3 + 5,
                    (x + 1) * w // 3 - 4,
                    (y + 1) * h // 3 - 5,
                )
            ),
            np.float32,
        )


@lru_cache(None)
def slug(title):
    row = []
    for c in title.upper():
        if c == " ":
            row.append(np.zeros((94, 33), dtype=np.float32))
            continue
        die = alphabet(c, 141)
        letter = np.clip(0.5 + die[23:117] * 139.0, 0, 1)
        cols = np.where(letter.max(0) > 0)[0]
        row.append(letter[:, cols[0] - 4 : cols[-1] + 4])
    return np.concatenate(row, 1)


def print_on(p, x, y, w, h, tint, words):
    area = p[y : y + h, x : x + w]
    mask = cv2.resize(slug(words), (w, h), interpolation=cv2.INTER_AREA)
    area += mask[..., None] * (np.array(rgb(tint)) - area)


@lru_cache(None)
def edition(i, part_name="cover"):
    words, ink, stripe = STORIES[i]
    cover = part_name == "cover"
    if part_name == "badge":
        data = picture(i)
        return Finish("Picture / " + words, diffuse=data, roughness=0.549, metal=0.071)
    w, h = (448, 568) if cover else (896, 112)
    p = np.zeros((h, w, 3), np.float32) + np.array(rgb(ink), np.float32)
    if cover:
        p[7:-7, 34:] *= 0.89
        p[10:-10, 37:-10] = rgb(stripe)
        p[13:-13, 40:-13] = rgb(ink)
        p[17:117, 46:-20] = [244, 221, 167]
        print_on(p, 54, 30, 366, 68, ink, words)
        p[113:546, 46:427] = rgb(stripe)
        p[116:543, 49:424] = rgb(0xEBDCB2)
        p[122:536, 54:419] = cv2.resize(
            picture(i), (365, 414), interpolation=cv2.INTER_AREA
        )
        p[:, 20:26] *= 0.677
        p[:, 27:32] *= 1.07
    else:
        p[3:7] = p[-7:-3] = rgb(stripe)
        for x in (100, 841):
            p[:, x : x + 6] = rgb(stripe)
            p[:, x + 10 : x + 13] = rgb(0xF1D9A6)
        p[19:94, 17:92] = cv2.resize(picture(i), (75, 75), interpolation=cv2.INTER_AREA)
        margin = max(9, (718 - len(words) * 51) // 2)
        print_on(p, 123 + margin, 21, 709 - 2 * margin, 69, 0xF9E9B8, words)
    return print_stock(
        ("Jacket / " if cover else "Binding / ") + words,
        p,
        0.558 if cover else 0.72,
        i + 2,
    )


def print_stock(title, paint, rough, seed):
    h, w = paint.shape[:2]
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[:h, :w].astype(np.float32)
    d = np.minimum.reduce((x, y, w - 1 - x, h - 1 - y))
    twill = 0.51 * np.sin(1.71 * y + 0.38 * np.sin(x * 0.17)) + 0.49 * np.cos(
        1.88 * x + np.sin(0.041 * y) * 0.814
    )
    fibre = rng.normal(size=(h, w)) + 0.936 * twill
    rubbed = cv2.GaussianBlur(rng.normal(size=(h, w)), (0, 0), 2.71)
    patch = np.clip(
        (0.615 + 0.23 * fibre + 2.35 * rubbed) * np.exp(-d / 4.15) + rubbed * 0.091,
        0,
        1,
    )
    dye = paint * np.clip(1.0 + 0.026 * fibre + 0.096 * rubbed, 0.615, 1.3)[..., None]
    dye += (np.array([216, 184, 147]) - dye) * patch[..., None]
    return Finish(
        title,
        roughness=rough,
        diffuse=dye,
        normal=relief(0.108 * fibre + 0.334 * patch, 0.538),
    )


@lru_cache(None)
def leaves():
    rng = np.random.default_rng(3745)
    y, x = np.mgrid[:128, :384]
    lines = rng.normal(size=(191, 1)).astype(np.float32)
    v = (
        1.0
        + 0.009 * rng.normal(size=y.shape)
        + 0.061 * lines[np.int32(y + 0.304 * np.sin(0.052 * x + y))][:, :, 0]
        - 0.11 * (y % 23 == 0)
    )
    return Finish(
        "Gathered leaves",
        roughness=0.934,
        diffuse=v[..., None] * np.array([246, 222, 182]),
        normal=relief(v, 1.06),
    )


@lru_cache(None)
def cloth(i):
    return sw("Cloth / " + STORIES[i][0], STORIES[i][1], 0.687)


def bound(a, x, h, z, i, front):
    # The book block sits inside the overhang of the cover. The hinge
    # rolls into the top board and the woven spine bulges between the two.
    m = cloth(i)
    lip = min(h * 0.128, x * 0.044, z * 0.026)
    for sign in (-1, 1):
        printed = {"top": edition(i)} if sign > 0 and front else {}
        pressing(
            a,
            m,
            sign * Y * (h - lip) * 0.5,
            (x, lip, z),
            lip * 0.429,
            prints=printed,
            steps=2,
        )
    inset = min(0.47 * lip + 0.049 * x, 0.141 * x)
    width = x - inset
    rounded(
        a,
        leaves(),
        -0.13 * inset * X,
        (width, h - 1.97 * lip, z - 0.88 * inset),
        lip * 0.249,
        q=2,
    )
    # Face outward towards -X. UV length runs from the foot to the
    # head as the book lies flat, title readable from the floor.
    t = np.linspace(0, pi, 17)
    xx = -x * 0.5 + lip * 0.48 - lip * (1.02 * np.sin(t) + 0.174 * np.sin(3 * t))
    yy = -(h - 0.24 * lip) * 0.5 * np.cos(t)
    rr = np.stack([xx, yy, np.zeros_like(xx)], axis=-1)
    q = np.stack([rr - 0.5 * z * Z, rr + 0.5 * z * Z], axis=1)
    uv = np.stack(np.meshgrid([0.0, 1.0], 1.0 - t / pi), axis=-1)
    a.grid(edition(i, "spine"), q, uv)
    for end in (-1, 1):
        edge = rr + end * Z * 0.499 * z
        core = edge.copy()
        core[:, 0] = -x * 0.5 + lip * 1.299
        a.grid(m, np.stack([edge, core]), flip=end > 0)
    for sign in (1.0, -1.0):
        # A subtle shadow below the stuck-down flyleaf.
        rounded(
            a,
            m,
            sign * Y * (0.5 * h - 1.07 * lip) - X * 0.046 * inset,
            (width - 0.154 * lip, 0.197 * lip, z - inset),
            0.063 * lip,
            q=1,
        )


def book(a, c, s, col, turn=0.0, *, front=True):
    x, h, z = s
    angle = turn
    if x > z:
        x, z = z, x
        angle += pi * 0.5
    part(a, bound, c, rot_y(angle), x, h, z, col % len(STORIES), front and x / z > 0.53)


def stack(a, x, z, y, w, d, n, seed):
    rng = Random(seed)
    start = rng.randrange(9)
    for i in range(n):
        h = y / n
        book(
            a,
            (x, h * (i + 0.5), z),
            (w, h, d),
            (start + i * 2) % 9,
            rng.uniform(-0.082, 0.082),
            front=i + 1 == n,
        )
