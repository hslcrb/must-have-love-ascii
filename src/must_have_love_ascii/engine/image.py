"""A tiny additive raster engine for ASCII/Unicode glyph grids.

Everything the video shows in the art area is drawn as *characters*: each glyph
is rasterised once into a float mask and then stamped additively (colour × mask)
into a float32 frame buffer. Additive light is what gives the reels their glow , 
thousands of small characters compositing into one luminous volume, and doing
it in float means the blooms can clip only at the very end, in the tone mapper.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RGB = tuple[float, float, float] | np.ndarray


def as_rgb(color: RGB) -> np.ndarray:
    return np.asarray(color, dtype=np.float32).reshape(3)


class GlyphAtlas:
    """Rasterises single characters into fixed cells, with caching.

    A cell is ``cell_w x cell_h``; the baseline sits ``ascent`` px from the top,
    so all glyphs share one baseline and tile without jitter.
    """

    def __init__(self, font: ImageFont.FreeTypeFont, cell_w: int | None = None, cell_h: int | None = None):
        self.font = font
        self.ascent, self.descent = font.getmetrics()
        self.cell_h = int(cell_h or max(4, self.ascent + self.descent))
        adv = font.getlength("M") or (self.cell_h * 0.6)
        self.cell_w = int(cell_w or max(2, round(adv)))
        self._cache: dict[str, np.ndarray] = {}
        self._adv_scale = self.cell_w / (font.getlength("M") or self.cell_w)

    # -- glyph masks -----------------------------------------------------
    def mask(self, ch: str) -> np.ndarray:
        m = self._cache.get(ch)
        if m is None:
            img = Image.new("L", (max(self.cell_w, self.font.size * 2), self.cell_h), 0)
            d = ImageDraw.Draw(img)
            # anchor "ls": left edge, baseline
            d.text((0, self.ascent), ch, font=self.font, fill=255, anchor="ls")
            m = np.asarray(img, dtype=np.float32) / 255.0
            m.setflags(write=False)
            self._cache[ch] = m
        return m

    @lru_cache(maxsize=16)
    def ramp_masks(self, ramp: str) -> np.ndarray:
        """Cell-cropped atlas lookup for a whole density ramp."""
        return np.stack([self.mask(c)[:, :self.cell_w] for c in ramp])

    # -- convenience -----------------------------------------------------
    def __call__(self, ch: str) -> np.ndarray:
        return self.mask(ch)


@dataclass
class Grid:
    """A tiling grid of cells for a given image region."""

    atlas: GlyphAtlas
    width: int
    height: int
    cols: int
    rows: int

    @classmethod
    def for_region(cls, atlas: GlyphAtlas, width: int, height: int) -> "Grid":
        cols = max(1, int(width // atlas.cell_w))
        rows = max(1, int(height // atlas.cell_h))
        return cls(atlas, width, height, cols, rows)

    def cell_x(self, col: float) -> int:
        return int(round(col * self.atlas.cell_w))

    def cell_y(self, row: float) -> int:
        return int(round(row * self.atlas.cell_h))


class FloatFrame:
    """HDR float32 RGB canvas with additive glyph stamping."""

    def __init__(self, width: int, height: int, *, glyph_grid: Grid | None = None):
        self.width = width
        self.height = height
        self.buf = np.zeros((height, width, 3), dtype=np.float32)
        self._glyph_grid = glyph_grid
        self._shapes = np.zeros_like(self.buf) if glyph_grid is not None else self.buf

    def clear(self) -> None:
        self.buf.fill(0.0)
        if self._glyph_grid is not None:
            self._shapes.fill(0.0)

    def resolve_shapes(self) -> int:
        """Composite pending shape coverage as printable ASCII glyphs."""
        if self._glyph_grid is None:
            return 0
        layer, count = glyph_field(self._shapes, self._glyph_grid)
        self.buf += layer
        self._shapes.fill(0.0)
        return count

    def stamp(self, mask: np.ndarray, x: int, y: int, color: RGB, gain: float = 1.0) -> None:
        if gain <= 0.0:
            return
        h, w = mask.shape
        if x >= self.width or y >= self.height:
            return
        x0, y0 = x, y
        if x0 < 0:
            mask = mask[:, -x0:]
            x0 = 0
        if y0 < 0:
            mask = mask[-y0:, :]
            y0 = 0
        h, w = mask.shape
        w = min(w, self.width - x0)
        h = min(h, self.height - y0)
        if w <= 0 or h <= 0:
            return
        sub = self.buf[y0:y0 + h, x0:x0 + w]
        sub += mask[:h, :w, None] * (as_rgb(color) * gain)

    def disc(self, cx: float, cy: float, r: float, color: RGB, gain: float = 1.0, soft: float = 1.5) -> None:
        if r <= 0 or gain <= 0:
            return
        x0, x1 = int(cx - r - soft), int(cx + r + soft) + 1
        y0, y1 = int(cy - r - soft), int(cy + r + soft) + 1
        x0c, y0c = max(0, x0), max(0, y0)
        x1c, y1c = min(self.width, x1), min(self.height, y1)
        if x1c <= x0c or y1c <= y0c:
            return
        yy, xx = np.mgrid[y0c:y1c, x0c:x1c].astype(np.float32)
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        a = np.clip((r - d) / max(soft, 1e-3), 0.0, 1.0)
        self._shapes[y0c:y1c, x0c:x1c] += a[:, :, None] * (as_rgb(color) * gain)

    def spot(self, cx: float, cy: float, rx: float, ry: float | None = None,
             color: RGB = (1.0, 1.0, 1.0), gain: float = 1.0,
             power: float = 2.4) -> None:
        """Elliptical gaussian light. Used for halos and jewel cores."""
        if gain <= 0 or rx <= 0:
            return
        ry = rx if ry is None else ry
        pad = 1.8
        x0 = max(0, int(cx - rx * pad))
        x1 = min(self.width, int(cx + rx * pad) + 1)
        y0 = max(0, int(cy - ry * pad))
        y1 = min(self.height, int(cy + ry * pad) + 1)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        a = np.exp(-power * d)
        self._shapes[y0:y1, x0:x1] += a[:, :, None] * (as_rgb(color) * gain)

    def polygon(self, points, color: RGB, gain: float = 1.0,
                outline: float = 0.0) -> None:
        """Filled polygon with an optional stroked outline, both anti-aliased."""
        if gain <= 0 or len(points) < 3:
            return
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        x0 = max(0, int(min(xs)) - 3)
        x1 = min(self.width, int(max(xs)) + 4)
        y0 = max(0, int(min(ys)) - 3)
        y1 = min(self.height, int(max(ys)) + 4)
        if x1 <= x0 or y1 <= y0:
            return
        ss = 2
        size = ((x1 - x0) * ss, (y1 - y0) * ss)
        img = Image.new("L", size, 0)
        d = ImageDraw.Draw(img)
        poly = [((x - x0) * ss, (y - y0) * ss) for x, y in points]
        d.polygon(poly, fill=255)
        img = img.resize((x1 - x0, y1 - y0), Image.LANCZOS)
        mask = np.asarray(img, dtype=np.float32) / 255.0
        self._shapes[y0:y1, x0:x1] += mask[:, :, None] * (as_rgb(color) * gain)
        if outline > 0:
            closed = points + [points[0]]
            for i in range(len(closed) - 1):
                self.line(closed[i], closed[i + 1], color, outline, width=2.0)

    def line(self, p0, p1, color: RGB, gain: float = 1.0, width: float = 1.0) -> None:
        """Anti-aliased capsule from p0 to p1 (float mm-free pixel space)."""
        (x0, y0), (x1, y1) = p0, p1
        pad = width + 2
        bx0 = max(0, int(min(x0, x1) - pad))
        bx1 = min(self.width, int(max(x0, x1) + pad) + 1)
        by0 = max(0, int(min(y0, y1) - pad))
        by1 = min(self.height, int(max(y0, y1) + pad) + 1)
        if bx1 <= bx0 or by1 <= by0:
            return
        yy, xx = np.mgrid[by0:by1, bx0:bx1].astype(np.float32)
        dx, dy = (x1 - x0), (y1 - y0)
        seg2 = dx * dx + dy * dy
        if seg2 <= 1e-6:
            t = 0.0
            px, py = xx - x0, yy - y0
        else:
            t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / seg2, 0.0, 1.0)
            px, py = xx - (x0 + t * dx), yy - (y0 + t * dy)
        d = np.sqrt(px * px + py * py)
        a = np.clip((width * 0.5 + 1.0 - d) / 2.0, 0.0, 1.0)
        self._shapes[by0:by1, bx0:bx1] += a[:, :, None] * (as_rgb(color) * gain)

    # -- colour maths ----------------------------------------------------
    def add(self, other: np.ndarray, gain: float = 1.0) -> None:
        self.buf += other * gain

    def multiply(self, other: np.ndarray) -> None:
        self.buf *= other

    def box_mean(self, factor: int) -> np.ndarray:
        h, w = self.height // factor * factor, self.width // factor * factor
        v = self.buf[:h, :w]
        return v.reshape(h // factor, factor, w // factor, factor, 3).mean(axis=(1, 3))

    def to_image(self, exposure: float = 1.0, gamma: float = 0.9) -> Image.Image:
        """Filmic tone-map to 8-bit; the only place highlights clip."""
        x = self.buf * exposure
        x = 1.0 - np.exp(-x)  # soft shoulder
        x = np.clip(x, 0.0, 1.0) ** gamma
        return Image.fromarray((x * 255.0 + 0.5).astype(np.uint8), "RGB")


SHAPE_ASCII = " .,:-+*#%@"
SKY_ASCII = " .,:;~+*#"


def glyph_field(
    rgb: np.ndarray, grid: Grid, ramp: str = SHAPE_ASCII, *,
    ceiling: float = 0.55, threshold: float = 0.004,
    opacity: float = 1.0, edge_weight: float = 0.22,
    sparse: bool = False,
) -> tuple[np.ndarray, int]:
    """Convert linear RGB coverage into a fixed grid of ASCII glyph masks.

    The mean carries the colour; a little local peak energy preserves thin
    strokes. Coverage is never composited directly. Padding is cropped after
    rendering so odd frame sizes still have a usable last row and column.
    """
    h, w = rgb.shape[:2]
    cw, ch = grid.atlas.cell_w, grid.atlas.cell_h
    cols, rows = (w + cw - 1) // cw, (h + ch - 1) // ch
    pad = np.zeros((rows * ch, cols * cw, 3), dtype=np.float32)
    pad[:h, :w] = rgb
    tiles = pad.reshape(rows, ch, cols, cw, 3)
    mean = tiles.mean(axis=(1, 3))
    if edge_weight:
        peak = tiles.max(axis=(1, 3))
        mean += (peak - mean) * edge_weight
    power = mean.max(axis=-1)
    levels = np.ceil(
        (len(ramp) - 1) * np.sqrt(np.clip(power / ceiling, 0.0, 1.0))
    ).astype(np.intp)
    levels[power < threshold] = 0
    if sparse:
        # A time-independent screen-space phase avoids rows of identical
        # dots and keeps the dimmest sky from sparkling every frame.
        yy, xx = np.ogrid[:rows, :cols]
        phase = ((xx * 101 + yy * 331 + xx * yy * 17) % 997) / 997.0
        keep = np.clip(0.22 + power / ceiling * 1.55, 0.22, 1.0)
        levels[phase > keep] = 0
    masks = grid.atlas.ramp_masks(ramp)[levels]
    pixels = masks[:, :, :, :, None] * (mean * opacity)[:, :, None, None, :]
    out = pixels.transpose(0, 2, 1, 3, 4).reshape(pad.shape)
    return out[:h, :w], int(np.count_nonzero(levels))
