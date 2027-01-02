# /// script
# dependencies = ["fonttools", "numpy", "shapely>=2.1", "Pillow"]
# ///
"""Pack Thrum Studio's procedural surfaces and anti-aliased cockpit lettering."""

import json
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np
from flow import media
from scrapbook import drawings
from screenprint import badge, enamel, gauge
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from shapely import Polygon, contains_xy, prepare

STUDIO = (Path(__file__).resolve().parents[3] / "thrum-studio").resolve()
FACE = STUDIO / "engine/tests/crowd-2d-status/assets/type/Roboto-Regular.ttf"
font = TTFont(FACE)
SIDE = 512
glyphs = font.getGlyphSet()
cap = font["OS/2"].sCapHeight


class Pen(BasePen):
    def _moveTo(self, p):
        self.contours.append([p])

    def _lineTo(self, p):
        self.contours[-1].append(p)

    def _qCurveToOne(self, p, q):
        a = self.contours[-1][-1]
        for t in np.arange(1, 9) / 8:
            self._lineTo(
                tuple(
                    x * (1 - t) ** 2 + 2 * y * t * (1 - t) + z * t * t
                    for x, y, z in zip(a, p, q)
                )
            )


def glyph(code, weight):
    g = glyphs[font.getBestCmap()[code]]
    pen = Pen(glyphs)
    pen.contours = []
    g.draw(pen)
    shape = Polygon()
    for loop in pen.contours:
        shape = shape.symmetric_difference(Polygon(loop).buffer(0))
    return g.width / cap, shape.buffer(weight, join_style="round")


def typecase(layer, rows, weight):
    # The display face has 128px cells, body copy has 84px cells.
    pitch = SIDE // rows
    cells = rows * rows
    count = (95 + cells - 1) // cells
    sheet = np.full((count, SIDE, SIDE, 4), 255, dtype=np.uint8)
    sheet[:, :, :, 3] = 0
    metrics = bytearray()
    for i, code in enumerate(range(32, 127)):
        advance, shape = glyph(code, weight)
        if shape.is_empty:
            metrics += struct.pack("<5f", advance, 0, 0, 0, 0)
            continue
        x0, y0, x1, y1 = shape.bounds
        span = max(x1 - x0, y1 - y0) * (pitch / (pitch - 16))
        x0 = (x0 + x1 - span) / 2
        y1 = (y0 + y1 + span) / 2
        metrics += struct.pack(
            "<5f",
            advance,
            x0 / cap,
            1 - y1 / cap,
            span / cap,
            layer + i // cells,
        )
        prepare(shape)
        u = (np.arange(pitch * 4) + 0.5) * (span / (pitch * 4))
        coverage = contains_xy(shape, x0 + u[None, :], y1 - u[:, None])
        x = i % rows * pitch
        y = (i // rows) % rows * pitch
        sheet[i // cells, y : y + pitch, x : x + pitch, 3] = (
            coverage.reshape(pitch, 4, pitch, 4).mean(axis=(1, 3)) * 255
        ).round()
    return sheet.tobytes(), metrics


def pictures():
    """Pack four illustrations per layer. Extrude opaque and transparent edges for mips."""
    sheet = np.empty((7, SIDE, SIDE, 4), dtype=np.uint8)
    tiles = list(drawings(248))
    assert len(tiles) == 28
    for i, data in enumerate(tiles):
        art = np.frombuffer(data, np.uint8).reshape((248, 248, 4))
        x = i % 2 * 256
        y = i // 2 % 2 * 256
        sheet[i // 4, y : y + 256, x : x + 256] = np.pad(
            art, ((4, 4), (4, 4), (0, 0)), mode="edge"
        )
    return sheet.tobytes()


def build():
    with tempfile.TemporaryDirectory() as tmp:
        surfaces = Path(tmp) / "base.rgba"
        grove = (
            STUDIO / "world-builder/landscapes/factory/scripts/grove/surface-tiles.mjs"
        )
        receipt = subprocess.check_output(
            ["node", str(grove.resolve()), "tools/tiles.json", str(surfaces)]
        )
        spec = json.loads(receipt)
        assert spec["side"] == SIDE and spec["tiles"] == ["ripples", "cloud"]
        base = surfaces.read_bytes()
    bold, heads = typecase(2, 4, 93)
    regular, body = typecase(25, 6, 34)
    # Keep the world effects at 8..17. The last four sheets go to the
    # large printed pieces that can fill a quarter of a UHD display.
    tiles = b"".join(
        (
            base,
            bold,
            media(SIDE),
            pictures(),
            regular,
            enamel(SIDE),
            gauge(FACE),
            *badge(FACE),
        )
    )
    assert len(tiles) == 32 * SIDE * SIDE * 4
    Path("tools/surface-receipt.json").write_bytes(receipt)
    Path("src/surface.rgba").write_bytes(tiles)
    Path("src/letters.bin").write_bytes(body + heads)


if __name__ == "__main__":
    build()
