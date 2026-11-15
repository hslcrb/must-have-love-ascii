"""Act 2 (3-6 s): the four stars fall as streaks of light.

Each star lets go and drops, speeding up as it goes, and drags a
tail behind it. The tail is sampled backwards in time from the same
motion curve, so it bends with the fall instead of sitting beside
it. The head stays white hot while the far end of the tail cools to
ice blue.
"""
from __future__ import annotations

import numpy as np

from .. import palette
from ..engine.easing import clamp01
from ..engine.image import FloatFrame, Grid
from .act1_stars import Sparkle

TAIL = 46
DT = 0.0115


def fall(p: float) -> float:
    """Gravity-ish ease: a slow release, then a fast drop."""
    return clamp01(p) ** 2.4


def spot_at(s: Sparkle, p: float, target_row: float,
            drift: float) -> tuple[float, float]:
    """Where the star is at progress ``p`` on its fall."""
    x = s.col + np.sin(p * 3.1 + s.phase) * 3.0 * drift
    y = s.row + (target_row - s.row) * fall(p)
    return float(x), float(y)


def _tail_char(f: float) -> str:
    if f > 0.84:
        return "+"
    if f > 0.62:
        return "*"
    if f > 0.42:
        return "x"
    if f > 0.22:
        return ":"
    return "."


def draw_act2(frame: FloatFrame, grid: Grid, stars: list[Sparkle],
              t: float, t0: float = 3.0, dur: float = 3.0,
              target_row: float = 70.0) -> dict:
    """Four falling stars with comet tails and a hot head."""
    local = (t - t0) / dur
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    drawn = 0
    for i, s in enumerate(stars):
        delay = 0.16 * (i % 4)
        p = clamp01((local - delay) / (1.0 - delay))
        if p <= 0.0:
            continue
        head_x, head_y = spot_at(s, p, target_row, 1.0)
        px = grid.cell_x(head_x) + cw / 2
        py = grid.cell_y(head_y) + ch / 2

        # tail: the same curve, sampled a little earlier in time
        prev = (px, py)
        for k in range(1, TAIL):
            f = 1.0 - k / TAIL
            tp = clamp01(p - k * DT)
            tx, ty = spot_at(s, tp, target_row, 1.0)
            x = grid.cell_x(tx) + cw / 2
            y = grid.cell_y(ty) + ch / 2
            frame.line(prev, (x, y), palette.GOLD,
                       0.045 + 0.05 * f, width=1.0 + 3.4 * f)
            prev = (x, y)
            a = (0.30 + 0.95 * f ** 2) * (0.55 + 0.45 * p)
            if a < 0.04:
                continue
            c = palette.mix(palette.AURORA_ICE,
                            palette.GOLD_WHITE, f ** 1.4)
            frame.stamp(atlas.mask(_tail_char(f)), int(x - cw // 2),
                        int(y - ch // 2), c, a)
            drawn += 1

        # head: white core, warm halo and a couple of sparks beside
        # it
        hot = 0.75 + 0.55 * (1.0 - p)
        frame.spot(px, py, 26.0, 26.0, palette.GOLD_LIGHT,
                   0.30 * hot, 2.2)
        frame.spot(px, py, 90.0, 90.0, palette.GOLD,
                   0.05 * hot, 2.8)
        frame.stamp(atlas.mask("@"), int(px - cw // 2),
                    int(py - ch // 2), palette.GOLD_WHITE,
                    hot * 1.6)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            gx = int(px + dx * cw * 0.8 - cw // 2)
            gy = int(py + dy * ch * 0.8 - ch // 2)
            frame.stamp(atlas.mask("+"), gx, gy,
                        palette.GOLD_LIGHT, hot * 0.55)
            drawn += 1
        drawn += 1
    return {
        "letters": drawn,
        "lights": len(stars),
        "progress": clamp01(local),
    }
