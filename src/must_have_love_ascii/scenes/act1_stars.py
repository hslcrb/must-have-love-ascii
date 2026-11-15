"""Act 1 (0–3 s) — four sparkling stars.

The sketch starts with four 별 반짝임: four four-point sparkles hanging in the dark,
breathing in and out. Each sparkle is a cross of characters whose rays shrink and
grow, with a bright core glyph and a soft halo underneath.
"""
from __future__ import annotations

import numpy as np

from .. import palette
from ..engine.easing import ease_in_out_sine, pulse
from ..engine.image import FloatFrame, Grid

RAYS = ((0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, 1), (-1, 1), (1, -1))


class Sparkle:
    def __init__(self, col: float, row: float, scale: float, phase: float, hue: float = 0.0):
        self.col = col
        self.row = row
        self.scale = scale
        self.phase = phase
        self.hue = hue

    def draw(self, frame: FloatFrame, grid: Grid, t: float, energy: float = 1.0, offset=(0.0, 0.0)) -> int:
        if energy <= 0.01:
            return 0
        atlas = grid.atlas
        cw, ch = grid.atlas.cell_w, grid.atlas.cell_h
        breathe = 0.72 + 0.28 * pulse(t, 2.4, self.phase)
        size = self.scale * (0.55 + 0.45 * breathe)
        col = palette.mix(palette.GOLD_WHITE, palette.hue_shift(palette.GOLD_LIGHT, self.hue), 0.45)
        cx = grid.cell_x(self.col) + offset[0]
        cy = grid.cell_y(self.row) + offset[1]

        drawn = 0
        core = 1.5 * energy * breathe
        frame.disc(cx + cw / 2, cy + ch / 2, 18 * size, palette.GOLD, 0.09 * energy * breathe, soft=18 * size)

        # a small knot of characters reads brighter than one glyph can
        frame.stamp(atlas.mask("@"), int(cx), int(cy), col, core)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            frame.stamp(atlas.mask("*"), int(cx + dx * cw), int(cy + dy * ch), col, core * 0.55)
            drawn += 1
        drawn += 1

        # four long rays, tapering: * near the core, + then . at the tip
        ray_len = 9.0 * size
        for i, (dx, dy) in enumerate(RAYS):
            length = ray_len * (1.0 if i < 4 else 0.55)
            for k in range(2, int(length) + 1):
                f = 1.0 - k / (length + 0.5)
                a = energy * breathe * f * f * (1.0 if i < 4 else 0.45)
                if a < 0.03:
                    continue
                ch_glyph = "*" if f > 0.55 else ("+" if f > 0.28 else ".")
                frame.stamp(atlas.mask(ch_glyph), int(cx + dx * k * cw), int(cy + dy * k * ch), col, a)
                drawn += 1
        return drawn


def build_sparkles() -> list[Sparkle]:
    return [
        Sparkle(col=44, row=20, scale=1.35, phase=0.0, hue=0.02),
        Sparkle(col=96, row=13, scale=0.95, phase=1.7, hue=-0.02),
        Sparkle(col=33, row=47, scale=0.85, phase=3.1, hue=0.05),
        Sparkle(col=104, row=44, scale=1.15, phase=4.6, hue=-0.04),
    ]


def draw_act1(frame: FloatFrame, grid: Grid, stars: list[Sparkle], t: float, t0: float = 0.0, dur: float = 3.0) -> dict:
    """0–3 s: sparkle in, hold, and hand over to the fall."""
    local = t - t0
    fade_in = ease_in_out_sine(min(1.0, local / 0.9))
    fade_out = 1.0 - 0.55 * ease_in_out_sine(min(1.0, max(0.0, (local - (dur - 0.7)) / 0.7)))
    letters = 0
    for i, s in enumerate(stars):
        e = fade_in * fade_out * (0.85 + 0.15 * i)
        letters += s.draw(frame, grid, t, energy=e)
    return {"letters": letters, "lights": len(stars), "progress": min(1.0, local / dur)}
