"""Act 5: the lyrics, drawn as ChosunGu characters.

Each block is one lyric card. The lines are short, four to six
syllables, set large in ChosunGu and re-sampled onto a fine
character grid, so the Hangul strokes become rows of block shades
that still read as letters. Every card has its own motion: gold
glitter, a wave, sparkles or a rainbow.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

from .. import palette
from ..ascii_lyrics import Cell, TextRaster, draw_cells
from ..engine.easing import (clamp01, ease_in_out_sine,
                             ease_out_cubic)
from ..engine.image import FloatFrame, Grid

EFFECTS = ("gold", "wave", "sparkle", "rainbow")
SAFE = 88          # px kept clear on each side of the frame
MAX_CHARS = 6      # syllables per line


@dataclass
class LyricBlock:
    effect: str
    lines: list[str]
    colour: tuple[float, float, float] | None = None

    def __post_init__(self):
        if self.effect not in EFFECTS:
            raise ValueError(f"bad lyric effect {self.effect!r}")


@dataclass
class LyricSheet:
    blocks: list[LyricBlock] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> "LyricSheet":
        blocks: list[LyricBlock] = []
        effect = "gold"
        lines: list[str] = []
        text = Path(path).read_text(encoding="utf-8")
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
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
            lines.append(line)
        if lines:
            blocks.append(LyricBlock(effect, lines))
        return cls(blocks)


def wrap(text: str, limit: int = MAX_CHARS) -> list[str]:
    """Break a line into short lines of at most limit syllables.

    Hangul is counted without spaces, Latin words stay whole
    and only splits once it grows past ten letters.
    """
    hangul = any("\uac00" <= ch <= "\ud7a3" for ch in text)
    limit = limit if hangul else 10

    def width(s: str) -> int:
        return len([c for c in s if not c.isspace()])

    out: list[str] = []
    cur = ""
    for word in text.split():
        piece = word
        while width(piece) > limit:
            if cur:
                out.append(cur)
                cur = ""
            out.append(piece[:limit])
            piece = piece[limit:]
        if not piece:
            continue
        if not cur:
            cur = piece
        elif width(cur) + width(piece) <= limit:
            cur = cur + " " + piece
        else:
            out.append(cur)
            cur = piece
    if cur:
        out.append(cur)
    return out or [text]


def _hash01(a: int, b: int, c: float) -> float:
    v = math.sin(a * 12.9898 + b * 78.233 + c * 37.719) * 43758.5453
    return v - math.floor(v)


def _colour_fn(effect: str, t: float, scale: float):
    """A colour function per card: warm gold by default."""
    if effect == "gold":
        def fn(cell: Cell, x01: float):
            tw = 0.80 + 0.30 * (0.5 + 0.5 * math.sin(
                t * 3.0 + x01 * 11.0 + cell.row * 0.55))
            base = palette.mix(palette.GOLD, palette.GOLD_LIGHT,
                               min(0.62, 0.10 + cell.ink * 0.55))
            return palette.scale(base, tw * scale)

    elif effect == "wave":
        def fn(cell: Cell, x01: float):
            k = 0.5 + 0.5 * math.sin(t * 2.1 + x01 * 5.5)
            c = palette.mix(palette.GOLD_LIGHT, palette.AURORA_ICE,
                            0.16 * k)
            boost = 0.80 + 0.45 * cell.ink
            return palette.scale(c, boost * scale)

    elif effect == "sparkle":
        def fn(cell: Cell, x01: float):
            clock = math.floor(t * 8.0) * 0.37
            h = _hash01(cell.col, cell.row, clock)
            if h > 0.955:
                flash = palette.GOLD_WHITE
                return palette.scale(flash, 2.2 * scale)
            c = palette.mix(palette.GOLD, palette.GOLD_ROSE,
                            0.14 + 0.16 * math.sin(t * 2.4))
            boost = 0.76 + 0.55 * cell.ink
            return palette.scale(c, boost * scale)

    else:  # rainbow, still allowed to lean royal gold
        def fn(cell: Cell, x01: float):
            pos = x01 * 0.55 + t * 0.09 + cell.row * 0.02
            c = palette.wheel(pos)
            c = palette.mix(palette.GOLD_LIGHT, c, 0.34)
            return palette.scale(c, (0.82 + 0.5 * cell.ink) * scale)

    return fn


def _dy_fn(effect: str, t: float):
    if effect != "wave":
        return None

    def fn(cell: Cell, x01: float) -> float:
        return 6.0 * math.sin(x01 * 7.0 - t * 2.4 + cell.row * 0.30)

    return fn


def layout(raster: TextRaster, lines: list[str], width: int,
           top_size: int = 168) -> int:
    """Pick one size so no line can reach the frame edge."""
    room = width - 2 * SAFE
    size = top_size
    for line in lines:
        size = min(size, raster.fit_size(line, room, top_size, 44))
    return size


def draw_block(frame: FloatFrame, grid: Grid, raster: TextRaster,
               block: LyricBlock, t: float, *, t_local: float = 0.0,
               dur: float = 4.8, fade_in: float = 0.22,
               fade_out: float = 0.35, gain: float = 1.0,
               top: int = 700, line_gap: int = 30,
               line_step: float = 2.4) -> dict:
    """Draw one card, centred, inside the safe area."""
    if gain <= 0.0:
        return {"letters": 0}
    appear = ease_in_out_sine(clamp01(t_local / fade_in))
    leave = 1.0 - ease_in_out_sine(
        clamp01((t_local - (dur - fade_out)) / fade_out))
    alpha = appear * leave
    if alpha <= 0.0:
        return {"letters": 0}

    lines: list[str] = []
    for line in block.lines:
        lines.extend(wrap(line))
    size = layout(raster, lines, frame.width)
    colour = _colour_fn(block.effect, t, gain * alpha * 1.30)
    dy_fn = _dy_fn(block.effect, t)

    # measure the whole card so it can be centred vertically as one
    # block
    card = []
    total_h = 0
    for line in lines:
        cells, (cols, rows) = raster.rasterize(line, size=size,
            max_width=frame.width)
        card.append((cells, cols * raster.cell_w, rows))
        total_h += rows * raster.cell_h + line_gap
    total_h -= line_gap
    y = int(top - total_h * 0.5)

    # the glow breathes with the bar, so the card lands on the beat
    beat = 1.0 + 0.18 * math.exp(-3.2 * (t % line_step))
    frame.spot(frame.width * 0.5, top, 420.0, total_h * 0.75,
               palette.GOLD, 0.11 * alpha * beat, 2.2)
    frame.spot(frame.width * 0.5, top, 210.0, total_h * 0.42,
               palette.GOLD_LIGHT, 0.07 * alpha * beat, 2.2)

    # a line lands on every bar; the block slides down half a row
    # while only one line is up, so the words stay centred
    reveals = []
    for i in range(len(card)):
        step = clamp01((t_local - i * line_step) / 0.30)
        reveals.append(min(1.0, ease_out_cubic(step) * 1.06))
    row_h = card[0][2] * raster.cell_h + line_gap
    shift = 0.0
    if len(card) > 1:
        shift = row_h * 0.5 * (1.0 - reveals[1])
    y = int(top - total_h * 0.5 + shift)

    drawn = 0
    for i, (cells, w, rows) in enumerate(card):
        x0 = max(SAFE, int(round((frame.width - w) * 0.5)))
        drawn += draw_cells(frame, grid, cells, x0, y, gain=1.0,
                            color_fn=colour, dy_fn=dy_fn,
                            reveal=reveals[i])
        y += rows * raster.cell_h + line_gap
    return {"letters": drawn, "alpha": alpha, "size": size}


def draw_title(frame: FloatFrame, grid: Grid, raster: TextRaster,
               lines: list[str], t: float, *, gain: float = 1.0,
               center_y: int = 880, top_size: int = 150,
               effect: str = "gold") -> dict:
    """Two big ASCII lines, used for the closing title."""
    size = layout(raster, lines, frame.width, top_size)
    colour = _colour_fn(effect, t, gain * 1.45)
    card = []
    total_h = 0
    gap = 26
    for line in lines:
        cells, (cols, rows) = raster.rasterize(line, size=size,
            max_width=frame.width)
        card.append((cells, cols * raster.cell_w, rows))
        total_h += rows * raster.cell_h + gap
    total_h -= gap
    y = int(center_y - total_h * 0.5)
    frame.spot(frame.width * 0.5, center_y, 460.0, total_h * 0.8,
               palette.GOLD, 0.14 * gain, 2.2)
    drawn = 0
    for cells, w, rows in card:
        x0 = max(SAFE, int(round((frame.width - w) * 0.5)))
        drawn += draw_cells(frame, grid, cells, x0, y, gain=1.0,
                            color_fn=colour)
        y += rows * raster.cell_h + gap
    return {"letters": drawn, "size": size}
