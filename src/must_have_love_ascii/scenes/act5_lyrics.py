"""Act 5 — the lyrics, drawn as ChosunGu-rasterised ASCII art.

Each block is one lyric card: two lines of ChosunGu, re-sampled into a fine
character grid, then animated with an effect that belongs to that part of the
song — gold glitter, a wave, sparkles, a rainbow shift. The tree stays behind
as a dim silhouette so the words have something to glow against.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .. import palette
from ..ascii_lyrics import Cell, TextRaster, draw_cells
from ..engine.easing import clamp01, ease_in_out_sine, ease_out_cubic
from ..engine.image import FloatFrame, Grid

EFFECTS = ("gold", "wave", "sparkle", "rainbow")


@dataclass
class LyricBlock:
    effect: str
    lines: list[str]
    colour: tuple[float, float, float] | None = None

    def __post_init__(self):
        if self.effect not in EFFECTS:
            raise ValueError(f"unknown lyric effect {self.effect!r}; pick one of {EFFECTS}")


@dataclass
class LyricSheet:
    blocks: list[LyricBlock] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> "LyricSheet":
        blocks: list[LyricBlock] = []
        effect = "gold"
        lines: list[str] = []
        for raw in Path(path).read_text(encoding="utf-8").splitlines():
            line = raw.rstrip()
            if line.startswith("#") or not line.strip():
                if lines:
                    blocks.append(LyricBlock(effect, lines))
                    lines = []
                continue
            if line.upper().startswith("PART "):
                if lines:
                    blocks.append(LyricBlock(effect, lines))
                    lines = []
                effect = line[5:].strip().lower() or "gold"
                continue
            lines.append(line.strip())
        if lines:
            blocks.append(LyricBlock(effect, lines))
        return cls(blocks)


def _hash01(a: int, b: int, c: float) -> float:
    v = math.sin(a * 12.9898 + b * 78.233 + c * 37.719) * 43758.5453
    return v - math.floor(v)


def _colour_fn(effect: str, t: float, gain_scale: float):
    if effect == "gold":
        def fn(cell: Cell, x01: float):
            tw = 0.78 + 0.32 * (0.5 + 0.5 * math.sin(t * 3.4 + x01 * 12.0 + cell.row * 0.6))
            base = palette.mix(palette.GOLD, palette.GOLD_LIGHT, min(1.0, cell.ink ** 0.8))
            return palette.scale(base, tw * gain_scale)

    elif effect == "wave":
        def fn(cell: Cell, x01: float):
            c = palette.mix(palette.GOLD, palette.AURORA_ICE, 0.18 + 0.14 * math.sin(t * 2.0 + x01 * 6.0))
            return palette.scale(c, (0.8 + 0.3 * cell.ink) * gain_scale)

    elif effect == "sparkle":
        def fn(cell: Cell, x01: float):
            h = _hash01(cell.col, cell.row, math.floor(t * 9.0) * 0.37)
            if h > 0.965:
                return palette.scale(palette.GOLD_WHITE, 2.1 * gain_scale)
            c = palette.mix(palette.GOLD, palette.AURORA_ROSE, 0.18)
            return palette.scale(c, (0.7 + 0.5 * cell.ink) * gain_scale)

    else:  # rainbow
        def fn(cell: Cell, x01: float):
            c = palette.wheel(x01 * 0.85 + t * 0.10 + cell.row * 0.015)
            c = palette.mix(c, palette.GOLD_WHITE, 0.22)
            return palette.scale(c, (0.85 + 0.5 * cell.ink) * gain_scale)

    return fn


def _dy_fn(effect: str, t: float):
    if effect != "wave":
        return None

    def fn(cell: Cell, x01: float) -> float:
        return 7.0 * math.sin(x01 * 9.0 - t * 2.6 + cell.row * 0.35)

    return fn


def draw_block(
    frame: FloatFrame,
    grid: Grid,
    raster: TextRaster,
    block: LyricBlock,
    t: float,
    *,
    t_local: float = 0.0,
    dur: float = 4.0,
    fade_in: float = 1.1,
    fade_out: float = 0.8,
    gain: float = 1.0,
    top: int = 690,
    line_gap: int = 26,
) -> dict:
    """Draw one two-line lyric card; returns telemetry."""
    if gain <= 0.0:
        return {"letters": 0}
    appear = ease_in_out_sine(clamp01(t_local / fade_in)) if fade_in > 0 else 1.0
    leave = 1.0 - ease_in_out_sine(clamp01((t_local - (dur - fade_out)) / fade_out)) if fade_out > 0 else 1.0
    alpha = appear * leave
    if alpha <= 0.0:
        return {"letters": 0}

    colour_fn = _colour_fn(block.effect, t, gain * alpha * 1.25)
    dy_fn = _dy_fn(block.effect, t)

    # Chunky, soft gold light behind the words (the 'royal gold light' staying on).
    frame.disc(frame.width * 0.5, top + 170, 330.0, palette.GOLD_DEEP, 0.16 * alpha, soft=300.0)
    frame.disc(frame.width * 0.5, top + 90, 170.0, palette.GOLD, 0.10 * alpha, soft=170.0)

    drawn = 0
    y = top
    for i, line in enumerate(block.lines):
        cells, (cols, rows) = raster.rasterize(line, size=84, max_width=1000)
        width_px = cols * raster.cell_w
        x0 = int((frame.width - width_px) * 0.5)
        line_delay = 0.22 * i
        local_reveal = clamp01((t_local - line_delay) / max(0.35, fade_in - 0.1))
        reveal = ease_out_cubic(local_reveal) * 1.05
        drawn += draw_cells(
            frame,
            grid,
            cells,
            x0,
            y,
            gain=1.0,
            color_fn=colour_fn,
            dy_fn=dy_fn,
            reveal=min(1.0, reveal),
        )
        y += rows * raster.cell_h + line_gap
    return {"letters": drawn, "alpha": alpha}


def draw_title(
    frame: FloatFrame,
    grid: Grid,
    raster: TextRaster,
    text: str,
    t: float,
    *,
    gain: float = 1.0,
    center_y: int = 520,
    size: int = 96,
    effect: str = "gold",
) -> dict:
    """A single big ASCII line — used for the closing title."""
    cells, (cols, rows) = raster.rasterize(text, size=size, max_width=1000)
    width_px = cols * raster.cell_w
    x0 = int((frame.width - width_px) * 0.5)
    y0 = center_y - rows * raster.cell_h // 2
    colour_fn = _colour_fn(effect, t, gain)
    n = draw_cells(frame, grid, cells, x0, y0, gain=1.0, color_fn=colour_fn)
    return {"letters": n}
