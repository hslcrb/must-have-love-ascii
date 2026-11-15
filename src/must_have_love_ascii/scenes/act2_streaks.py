"""Act 2 (3–6 s) — the stars fall as light streaks (별들이 빛줄기를 남기며 하강).

Each sparkle lets go and drops under gravity, leaving a tail of characters that
thins and cools as it lags behind. The fall speeds up (ease-in), which is what
makes the streak read as a shooting star rather than a slide.
"""
from __future__ import annotations

import numpy as np

from .. import palette
from ..engine.easing import clamp01, ease_in_cubic, ease_out_cubic
from ..engine.image import FloatFrame, Grid
from .act1_stars import Sparkle


def _tail_char(f: float) -> str:
    if f > 0.82:
        return "+"
    if f > 0.6:
        return "*"
    if f > 0.4:
        return "x"
    if f > 0.22:
        return ":"
    return "."


def draw_act2(
    frame: FloatFrame,
    grid: Grid,
    stars: list[Sparkle],
    t: float,
    t0: float = 3.0,
    dur: float = 3.0,
    target_row: float = 74.0,
) -> dict:
    local = clamp01((t - t0) / dur)
    atlas = grid.atlas
    drawn = 0
    for i, s in enumerate(stars):
        delay = 0.10 * i
        p = clamp01((local - delay) / (1.0 - delay))
        fall = ease_in_cubic(p)
        # slight sideways drift so the four streaks do not look parallel-stamped
        drift = np.sin(p * 3.0 + s.phase) * 2.4
        col = s.col + drift
        row = s.row + (target_row - s.row) * fall
        head_gain = 0.85 * (0.55 + 0.45 * (1.0 - p))

        # tail: sample behind the head, cooling off
        for k in range(0, 44):
            tp = clamp01(p - k * 0.011)
            trow = s.row + (target_row - s.row) * ease_in_cubic(tp)
            tcol = s.col + np.sin(tp * 3.0 + s.phase) * 2.4
            f = 1.0 - k / 44.0
            a = head_gain * (0.45 + 0.75 * f) * 0.95
            if a < 0.03:
                continue
            c = palette.mix(palette.AURORA_ICE, palette.GOLD_WHITE, f)
            frame.stamp(
                atlas.mask(_tail_char(f)),
                grid.cell_x(tcol),
                grid.cell_y(trow),
                c,
                a * (0.6 if k else 1.0),
            )
            drawn += 1

        # head flash + halo
        frame.disc(grid.cell_x(col) + 4, grid.cell_y(row) + 8, 16.0, palette.GOLD_LIGHT, 0.07 * head_gain, soft=16.0)
        frame.stamp(atlas.mask("*"), grid.cell_x(col), grid.cell_y(row), palette.GOLD_WHITE, head_gain * 0.95)
        drawn += 1

    return {"letters": drawn, "lights": len(stars), "progress": local}
