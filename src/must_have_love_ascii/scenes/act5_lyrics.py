"""Act 5: the lyrics, drawn as ChosunGu characters.

Each block is one lyric card, and each card is placed on the LRC
timestamp of the record: the file says when the line is sung, and
the renderer starts the card a beat before it. The lines are short,
four to six syllables, set large in ChosunGu and re-sampled onto a
fine character grid after a five-degree oblique shear, so the strokes
become rows of block
shades that still read as letters. Every card has its own motion:
gold glitter, a wave, sparkles or a rainbow.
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
SAFE = 84          # px kept clear on each side of the frame
MAX_CHARS = 12     # syllables per line, then the size fits
#: a card opens a little before the voice, as a lyric video does
LEAD = 0.55
#: the record's 1:46, where the 40 s reel starts
AUDIO_START = 106.0


@dataclass
class LyricBlock:
    effect: str
    lines: list[str]
    start: float = 0.0        # video seconds
    hold: float = 5.0

    def __post_init__(self):
        if self.effect not in EFFECTS:
            raise ValueError(f"bad lyric effect {self.effect!r}")


def _clock(text: str) -> float:
    """mm:ss.cc as the lyric file writes it, in seconds."""
    minutes, seconds = text.split(":")
    return int(minutes) * 60.0 + float(seconds)


@dataclass
class LyricSheet:
    blocks: list[LyricBlock] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> "LyricSheet":
        blocks: list[LyricBlock] = []
        effect = "gold"
        start = 0.0
        hold = 5.0
        lines: list[str] = []
        text = Path(path).read_text(encoding="utf-8")
        for raw in text.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.upper().startswith("PART "):
                if lines:
                    blocks.append(
                        LyricBlock(effect, lines, start, hold))
                    lines = []
                parts = line[5:].split()
                effect = parts[0].lower() if parts else "gold"
                start, hold = 0.0, 5.0
                if len(parts) > 1:
                    start = _clock(parts[1]) - AUDIO_START - LEAD
                if len(parts) > 2:
                    hold = float(parts[2])
                continue
            lines.append(line)
        if lines:
            blocks.append(LyricBlock(effect, lines, start, hold))
        return cls(blocks)

    def windows(self) -> list[tuple[float, float]]:
        """When each card is on screen, cut by the card after it."""
        out = []
        for i, block in enumerate(self.blocks):
            start = max(0.05, block.start)
            end = start + block.hold
            if i + 1 < len(self.blocks):
                nxt = max(0.05, self.blocks[i + 1].start)
                end = min(end, nxt - 0.06)
            out.append((start, end))
        return out

    def at(self, t: float) -> tuple[int, float, float]:
        """The card on screen, its local time and its length."""
        wins = self.windows()
        for i, (start, end) in enumerate(wins):
            if start <= t < end:
                return i, t - start, max(0.1, end - start)
        return -1, 0.0, 0.1


def wrap(text: str, limit: int = MAX_CHARS) -> list[str]:
    """Break a line into short lines of at most limit syllables.

    Hangul is counted without spaces, Latin words stay whole,
    and split only once they grow past eighteen letters.
    """
    hangul = any("\uac00" <= ch <= "\ud7a3" for ch in text)
    limit = limit if hangul else 18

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
            c = palette.mix(palette.GOLD, palette.AURORA_ICE,
                            0.10 + 0.10 * k)
            boost = 0.80 + 0.45 * cell.ink
            return palette.scale(c, boost * scale)

    elif effect == "sparkle":
        def fn(cell: Cell, x01: float):
            clock = math.floor(t * 8.0) * 0.37
            h = _hash01(cell.col, cell.row, clock)
            if h > 0.955:
                return palette.scale(palette.GOLD_WHITE,
                    2.2 * scale)
            c = palette.mix(palette.GOLD, palette.GOLD_ROSE,
                            0.14 + 0.16 * math.sin(t * 2.4))
            boost = 0.76 + 0.55 * cell.ink
            return palette.scale(c, boost * scale)

    else:  # rainbow, still allowed to lean royal gold
        def fn(cell: Cell, x01: float):
            pos = x01 * 0.55 + t * 0.09 + cell.row * 0.02
            c = palette.wheel(pos)
            c = palette.mix(palette.GOLD, c, 0.30)
            return palette.scale(c, (0.82 + 0.5 * cell.ink) * scale)

    return fn


def _dy_fn(effect: str, t: float):
    if effect != "wave":
        return None

    def fn(cell: Cell, x01: float) -> float:
        return 6.0 * math.sin(x01 * 7.0 - t * 2.4 + cell.row * 0.30)

    return fn


def _line_room(raster: TextRaster, width: int) -> int:
    margin = min(SAFE, width // 4)
    cell_w = raster.cell_w
    return max(cell_w, (width - 2 * margin) // cell_w * cell_w)


def layout(raster: TextRaster, lines: list[str], width: int,
           top_size: int = 120) -> int:
    """Pick one size so no line can reach the frame edge."""
    room = _line_room(raster, width)
    size = top_size
    for line in lines:
        size = min(size, raster.fit_size(line, room, top_size, 44))
    return size


def draw_block(frame: FloatFrame, grid: Grid, raster: TextRaster,
               block: LyricBlock, t: float, *, t_local: float = 0.0,
               dur: float = 4.8, fade_in: float = 0.22,
               fade_out: float = 0.35, gain: float = 1.0,
               top: int = 990, line_gap: int = 10,
               line_step: float = 1.6) -> dict:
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

    card = []
    total_h = 0
    for line in lines:
        cells, (cols, rows) = raster.rasterize(line, size=size,
            max_width=_line_room(raster, frame.width))
        card.append((cells, cols * raster.cell_w, rows))
        total_h += rows * raster.cell_h + line_gap
    total_h -= line_gap
    y = int(top - total_h * 0.5)

    beat = 1.0 + 0.18 * math.exp(-3.2 * (t % 2.4))
    frame.spot(frame.width * 0.5, top, 430.0, total_h * 0.78,
               palette.GOLD, 0.11 * alpha * beat, 2.2)
    frame.spot(frame.width * 0.5, top, 210.0, total_h * 0.42,
               palette.GOLD_LIGHT, 0.07 * alpha * beat, 2.2)

    reveals = []
    for i in range(len(card)):
        step = clamp01((t_local - i * line_step) / 0.30)
        reveals.append(min(1.0, ease_out_cubic(step) * 1.06))
    row_h = card[0][2] * raster.cell_h + line_gap
    shift = 0.0
    if len(card) > 1:
        shift = min(40.0, row_h * 0.5 * (1.0 - reveals[1]))
    y = int(top - total_h * 0.5 + shift)

    drawn = 0
    for i, (cells, w, rows) in enumerate(card):
        x0 = int(round((frame.width - w) * 0.5))
        drawn += draw_cells(frame, grid, cells, x0, y, gain=1.0,
                            color_fn=colour, dy_fn=dy_fn,
                            reveal=reveals[i])
        y += rows * raster.cell_h + line_gap
    return {"letters": drawn, "alpha": alpha, "size": size}


def draw_title(frame: FloatFrame, grid: Grid, raster: TextRaster,
               lines: list[str], t: float, *, gain: float = 1.0,
               center_y: int = 1000, top_size: int = 128,
               effect: str = "gold") -> dict:
    """Two big ASCII lines, used for the title in the middle break.
    """
    if gain <= 0.0:
        return {"letters": 0}
    size = layout(raster, lines, frame.width, top_size)
    colour = _colour_fn(effect, t, gain * 1.45)
    card = []
    total_h = 0
    gap = 20
    for line in lines:
        cells, (cols, rows) = raster.rasterize(line, size=size,
            max_width=_line_room(raster, frame.width))
        card.append((cells, cols * raster.cell_w, rows))
        total_h += rows * raster.cell_h + gap
    total_h -= gap
    y = int(center_y - total_h * 0.5)
    frame.spot(frame.width * 0.5, center_y, 470.0, total_h * 0.85,
               palette.GOLD, 0.13 * gain, 2.2)
    drawn = 0
    for cells, w, rows in card:
        x0 = int(round((frame.width - w) * 0.5))
        drawn += draw_cells(frame, grid, cells, x0, y, gain=1.0,
                            color_fn=colour)
        y += rows * raster.cell_h + gap
    return {"letters": drawn, "size": size}
