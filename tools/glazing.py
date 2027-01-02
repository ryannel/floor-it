"""Separate a movable panel's lenses for all three toy exporters."""

import numpy as np

from foundry import Assembly, pane
from thrum_pipeline.asset.fabrication.crown import pane_normals


def split(body, surface, name):
    """Press each little window as a whole, including strips at its edge."""
    part = Assembly(name)
    if surface not in body.parts:
        return part
    part.parts[surface] = body.parts.pop(surface)
    if surface != pane:
        return part
    ((_, (p, n, uv, faces)),) = part.batches()
    corners = faces.ravel()
    light = pane_normals(p[corners], n[corners], slope=0.204).astype(np.float32)
    # Share vertices wherever UVs and shading agree. Keep a second
    # normal on the reverse side if the designer supplied two faces.
    _, take, index = np.unique(
        np.column_stack((corners, light)),
        axis=0,
        return_index=True,
        return_inverse=True,
    )
    out = Assembly(name)
    base = corners[take]
    out.mesh(surface, p[base], light[take], uv[base], index.reshape(-1, 3))
    return out
