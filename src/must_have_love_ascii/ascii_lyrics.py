"""Hangul lyrics → ASCII art.

The lyric text is set in ChosunGu (조선굴림체), rasterised at a large size, and
then re-sampled onto a *fine* character grid: every cell of that grid looks at
the ink density of the type underneath it and picks a denser or lighter ASCII
character. What survives is the letterform — the strokes of the Hangul become
characters — which is why the grid has to be much finer than the one the tree
uses. 5×8 px cells keep a 56 px syllable about seven cells tall, enough to read.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import palette
from .engine.image import FloatFrame, GlyphAtlas, Grid


@dataclass(frozen=True)
class Cell:
    row: int
    col: int
    char: str
    ink: float  # 0..1 coverage of the cell

    @property
    def x(self) -> int:
        return self.col

    @property
    def y(self) -> int:
        return self.row


class TextRaster:
    """Rasterises a string of text into glyph cells on a fine grid."""

    def __init__(self, grid: Grid, font_path: str, ramp: str = palette.RAMP_LYRIC, threshold: float = 0.09):
        self.grid = grid
        self.font_path = str(font_path)
        self.ramp = ramp
        self.threshold = threshold
        self.cell_w = grid.atlas.cell_w
        self.cell_h = grid.atlas.cell_h

    # ------------------------------------------------------------------
    def fit_font(self, text: str, max_width: int, start: int = 84, min_size: int = 26) -> ImageFont.FreeTypeFont:
        size = start
        while size > min_size:
            font = ImageFont.truetype(self.font_path, size)
            if font.getlength(text) <= max_width:
                return font
            size -= 2
        return ImageFont.truetype(self.font_path, min_size)

    @lru_cache(maxsize=256)
    def _raster(self, text: str, size: int, max_width: int) -> tuple[tuple[Cell, ...], tuple[int, int]]:
        font = ImageFont.truetype(self.font_path, size)
        asc, desc = font.getmetrics()
        width = min(max_width, int(font.getlength(text)) + 8)
        height = asc + desc
        img = Image.new("L", (max(1, width), max(1, height)), 0)
        draw = ImageDraw.Draw(img)
        draw.text((4, asc), text, font=font, fill=255, anchor="ls")
        arr = np.asarray(img, dtype=np.float32) / 255.0

        cw, ch = self.cell_w, self.cell_h
        rows = int(np.ceil(height / ch))
        cols = int(np.ceil(width / cw))
        pad = np.zeros((rows * ch, cols * cw), dtype=np.float32)
        pad[: arr.shape[0], : arr.shape[1]] = arr
        cells = pad.reshape(rows, ch, cols, cw).mean(axis=(1, 3))

        out: list[Cell] = []
        n = len(self.ramp) - 1
        for r in range(rows):
            for c in range(cols):
                ink = float(cells[r, c])
                if ink < self.threshold:
                    continue
                idx = int(round((ink ** 0.62) * n))
                idx = max(1, min(n, idx))
                out.append(Cell(r, c, self.ramp[idx], ink))
        return tuple(out), (cols, rows)

    def rasterize(self, text: str, size: int = 56, max_width: int = 980) -> tuple[tuple[Cell, ...], tuple[int, int]]:
        return self._raster(text, size, max_width)


def draw_cells(
    frame: FloatFrame,
    grid: Grid,
    cells: tuple[Cell, ...],
    origin_x: int,
    origin_y: int,
    *,
    gain: float = 1.0,
    color_fn=None,
    dy_fn=None,
    reveal: float = 1.0,
) -> int:
    """Stamp a rasterised line of text.

    color_fn(cell, x01) -> (r,g,b); dy_fn(cell, x01) -> pixel offset (waves);
    reveal in 0..1 wipes the line in from the left.
    """
    if gain <= 0 or not cells:
        return 0
    atlas = grid.atlas
    cols = max(c.col for c in cells) + 1 if cells else 1
    drawn = 0
    for cell in cells:
        x01 = cell.col / cols
        if reveal < 1.0 and x01 > reveal:
            continue
        a = gain * (0.55 + 0.45 * cell.ink)
        col = color_fn(cell, x01) if color_fn else palette.GOLD_LIGHT
        dy = dy_fn(cell, x01) if dy_fn else 0
        frame.stamp(
            atlas.mask(str(cell.char)),
            origin_x + cell.col * grid.atlas.cell_w,
            int(origin_y + cell.row * grid.atlas.cell_h + dy),
            col,
            a,
        )
        drawn += 1
    return drawn
