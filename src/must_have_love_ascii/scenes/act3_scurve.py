"""Act 3 (6–11 s) — the S-curve of brightening light.

The four streaks have landed; now a single ribbon of light runs along an S-shaped
path across the frame. Its head travels on easeInOut (slow out of the corner,
quick through the bend, slow into the last turn) and the whole ribbon brightens
as it goes — 밝아지는 easeInOut 빛 흐름. By the end the path is fully lit and the
light pools at the centre, ready to bloom into the tree.
"""
from __future__ import annotations

import math

import numpy as np

from .. import palette
from ..engine.easing import clamp01, ease_in_out_cubic, ease_out_cubic
from ..engine.image import FloatFrame, Grid

SAMPLES = 320


def s_curve(width: int, height: int, samples: int = SAMPLES) -> np.ndarray:
    """One full sine period across the frame: an unmistakable S."""
    u = np.linspace(0.0, 1.0, samples, dtype=np.float32)
    margin = width * 0.10
    x = margin + (width - 2 * margin) * u
    y = height * 0.52 - height * 0.30 * np.sin(u * math.tau - 0.35)
    return np.stack([x, y], axis=1)


def _char_for(b: float) -> str:
    if b > 0.86:
        return "@"
    if b > 0.66:
        return "#"
    if b > 0.5:
        return "*"
    if b > 0.34:
        return "+"
    if b > 0.2:
        return ":"
    return "."


def draw_act3(
    frame: FloatFrame,
    grid: Grid,
    t: float,
    t0: float = 6.0,
    dur: float = 5.0,
    brightness: float = 1.0,
) -> dict:
    local = clamp01((t - t0) / dur)
    eased = ease_in_out_cubic(local)
    path = s_curve(frame.width, frame.height)
    atlas = grid.atlas
    drawn = 0

    head = eased * (len(path) - 1)
    seen: set[tuple[int, int]] = set()
    # the ribbon keeps its light: already-travelled path glows behind the head
    for i in range(0, int(head) + 1):
        f = i / (len(path) - 1)
        travelled = 1.0 - (head - i) / max(1.0, head)
        energy = (0.30 + 0.95 * eased) * (0.40 + 0.70 * travelled)
        amp = energy * brightness
        if amp < 0.04:
            continue
        x, y = path[i]
        col = palette.mix(palette.GOLD, palette.GOLD_WHITE, min(1.0, 0.10 + energy * 0.8))
        gx, gy = int(x) // grid.atlas.cell_w, int(y) // grid.atlas.cell_h
        if (gx, gy) in seen:
            continue
        seen.add((gx, gy))
        frame.stamp(atlas.mask(_char_for(amp)), int(x), int(y), col, amp * 1.35)
        drawn += 1

    # comet tail + head
    head_i = int(head)
    for k in range(0, 26):
        idx = head_i - k * 3
        if idx < 0:
            break
        f = 1.0 - k / 26.0
        x, y = path[idx]
        amp = brightness * (0.5 + 1.0 * eased) * f * f
        frame.stamp(atlas.mask(_char_for(amp)), int(x), int(y), palette.mix(palette.GOLD_LIGHT, palette.GOLD_WHITE, f), amp * 1.2)
        drawn += 1

    if 0 <= head_i < len(path):
        x, y = path[head_i]
        core = brightness * (0.6 + 1.35 * eased)
        frame.disc(x, y + 6, 20.0 + 14.0 * eased, palette.GOLD_LIGHT, 0.08 * core, soft=20.0 + 14.0 * eased)
        frame.stamp(atlas.mask("*"), int(x), int(y), palette.GOLD_WHITE, core * 0.9)
        drawn += 1

    # the light gathers at the centre for the hand-over to the tree
    gather = ease_out_cubic(clamp01((local - 0.80) / 0.20))
    if gather > 0:
        cx, cy = frame.width * 0.5, frame.height * 0.72
        frame.disc(cx, cy, 90.0 + 220.0 * gather, palette.GOLD, 0.18 * gather, soft=180.0)
        for r in range(3, 16):
            a = gather * (1.0 - r / 16.0) * 0.8
            frame.stamp(atlas.mask(_char_for(a)), int(cx - r * 6), int(cy), palette.GOLD_WHITE, a)
            frame.stamp(atlas.mask(_char_for(a)), int(cx + r * 6), int(cy), palette.GOLD_WHITE, a)

    return {"letters": drawn, "lights": 1, "progress": local, "eased": eased}
