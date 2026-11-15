"""Act 3 (6-11 s): a golden comet draws an S and the light grows.

One ribbon of royal gold runs an S curve across the frame. Its head
travels on easeInOutCubic: slow out of the first corner, quick
through the bend, slow into the last turn. The whole ribbon
brightens as it goes, so by the end the path is fully lit and the
light pools at the base, where the tree will grow from it.
"""
from __future__ import annotations

import math

import numpy as np

from .. import palette
from ..engine.easing import (clamp01, ease_in_out_cubic,
                             ease_out_cubic)
from ..engine.image import FloatFrame, Grid

SAMPLES = 360


def s_curve(width: int, height: int, samples: int = SAMPLES):
    """One full sine period across the frame: an unmistakable S."""
    u = np.linspace(0.0, 1.0, samples, dtype=np.float32)
    margin = width * 0.115
    x = margin + (width - 2 * margin) * u
    y = height * 0.54 - height * 0.29 * np.sin(u * math.tau - 0.35)
    return np.stack([x, y], axis=1)


def _char_for(b: float) -> str:
    if b > 1.25:
        return "@"
    if b > 0.95:
        return "#"
    if b > 0.70:
        return "*"
    if b > 0.46:
        return "+"
    if b > 0.26:
        return ":"
    return "."


def ghost_ribbon(frame: FloatFrame, grid: Grid, t: float,
                 gain: float = 0.35) -> int:
    """The S still glowing faintly while the tree comes up."""
    if gain <= 0:
        return 0
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    path = s_curve(frame.width, frame.height)
    drawn = 0
    for i in range(0, len(path), 2):
        x, y = path[i]
        a = gain * (0.35 + 0.65 * (i / len(path)))
        gx = int(x) // cw
        gy = int(y) // ch
        frame.stamp(atlas.mask(_char_for(a * 4.0)), gx * cw,
                    gy * ch, palette.GOLD_LIGHT, a)
        drawn += 1
    return drawn


def draw_act3(frame: FloatFrame, grid: Grid, t: float,
              t0: float = 6.0, dur: float = 5.0,
              brightness: float = 1.0) -> dict:
    """The comet: a lit path, a hot head, sparks, then a pool."""
    local = clamp01((t - t0) / dur)
    eased = ease_in_out_cubic(local)
    path = s_curve(frame.width, frame.height)
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    drawn = 0

    head = eased * (len(path) - 1)
    head_i = int(head)

    # the ribbon: the travelled path keeps its light, brightest at
    # the head
    for i in range(0, head_i + 1):
        behind = (head - i) / max(1.0, head)
        keep = 0.60 + 0.50 * (1.0 - behind)
        energy = (0.62 + 1.05 * eased) * keep
        amp = energy * brightness
        if amp < 0.05:
            continue
        x, y = path[i]
        if i > 0:
            px, py = path[i - 1]
            frame.line((px, py), (x, y), palette.GOLD,
                       0.12 + 0.12 * energy,
                       width=3.0 + 7.0 * energy)
        gx = int(x) // cw
        gy = int(y) // ch
        col = palette.mix(palette.GOLD, palette.GOLD_LIGHT,
                          min(1.0, 0.10 + energy * 0.55))
        frame.stamp(atlas.mask(_char_for(amp * 1.45)), gx * cw,
                    gy * ch, col, amp * 1.7)
        # a softer row either side thickens the ribbon into light
        frame.stamp(atlas.mask("."), gx * cw, (gy - 1) * ch,
                    palette.GOLD_LIGHT, amp * 0.35)
        frame.stamp(atlas.mask("."), gx * cw, (gy + 1) * ch,
                    palette.GOLD, amp * 0.30)
        drawn += 3

    # comet head: a white core, four short spikes, a warm halo
    hx, hy = path[head_i]
    core = brightness * (0.75 + 1.25 * eased)
    frame.spot(hx, hy, 130.0, 130.0, palette.GOLD,
               0.10 * core, 2.8)
    frame.spot(hx, hy, 34.0, 34.0, palette.GOLD_WHITE,
               0.34 * core, 2.0)
    frame.stamp(atlas.mask("@"), int(hx) - cw // 2,
                int(hy) - ch // 2, palette.GOLD_WHITE, core * 1.7)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for k in (1, 2, 3):
            a = core * (0.55 / k)
            frame.stamp(atlas.mask("+" if k < 3 else "."),
                        int(hx + dx * cw * k) - cw // 2,
                        int(hy + dy * ch * k) - ch // 2,
                        palette.GOLD_LIGHT, a)
            drawn += 1

    # sparks shed along the last stretch of the ribbon
    for k in range(1, 22):
        idx = head_i - k * 5
        if idx < 0:
            break
        x, y = path[idx]
        side = 1.0 if k % 2 else -1.0
        sx = x + side * (6.0 + 2.2 * k)
        sy = y + 4.0 + 1.6 * k
        a = brightness * (0.42 - k * 0.016)
        if a > 0.03:
            frame.stamp(atlas.mask("." if k % 3 else "+"),
                        int(sx) - cw // 2, int(sy) - ch // 2,
                        palette.GOLD_LIGHT, a)
            drawn += 1

    # the light gathers at the base for the hand-over to the tree
    gather = ease_out_cubic(clamp01((local - 0.74) / 0.26))
    if gather > 0:
        cx, cy = frame.width * 0.5, frame.height * 0.90
        frame.spot(cx, cy, 340.0 * gather, 110.0 * gather,
                   palette.GOLD, 0.20 * gather, 2.4)
        frame.spot(cx, cy - 10, 150.0 * gather, 60.0 * gather,
                   palette.GOLD_LIGHT, 0.16 * gather, 2.0)
        for k in range(26):
            ang = k * 2.399
            rr = 30.0 + 240.0 * ((k * 0.37) % 1.0) * gather
            rise = 210.0 * gather * ((k * 0.61) % 1.0)
            a = gather * (0.55 - 0.30 * (k % 5) / 5.0)
            frame.stamp(atlas.mask("+" if k % 3 else "."),
                        int(cx + math.cos(ang) * rr) - cw // 2,
                        int(cy - rise) - ch // 2,
                        palette.GOLD_WHITE, a)
            drawn += 1

    return {
        "letters": drawn,
        "lights": 1,
        "progress": local,
        "eased": eased,
    }
