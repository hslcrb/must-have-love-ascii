"""The sky behind everything: deep night, iridescent aurora, bokeh light orbs.

Acts 1 to 3 sit in a near black, slightly blue night. From Act 4 the black
dissolves into the sketch's 바탕의 형형색색: emerald, gold, rose, cyan and violet
light that lives behind the tree as soft aurora curtains and out-of-focus
bokeh orbs, so the 로얄 골드라이트 has something to bloom against.
"""
from __future__ import annotations

import numpy as np

from .. import palette
from ..engine.easing import clamp01, smoothstep
from ..engine.image import Grid


def _noise(h: int, w: int, rng: np.random.Generator, octaves: int = 4) -> np.ndarray:
    """Cheap fractal value noise in [0,1] at (h,w)."""
    out = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total = 0.0
    for o in range(octaves):
        gh, gw = max(2, h >> (o + 2)), max(2, w >> (o + 2))
        g = rng.random((gh, gw)).astype(np.float32)
        yi = np.linspace(0, gh - 1, h, dtype=np.float32)
        xi = np.linspace(0, gw - 1, w, dtype=np.float32)
        y0 = np.floor(yi).astype(int)
        x0 = np.floor(xi).astype(int)
        y1 = np.minimum(y0 + 1, gh - 1)
        x1 = np.minimum(x0 + 1, gw - 1)
        fy = (yi - y0)[:, None]
        fx = (xi - x0)[None, :]
        top = g[y0][:, x0] * (1 - fx) + g[y0][:, x1] * fx
        bot = g[y1][:, x0] * (1 - fx) + g[y1][:, x1] * fx
        out += (top * (1 - fy) + bot * fy) * amp
        total += amp
        amp *= 0.5
    out /= total
    return out


