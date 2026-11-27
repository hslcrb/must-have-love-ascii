"""Hangul and shapes → character cells.

The lyric text is set in ChosunGu (조선굴림체), rasterised at a large size, and
then re-sampled onto a fine character grid: every cell of that grid looks at the
ink density of the type underneath it and picks a denser or lighter character.
What survives is the letterform, so the grid has to be much finer than the one
the tree uses, and the ramp is built from block shades as well as punctuation
so a Hangul stroke stays a stroke instead of dissolving into dots.

The same sampler rasterises the five-point star topper from a polygon mask,
which is how the star keeps sharp edges while still being made of characters.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import ceil, radians, tan

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import palette
from .engine.image import FloatFrame, Grid


@dataclass(frozen=True)
class Cell:
    row: int
    col: int
    char: str
    ink: float          # 0..1 coverage of the cell
    edge: float = 0.0   # 0..1 stroke-edge strength

    @property
    def x(self) -> int:
        return self.col

    @property
    def y(self) -> int:
        return self.row


def ink_to_cells(
    ink: np.ndarray,
    ramp: str,
    *,
    threshold: float = 0.06,
    edge_boost: float = 0.35,
    edge_scale: float = 2.2,
) -> tuple[tuple[Cell, ...], tuple[int, int]]:
    """Turn a (rows, cols) ink map into cells with a density + edge ramp.

    Edge cells are pushed one or two steps up the ramp, which keeps a Hangul
    stroke from smearing into its background once the cells are lit.
    """
    rows, cols = ink.shape
    gy = np.zeros_like(ink)
    gx = np.zeros_like(ink)
    gy[1:-1] = np.abs(ink[2:] - ink[:-2])
    gx[:, 1:-1] = np.abs(ink[:, 2:] - ink[:, :-2])
    edge = np.clip((gx + gy) * edge_scale, 0.0, 1.0)
    n = len(ramp) - 1
    out: list[Cell] = []
    for r in range(rows):
        for c in range(cols):
            v = float(ink[r, c])
            if v < threshold:
                continue
            e = float(edge[r, c])
            lvl = int(round((min(1.0, v ** 0.55) + edge_boost * e) * n))
            lvl = max(1, min(n, lvl))
            out.append(Cell(r, c, ramp[lvl], v, e))
    return tuple(out), (cols, rows)


def mask_to_cells(
    mask: np.ndarray,
    cell_w: int,
    cell_h: int,
    ramp: str,
    *,
    threshold: float = 0.08,
) -> tuple[tuple[Cell, ...], tuple[int, int]]:
    """Sample an (H, W) 0..1 mask onto cells (used for the star polygon)."""
    h, w = mask.shape
    rows = int(np.ceil(h / cell_h))
    cols = int(np.ceil(w / cell_w))
    pad = np.zeros((rows * cell_h, cols * cell_w), dtype=np.float32)
    pad[:h, :w] = mask
    ink = pad.reshape(rows, cell_h, cols, cell_w).mean(axis=(1, 3))
    return ink_to_cells(ink, ramp, threshold=threshold, edge_boost=0.30,
                        edge_scale=2.6)


CHOSUN_OBLIQUE_DEGREES = 5.0


def _line_geometry(text: str, font: ImageFont.FreeTypeFont, angle: float,
                   margin: int) -> tuple[int, int, int, int, float, int]:
    """Frame the sheared line without losing overhang or moving its baseline."""
    asc, desc = font.getmetrics()
    left, top, right, bottom = font.getbbox(text, anchor="ls")
    above, below = max(asc, -top), max(desc, bottom)
    slope = tan(radians(angle))
    before = ceil(max(0.0, slope * below, -slope * above))
    after = ceil(max(0.0, slope * above, -slope * below))
    width = max(1, ceil(max(right, font.getlength(text))) - min(0, left))
    return (width + 2 * margin + before + after, above + below + 2 * margin,
            margin - min(0, left), above + margin, slope, before)


@lru_cache(maxsize=16)
def oblique_line(text: str, font: ImageFont.FreeTypeFont, angle: float,
                 margin: int = 8) -> Image.Image:
    """One oblique baseline. The upper strokes lean right; y never changes."""
    width, height, x, baseline, slope, before = _line_geometry(
        text, font, angle, margin)
    img = Image.new("L", (width, height), 0)
    ImageDraw.Draw(img).text((x, baseline), text, font=font, fill=255,
                             anchor="ls")
    if not slope:
        return img
    return img.transform(
        img.size, Image.Transform.AFFINE,
        (1.0, slope, -slope * baseline - before, 0.0, 1.0, 0.0),
        resample=Image.Resampling.BICUBIC,
    )


class TextRaster:
    """Rasterises a string of text into glyph cells on a fine grid."""

    def __init__(self, grid: Grid, font_path: str, ramp: str = palette.RAMP_LYRIC,
                 threshold: float = 0.06, angle: float = CHOSUN_OBLIQUE_DEGREES):
        self.grid = grid
        self.font_path = str(font_path)
        self.ramp = ramp
        self.threshold = threshold
        self.angle = angle
        self.cell_w = grid.atlas.cell_w
        self.cell_h = grid.atlas.cell_h

    @lru_cache(maxsize=64)
    def _font(self, size: int) -> ImageFont.FreeTypeFont:
        return ImageFont.truetype(self.font_path, size)

    def measure(self, text: str, size: int) -> int:
        font = self._font(size)
        width = _line_geometry(text, font, self.angle, 8)[0]
        return ceil(width / self.cell_w) * self.cell_w

    @lru_cache(maxsize=512)
    def fit_size(self, text: str, max_width: int, start: int = 150,
                 min_size: int = 40) -> int:
        """Largest size at which `text` fits `max_width`."""
        size = start
        while size > min_size:
            if self.measure(text, size) <= max_width:
                return size
            size -= 2
        return min_size

    @lru_cache(maxsize=512)
    def _raster(self, text: str, size: int, max_width: int):
        font = self._font(size)
        img = oblique_line(text, font, self.angle)
        if img.width > max_width:
            # For unusually narrow custom frames, fit the whole line rather
            # than slicing its newly slanted extremities off.
            img = img.resize((max(1, max_width), img.height),
                             Image.Resampling.LANCZOS)
        # thicken the strokes by half a cell before sampling: 조선굴림체 hairlines
        # are thinner than one cell, and a hairline would read as dashes
        img = img.filter(ImageFilter.MaxFilter(5))
        img = img.filter(ImageFilter.GaussianBlur(1.0))
        arr = np.asarray(img, dtype=np.float32) / 255.0
        cw, ch = self.cell_w, self.cell_h
        rows = int(np.ceil(arr.shape[0] / ch))
        cols = int(np.ceil(arr.shape[1] / cw))
        pad = np.zeros((rows * ch, cols * cw), dtype=np.float32)
        pad[: arr.shape[0], : arr.shape[1]] = arr
        ink = pad.reshape(rows, ch, cols, cw).mean(axis=(1, 3))
        return ink_to_cells(ink, self.ramp, threshold=self.threshold)

    def rasterize(self, text: str, size: int = 84, max_width: int = 980):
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
    jitter: float = 0.0,
) -> int:
    """Stamp a rasterised block of cells.

    color_fn(cell, x01) -> (r,g,b); dy_fn(cell, x01) -> pixel offset (waves);
    reveal in 0..1 wipes the block in from the left.
    """
    if gain <= 0 or not cells:
        return 0
    atlas = grid.atlas
    cols = max(c.col for c in cells) + 1 if cells else 1
    cw, ch = atlas.cell_w, atlas.cell_h
    drawn = 0
    for cell in cells:
        x01 = cell.col / cols
        if reveal < 1.0 and x01 > reveal:
            continue
        a = gain * (0.42 + 0.58 * cell.ink) * (1.0 + jitter * cell.edge)
        col = color_fn(cell, x01) if color_fn else palette.GOLD_LIGHT
        dy = dy_fn(cell, x01) if dy_fn else 0
        frame.stamp(
            atlas.mask(str(cell.char)),
            origin_x + cell.col * cw,
            int(origin_y + cell.row * ch + dy),
            col,
            a,
        )
        drawn += 1
    return drawn
