"""Act 1 (0-3 s): four sparkling stars, drawn sharp.

The sketch opens with four bright stars breathing in the dark. Each
one is a small diamond core, four long cardinal rays and four
shorter diagonal rays, built from characters over a thin line so a
ray reads as a spike of light instead of a row of dots.
"""
from __future__ import annotations

from dataclasses import dataclass

from .. import palette
from ..engine.easing import pulse
from ..engine.image import FloatFrame, Grid

RAYS = ((1, 0), (0, 1), (1, 1), (1, -1))
DIAG = 0.62
SPAN = 150.0          # length of a cardinal ray in pixels


@dataclass
class Sparkle:
    col: float
    row: float
    scale: float
    phase: float
    hue: float = 0.0


def _ray_char(f: float) -> str:
    if f > 0.80:
        return "+"
    if f > 0.55:
        return "*"
    if f > 0.32:
        return ":"
    return "."


def ray(frame: FloatFrame, cx: float, cy: float, dx: float,
        dy: float, span: float, color, gain: float, grid):
    """One tapering ray: a line and cells, on the character grid."""
    if gain <= 0 or span <= 2:
        return 0
    tx, ty = cx + dx * span, cy + dy * span
    frame.line((cx, cy), (tx, ty), color, gain * 0.30, width=1.3)
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    drawn = 0
    step = 12.0
    n = int(span / step)
    for k in range(1, n + 1):
        f = 1.0 - k / (n + 1.0)
        a = gain * f ** 1.4
        if a < 0.05:
            continue
        gx = int(round((cx + dx * step * k) / cw)) * cw
        gy = int(round((cy + dy * step * k) / ch)) * ch
        frame.stamp(atlas.mask(_ray_char(f)), gx, gy, color, a)
        drawn += 1
    return drawn


def draw_sparkle(frame: FloatFrame, grid: Grid, s: Sparkle,
                 t: float, energy: float = 1.0) -> int:
    """Core, halo, eight rays and a diamond of dense characters."""
    if energy <= 0.01:
        return 0
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    breathe = 0.70 + 0.30 * pulse(t, 2.6, s.phase)
    size = s.scale * (0.55 + 0.45 * breathe)
    tint = palette.mix(palette.GOLD_WHITE, palette.TOPAZ,
                       0.28 + s.hue)
    cx = grid.cell_x(s.col) + cw / 2
    cy = grid.cell_y(s.row) + ch / 2
    core = energy * breathe

    # halo, then the light of the rays, then the characters on top
    frame.spot(cx, cy, 110 * size, 110 * size, palette.GOLD,
               0.16 * core, 2.6)
    frame.spot(cx, cy, 34 * size, 34 * size, palette.GOLD_LIGHT,
               0.28 * core, 2.2)

    drawn = 0
    for dx, dy in RAYS:
        flat = dx == 0 or dy == 0
        span = SPAN * (1.0 if flat else DIAG) * size
        for sgn in (1, -1):
            drawn += ray(frame, cx, cy, sgn * dx, sgn * dy, span,
                         tint, core, grid)

    # diamond core: a tight knot of dense characters reads as one
    # point
    frame.stamp(atlas.mask("@"), int(cx - cw // 2),
                int(cy - ch // 2), palette.GOLD_WHITE, core * 1.9)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        frame.stamp(atlas.mask("+"), int(cx + dx * cw - cw // 2),
                    int(cy + dy * ch - ch // 2), tint, core * 0.85)
        drawn += 1
    for dx, dy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        frame.stamp(atlas.mask("."), int(cx + dx * cw - cw // 2),
                    int(cy + dy * ch - ch // 2), tint, core * 0.45)
        drawn += 1
    return drawn + 1


def build_sparkles() -> list[Sparkle]:
    """Where the four stars hang, and how each one breathes."""
    return [
        Sparkle(col=44, row=21, scale=1.30, phase=0.0, hue=0.02),
        Sparkle(col=93, row=13, scale=1.00, phase=1.7, hue=-0.02),
        Sparkle(col=29, row=52, scale=0.90, phase=3.1, hue=0.05),
        Sparkle(col=100, row=45, scale=1.12, phase=4.6, hue=-0.04),
    ]


def draw_act1(frame: FloatFrame, grid: Grid, stars: list[Sparkle],
              t: float, t0: float = 0.0, dur: float = 3.0) -> dict:
    """Sparkle in, hold, then hand the stars over to the fall."""
    local = t - t0
    fade_in = min(1.0, max(0.0, local / 0.75)) ** 0.7
    out = min(1.0, max(0.0, (local - (dur - 0.65)) / 0.65))
    fade_out = 1.0 - 0.35 * out * out
    letters = 0
    for i, s in enumerate(stars):
        e = fade_in * fade_out * (0.85 + 0.15 * i)
        letters += draw_sparkle(frame, grid, s, t, energy=e)
    return {
        "letters": letters,
        "lights": len(stars),
        "progress": min(1.0, local / dur),
    }