def _resize_l(arr: np.ndarray, width: int, height: int) -> np.ndarray:
    from PIL import Image

    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "L")
    img = img.resize((width, height), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0


class Sky:
    """Pre-bakes gradients, noise tiles and bokeh sprites; frames stay cheap."""

    def __init__(self, width: int, height: int, seed: int = 7):
        self.width = width
        self.height = height
        rng = np.random.default_rng(seed)
        tile_w = width * 2

        # two drifting nebula tiles, stored wider than the frame so a frame is
        # a slice instead of a resize
        self.neb_a = _resize_l(_noise(height // 5, tile_w // 5, rng, 4), tile_w, height)
        self.neb_b = _resize_l(_noise(height // 7, tile_w // 7, rng, 3), tile_w, height)
        self.curtain_a = _resize_l(_noise(height // 9, tile_w // 14, rng, 3), tile_w, height)
        self.curtain_b = _resize_l(_noise(height // 12, tile_w // 18, rng, 3), tile_w, height)

        y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
        top = np.array(palette.SKY_TOP, dtype=np.float32)
        bottom = np.array(palette.SKY_BOTTOM, dtype=np.float32)
        self.base = (top * (1.0 - y) + bottom * y)[:, None, :].astype(np.float32)
        self.vignette = self._make_vignette()
        # a soft dark backdrop behind the tree, so the lit cone keeps
        # its contrast against the aurora
        yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
        d = (((xx - width * 0.5) / (width * 0.34)) ** 2
             + ((yy - height * 0.40) / (height * 0.34)) ** 2)
        self.backdrop = (1.0 - 0.42 * np.exp(-d))[:, :, None]
        self.bokeh = self._make_bokeh(rng, count=64)

    # ------------------------------------------------------------------
    def _make_vignette(self) -> np.ndarray:
        h, w = self.height, self.width
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = w * 0.5, h * 0.46
        d = np.sqrt(((xx - cx) / (w * 0.86)) ** 2 + ((yy - cy) / (h * 0.95)) ** 2)
        return np.clip(1.12 - 0.42 * d ** 1.7, 0.42, 1.0)[:, :, None]

    def _make_bokeh(self, rng: np.random.Generator, count: int) -> list[dict]:
        cols = [palette.GOLD, palette.EMERALD, palette.AURORA_TEAL,
                palette.AURORA_ROSE, palette.AURORA_VIOLET, palette.AURORA_ICE,
                palette.AMETHYST, palette.TOPAZ]
        out = []
        for i in range(count):
            small = rng.random() < 0.40
            r = float(rng.uniform(9, 26) if small else rng.uniform(34, 96))
            col = np.array(cols[int(rng.integers(0, len(cols)))], dtype=np.float32)
            out.append({
                "x": float(rng.uniform(-40, self.width + 40)),
                "y": float(rng.uniform(0, self.height)),
                "r": r,
                "color": col,
                "base": float(rng.uniform(0.10, 0.30) if small
                              else rng.uniform(0.035, 0.105)),
                "phase": float(rng.uniform(0, 6.283)),
                "speed": float(rng.uniform(0.010, 0.045)),
                "rise": float(rng.uniform(2.0, 11.0)),
                "sprite": self._sprite(r),
            })
        return out

    @staticmethod
    def _sprite(r: float) -> np.ndarray:
        n = int(max(6, r)) * 2 + 1
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        cx = cy = (n - 1) / 2.0
        d = ((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)
        return np.exp(-2.4 * d).astype(np.float32)

    # ------------------------------------------------------------------
    def background(
        self,
        t: float,
        *,
        aurora: float = 0.0,
        gold: float = 0.0,
        dark: float = 1.0,
        wheel_pos: float = 0.0,
        bokeh: float = 0.0,
    ) -> np.ndarray:
        w, h = self.width, self.height
        bg = np.repeat(self.base, w, axis=1).copy()

        # faint drifting nebulosity: always there, barely visible
        oa = int(t * 7.0) % w
        ob = int(t * 4.0) % w
        neb_a = self.neb_a[:, oa:oa + w]
        neb_b = self.neb_b[:, ob:ob + w]
        bg += (np.clip(neb_a - 0.34, 0, 1) ** 2.4)[:, :, None] * np.array(
            palette.AURORA_VIOLET, dtype=np.float32) * 0.075
        bg += (np.clip(neb_b - 0.38, 0, 1) ** 2.8)[:, :, None] * np.array(
            palette.AURORA_SKY, dtype=np.float32) * 0.06

        if aurora > 0.0:
            bg += self._aurora(t, aurora, wheel_pos)

        if bokeh > 0.0:
            self._add_bokeh(bg, t, bokeh)

        if gold > 0.0:
            yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
            xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
            halo = np.exp(-(((xs * 0.72) ** 2 + (yy - 0.62) ** 2) * 3.4))
            bg += halo[:, :, None] * np.array(palette.GOLD_DEEP,
                                              dtype=np.float32) * (0.62 * gold)

        return bg * dark * self.backdrop

    def _aurora(self, t: float, gain: float, wheel_pos: float) -> np.ndarray:
        w, h = self.width, self.height
        xs = np.linspace(0.0, 1.0, w, dtype=np.float32)
        yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        wheel_cols = np.array(palette.AURORA_WHEEL, dtype=np.float32)
        n = len(wheel_cols)

        def shade(pos: np.ndarray) -> np.ndarray:
            idx = pos * n
            i0 = np.floor(idx).astype(np.int32) % n
            frac = (idx - np.floor(idx))[:, None]
            return wheel_cols[i0] * (1 - frac) + wheel_cols[(i0 + 1) % n] * frac

        # flowing ribbons: each one is a soft gaussian band riding a slow wave
        bands = np.zeros((h, w), dtype=np.float32)
        out = np.zeros((h, w, 3), dtype=np.float32)
        specs = ((0.30, 0.032, 0.050, 0.115),
                 (0.46, 0.048, 0.034, 0.100),
                 (0.64, 0.024, 0.062, 0.085),
                 (0.80, 0.040, 0.040, 0.070),
                 (0.94, 0.028, 0.056, 0.055))
        for k, (y0, amp, width, strength) in enumerate(specs):
            phase = t * (0.35 - 0.05 * k) + k * 1.7
            centre = (y0 + amp * np.sin(xs * (5.0 + k * 1.7) + phase))[None, :]
            band = np.exp(-(((yy - centre) / width) ** 2))
            col = shade((wheel_pos + k * 0.17 + t * 0.012
                         + xs * 0.10) % 1.0)
            out += band[:, :, None] * col[None, :, :] * strength
            bands += band * strength

        # a quiet noise curtain adds the vertical grain of real aurora
        off_a = int(t * 11.0) % w
        curtain = self.curtain_a[:, off_a:off_a + w]
        grain = np.clip((curtain - 0.42) * 2.0, 0.0, 1.0) ** 1.5
        tex = np.array(palette.AURORA_JADE, dtype=np.float32)
        out += (grain * 0.055)[:, :, None] * tex

        edge = np.clip(1.22 - 1.9 * np.abs(yy - 0.58), 0.0, 1.0)
        return out * gain * edge[:, :, None]

    def _add_bokeh(self, bg: np.ndarray, t: float, gain: float) -> None:
        h, w = self.height, self.width
        yy_axis = None
        for orb in self.bokeh:
            r = orb["r"]
            n = orb["sprite"].shape[0]
            y = (orb["y"] - t * orb["rise"]) % (h + 2 * r) - r
            x = orb["x"] + 26.0 * np.sin(t * 0.12 + orb["phase"])
            tw = 0.62 + 0.38 * np.sin(t * 0.9 + orb["phase"])
            g = orb["base"] * gain * tw
            if g <= 0.002:
                continue
            cy, cx = int(y), int(x)
            left, top = cx - n // 2, cy - n // 2
            y0 = max(0, top)
            x0 = max(0, left)
            y1 = min(h, top + n)
            x1 = min(w, left + n)
            if y1 <= y0 or x1 <= x0:
                continue
            sy0 = y0 - top
            sx0 = x0 - left
            sprite = orb["sprite"][sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
            bg[y0:y1, x0:x1] += sprite[:, :, None] * (orb["color"] * g)
            if yy_axis is None:
                yy_axis = True


class StarField:
    """Tiny twinkling characters scattered over the whole art area."""

    def __init__(self, grid: Grid, rng: np.random.Generator, count: int = 620,
                 bright: int = 90):
        g = grid
        self.cols = rng.integers(0, g.cols, count)
        self.rows = rng.integers(0, g.rows, count)
        self.phase = rng.random(count) * 6.283
        self.speed = 0.4 + rng.random(count) * 1.6
        self.base = 0.16 + rng.random(count) ** 1.6 * 0.9
        self.chars = np.array([".", ".", ",", "'", "`", "·", ":"])
        self.ci = rng.integers(0, len(self.chars), count)
        order = np.argsort(rng.random(count))
        self.bright_idx = order[-bright:]
        self.hue = rng.random(count)

    def draw(self, frame, grid: Grid, t: float, gain: float = 1.0,
             drift: float = 0.0, fade_rows: tuple[float, float] | None = None) -> int:
        if gain <= 0:
            return 0
        drawn = 0
        atlas = grid.atlas
        tw = 0.5 + 0.5 * np.sin(self.phase + t * self.speed)
        for i in range(len(self.cols)):
            row = self.rows[i] + drift
            if fade_rows is not None:
                lo, hi = fade_rows
                if row < lo or row > hi:
                    continue
            a = gain * self.base[i] * (0.35 + 0.75 * tw[i])
            if a < 0.035:
                continue
            ch = str(self.chars[self.ci[i]])
            col = palette.mix((0.52, 0.66, 1.0), (1.0, 0.98, 0.92), self.hue[i])
            frame.stamp(atlas.mask(ch), grid.cell_x(self.cols[i]),
                        int(grid.cell_y(row)), col, a * 1.2)
            drawn += 1
        for i in self.bright_idx:
            row = self.rows[i] + drift
            if fade_rows is not None:
                lo, hi = fade_rows
                if row < lo or row > hi:
                    continue
            a = gain * (0.5 + 0.8 * max(0.0, np.sin(self.phase[i] + t * self.speed[i])))
            frame.stamp(atlas.mask("+"), grid.cell_x(self.cols[i]),
                        grid.cell_y(row), (0.88, 0.94, 1.0), a * 0.85)
            drawn += 1
        return drawn
