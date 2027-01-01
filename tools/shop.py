"""Art direction shared by the toy box, toy vehicles, and their rooms."""

from workshop import *
from thrum_pipeline.asset.fabrication.forms import fillet, loft, tufts
from thrum_pipeline.asset.fabrication.materials import encode
from functools import lru_cache as memo
from PIL import Image, ImageFont, ImageDraw
import cv2
import random


def rgb(hex):
    if isinstance(hex, tuple):
        return hex
    return tuple((hex >> k) & 255 for k in (16, 8, 0))


def sw(name, colour, rough=0.52, metal=0.0, light=0.0, **maps):
    c = rgb(colour) if isinstance(colour, int) else colour
    return Finish(
        name, c, rough, metal, glow=tuple((v / 255) ** 2 * light for v in c), **maps
    )


def mix(a, b, x):
    if isinstance(a, int):
        a = rgb(a)
    if isinstance(b, int):
        b = rgb(b)
    x = np.asarray(x)
    return np.array(a) + (np.array(b, dtype=float) - a) * x[..., None]


def saturation(x):
    return np.clip(x, 0, 1)


def sign(p):
    return 1 if p >= 0 else -1


X, Y, Z = np.eye(3)


@memo(None)
def label(
    words,
    ink=0x20242A,
    back=None,
    size=128,
    roundel=False,
    slant=0.0,
    glow=0.0,
    weight=1 / 65,
):
    canvas = Image.new(
        "RGBA",
        (size, size),
        (255, 255, 255, 0) if back is None or roundel else rgb(back) + (255,),
    )
    pen = ImageDraw.Draw(canvas)
    if roundel:
        pen.ellipse(
            (1, 1, size - 2, size - 2),
            fill=rgb(back) + (255,),
            outline=(36, 40, 44, 255),
            width=max(1, size // 42),
        )
    font = ImageFont.truetype(
        str(STUDIO / "engine/tests/crowd-2d-status/assets/type/Roboto-Regular.ttf"),
        size,
    )
    left, top, right, bottom = font.getbbox(words)
    image = Image.new("L", (right - left + size // 9, bottom - top + size // 9))
    ImageDraw.Draw(image).text(
        (-left + size // 18, -top + size // 18),
        words,
        fill=255,
        font=font,
        stroke_width=max(1, int(size * weight)),
    )
    w, h = (int(size * 0.53), int(size * 0.75)) if roundel else (size, size)
    image = image.resize((w, h), Image.Resampling.LANCZOS)
    if slant:
        image = image.transform(
            (w, h),
            Image.Transform.AFFINE,
            (1, slant, -h * slant * 0.5, 0, 1, 0),
            Image.Resampling.BICUBIC,
        )
    canvas.paste(
        rgb(ink) + (255,),
        ((size - w) // 2, (size - h) // 2, (size + w) // 2, (size + h) // 2),
        image,
    )
    arr = np.array(canvas)
    return Finish(
        "Stamp " + words,
        roughness=0.45,
        diffuse=arr,
        mask=0.47,
        glow=(glow, glow, glow),
        emission=arr[:, :, :3] if glow else None,
    )


def decal(a, m, c, x, y):
    # x is right, y is up, seen from outside
    x = np.array(x) * 0.5
    y = np.array(y) * 0.5
    p = np.array([c - x + y, c + x + y, c + x - y, c - x - y])
    a.mesh(
        m,
        p,
        np.tile(unit(np.cross(x, y)), (4, 1)),
        [[0, 0], [1, 0], [1, 1], [0, 1]],
        [[0, 2, 1], [2, 0, 3]],
    )


def rounded(a, m, c, s, r=0.04, b=None, q=2, rep=None):
    fillet(a, m, c, s, min(min(s) * 0.47, r), steps=q, basis=b, repeat=rep)


def cyl(a, m, c, r, d, axis=Y, n=24):
    u = unit(axis) * d * 0.5
    a.bar(m, c - u, c + u, r, n)


def band(a, m, p, axis, r, depth, w, steps=24):
    a.revolve(
        m, p, [(0, r - w), (0, r), (depth, r), (depth, r - w), (0, r - w)], axis, steps
    )


def spoke(a, m, p, axis, r, d, steps=32):
    a.revolve(
        m,
        p,
        [
            (-d * 0.2, 0.00001),
            (-d * 0.2, r * 0.92),
            (0, r),
            (d * 0.8, r),
            (d, r * 0.92),
            (d, 0.00001),
        ],
        axis,
        steps,
    )


def line(a, m, pts, r=0.008, n=6):
    a.hose(m, pts, r, n)


def part(a, fn, c, axes, *args):
    b = Assembly("instance")
    fn(b, *args)
    a.join(b, c, axes)


# Imperfect lacquered metal. A different level of wear at a cut edge than inside a panel.
@memo(None)
def enamel(name, col, metal=0.38, rough=0.25, n=256, wear=1.0):
    d = scatter(n, 127, (5, 32, 89, 181))
    s = scatter(n, 541, (60, 120, 240))
    y, x = np.indices((n, n))
    edge = np.clip(
        1.0 - np.minimum.reduce([x, y, n - 1 - x, n - 1 - y]) / (n * 0.057), 0, 1
    )
    chips = saturation((d * 0.68 + s * 0.66 + edge * 0.68 - 2.7 / max(0.1, wear)) * 5.0)
    grey = mix(0x5C5148, 0xC0AD8E, saturation(0.43 + s * 0.23))
    paint = mix(
        np.array(rgb(col)) * (1.0 + d[..., None] * 0.026 + s[..., None] * 0.017),
        grey,
        chips,
    )
    orm = np.stack(
        [
            np.full_like(d, 255),
            saturation(0.82 + d * 0.073 + s * 0.043 + chips * 0.12) * 255,
            255 - chips * 30,
        ],
        -1,
    )
    return Finish(
        name,
        roughness=rough,
        metal=metal,
        diffuse=paint,
        orm=orm,
        normal=relief(d * 0.028 + s * 0.012 - chips * 0.45),
    )


@memo(None)
def textile(name, colour, n=256):
    d = scatter(n, 181, (5, 16, 24, 142))
    y, x = np.indices((n, n)) * tau / 6
    weave = 0.31 * np.sin(x) * np.sin(y) + 0.29 * np.cos(2 * x) + 0.3 * np.cos(2 * y)
    h = d * 0.18 + weave
    return Finish(
        name,
        rgb(colour),
        0.91,
        diffuse=np.repeat((231.0 + h * 30.0)[..., None], 3, axis=-1),
        normal=relief(h, 0.78),
    )


@memo(None)
def oak(seed, shade=0, n=512):
    # Quarter-sawn boards, pores and elongated highlights with two growth scales.
    rng = np.random.default_rng(seed)
    y, x = np.indices((n, n), dtype=np.float32) / n

    def field(w, h):
        return cv2.remap(
            rng.normal(size=(h, w)).astype(np.float32),
            x * w,
            y * h,
            cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_WRAP,
        )

    flow = x + 0.012 * field(4, 3) + 0.003 * field(9, 7)
    rings = np.sin(tau * (flow * 35 + 0.4 * field(24, 7)))
    lines = field(220, 18)
    grain = field(70, 6)
    pores = field(373, 136)
    tone = (
        0.49
        + 0.057 * field(9, 7)
        + 0.062 * field(14, 3)
        + 0.066 * grain
        + 0.076 * lines
        + 0.047 * pores
        + 0.042 * rings
        - 0.16 * np.maximum(0.0, lines - 1.2)
    )
    lo, hi = [
        (0x864221, 0xFFCF88),
        (0x994924, 0xFFDCA9),
        (0x713318, 0xE39C4F),
        (0xBBB2A4, 0xFFF3D9),
        (0x573018, 0xBD6E36),
    ][shade]
    paint = mix(lo, hi, saturation(tone))
    hn = 0.22 * lines + 0.085 * pores + 0.076 * rings
    orm = np.stack(
        [np.full_like(hn, 255), 205 - tone * 80 + 7 * pores, np.zeros_like(hn)], -1
    )
    return Finish(
        "Oak " + str(seed),
        roughness=0.46,
        diffuse=paint,
        normal=relief(hn, 0.34),
        orm=orm,
    )


metal = sw("Plated zinc", 0xC6CACC, 0.19, 0.91)
bright = sw("Brightwork", 0xFFF9EA, 0.15, 0.78)
black = sw("Axle", 0x1A161B, 0.41, 0.42)
coal = sw("Plastic", 0x191921, 0.4, 0.15)
shadow = sw("Undertray", 0x15141A, 0.88)
rubber = sw("Rubber", 0x26232A, 0.8, normal=relief(scatter(128, 18, (24, 91)), 0.13))
tan = sw("Elastic band", 0xF3B670, 0.68)
white = sw("Ivory trim", 0xFFF3CF, 0.3, 0.28)
signal = sw("Tail lamps", 0xFF1509, 0.18, 0.17, 0.62)
lens = sw("Lamps", 0xFFEAAA, 0.21, 0.15, 0.52)
glass = sw("Smoked glass", 0x453B38, 0.11, 0.73)
stone = sw("Seat stripe", 0x3E3542, 0.4)
red = sw("Vermeil", 0xD6280D, 0.36, 0.25)
aqua = enamel("Splash", 0x009EA7, 0.35, 0.245)
cherry = enamel("Scarlet", 0xC9220A, 0.41, 0.26)
yellow = enamel("Honey", 0xFFB505, 0.26, 0.23)
violet = enamel("Ube", 0x8826B0, 0.33, 0.31)
mint = sw("Mint", 0x8CDFB6, 0.26, 0.27)
orange = enamel("Poppy", 0xF95508, 0.47, 0.23)
pale = sw("Decal", 0xFFF7DF, 0.39, 0.09)
blue = enamel("Blue", 0x1265C7, 0.31, 0.26)
