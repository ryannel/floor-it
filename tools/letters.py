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
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from shapely import Polygon, contains_xy, prepare

STUDIO = (Path(__file__).resolve().parents[3] / "thrum-studio").resolve()
font = TTFont(STUDIO / "engine/tests/crowd-2d-status/assets/type/Roboto-Regular.ttf")
glyphs = font.getGlyphSet()
cap = font["OS/2"].sCapHeight


class Pen(BasePen):
    def _moveTo(self, p):
        self.contours.append([p])

    def _lineTo(self, p):
        self.contours[-1].append(p)

    def _qCurveToOne(self, p, q):
        a = self.contours[-1][-1]
        for t in (0.25, 0.5, 0.75, 1.0):
            self._lineTo(
                tuple(
                    x * (1 - t) ** 2 + 2 * y * t * (1 - t) + z * t * t
                    for x, y, z in zip(a, p, q)
                )
            )


def glyph(code):
    g = glyphs[font.getBestCmap()[code]]
    pen = Pen(glyphs)
    pen.contours = []
    g.draw(pen)
    shape = Polygon()
    for loop in pen.contours:
        shape = shape.symmetric_difference(Polygon(loop).buffer(0))
    return g.width / cap, shape.buffer(27, join_style="mitre")


def build():
    with tempfile.TemporaryDirectory() as tmp:
        surfaces = Path(tmp) / "base.rgba"
        grove = (
            STUDIO / "world-builder/landscapes/factory/scripts/grove/surface-tiles.mjs"
        )
        receipt = subprocess.check_output(
            ["node", str(grove), "tools/tiles.json", str(surfaces)]
        )
        spec = json.loads(receipt)
        assert spec["side"] == 256 and spec["tiles"] == ["ripples", "cloud"]
        base = surfaces.read_bytes()
    # Six 4-by-4 sheets. White in the transparent margin keeps mips neutral.
    sheet = np.full((6, 256, 256, 4), 255, dtype=np.uint8)
    sheet[:, :, :, 3] = 0
    metrics = bytearray()
    for i, code in enumerate(range(32, 127)):
        advance, shape = glyph(code)
        if shape.is_empty:
            metrics += struct.pack("<5f", advance, 0, 0, 0, 0)
            continue
        x0, y0, x1, y1 = shape.bounds
        span = max(x1 - x0, y1 - y0) * (64 / 51)
        x0 = (x0 + x1 - span) / 2
        y1 = (y0 + y1 + span) / 2
        metrics += struct.pack(
            "<5f",
            advance,
            x0 / cap,
            1 - y1 / cap,
            span / cap,
            len(spec["tiles"]) + i // 16,
        )
        prepare(shape)
        u = (np.arange(256) + 0.5) * (span / 256)
        coverage = contains_xy(shape, x0 + u[None, :], y1 - u[:, None])
        x = i % 4 * 64
        y = (i // 4) % 4 * 64
        sheet[i // 16, y : y + 64, x : x + 64, 3] = (
            coverage.reshape(64, 4, 64, 4).mean(axis=(1, 3)) * 255
        ).round()
    Path("tools/surface-receipt.json").write_bytes(receipt)
    Path("src/surface.rgba").write_bytes(base + sheet.tobytes() + media())
    Path("src/letters.bin").write_bytes(metrics)


if __name__ == "__main__":
    build()
