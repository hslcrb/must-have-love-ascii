"""The sky behind everything: deep night gradient, drifting nebula, star field, aurora.

The reels put a nearly-black, slightly blue sky behind the characters and let the
halo do the rest. Act 4 then dissolves the black into an iridescent "형형색색"
sky (teal → violet → magenta → gold) which the tree is silhouetted against.
"""
from __future__ import annotations

import numpy as np

from .. import palette
from ..engine.image import FloatFrame, Grid
from ..engine.easing import clamp01, smoothstep


def _smooth_noise(h: int, w: int, rng: np.random.Generator, octaves: int = 3) -> np.ndarray:
    """Cheap fractal value noise in [0,1] at (h,w)."""
    out = np.zeros((h, w), dtype=np.float32)
    amp = 1.0
    total = 0.0
    for o in range(octaves):
        gh, gw = max(2, h >> (o + 2)), max(2, w >> (o + 2))
        g = rng.random((gh, gw)).astype(np.float32)
        # bilinear upsample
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


class Sky:
    """Pre-bakes the gradients and the drifting nebula so frames stay cheap."""

    def __init__(self, width: int, height: int, seed: int = 7):
        self.width = width
        self.height = height
        rng = np.random.default_rng(seed)
        self.nebula_a = _smooth_noise(height // 4, width // 4, rng, octaves=4)
        self.nebula_b = _smooth_noise(height // 4, width // 4, rng, octaves=3)
        self.aurora = _smooth_noise(height // 6, width // 6, rng, octaves=3)

        y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
        top = np.array(palette.SKY_TOP, dtype=np.float32)
        bottom = np.array(palette.SKY_BOTTOM, dtype=np.float32)
        self.base = (top * (1.0 - y) + bottom * y)[:, None, :]  # (H,1,3)
        self.vignette = self._make_vignette()

    def _make_vignette(self) -> np.ndarray:
        h, w = self.height, self.width
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = w * 0.5, h * 0.45
        d = np.sqrt(((xx - cx) / (w * 0.75)) ** 2 + ((yy - cy) / (h * 0.85)) ** 2)
        return np.clip(1.15 - 0.55 * d ** 1.6, 0.35, 1.0)[:, :, None]

    def _resize(self, arr: np.ndarray) -> np.ndarray:
        from PIL import Image

        img = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), "L")
        img = img.resize((self.width, self.height), Image.BICUBIC)
        return np.asarray(img, dtype=np.float32) / 255.0

    def background(
        self,
        t: float,
        *,
        aurora: float = 0.0,
        gold: float = 0.0,
        dark: float = 1.0,
        wheel_pos: float = 0.0,
    ) -> np.ndarray:
        """Return an (H,W,3) float background for time ``t``."""
        neb_a = self._resize(np.roll(self.nebula_a, int(t * 6) % self.nebula_a.shape[1], axis=1))
        neb_b = self._resize(self.nebula_b)

        bg = np.repeat(self.base, self.width, axis=1).copy()

        # faint blue/violet nebulosity — always there, barely visible
        cool = np.array(palette.AURORA_VIOLET, dtype=np.float32) * 0.035
        blue = np.array(palette.AURORA_ICE, dtype=np.float32) * 0.028
        bg += (neb_a ** 2.4)[:, :, None] * cool
        bg += (neb_b ** 3.0)[:, :, None] * blue

        if aurora > 0.0:
            a = self._resize(np.roll(self.aurora, int(t * 14) % self.aurora.shape[1], axis=1))
            # iridescence: the colour wheel across x, drifting in time
            xs = np.linspace(0.0, 1.0, self.width, dtype=np.float32)
            wheel_cols = np.array(palette.AURORA_WHEEL, dtype=np.float32)
            n = len(wheel_cols)
            pos = (wheel_pos + xs * 0.85 + t * 0.03) % 1.0
            idx = pos * n
            i0 = np.floor(idx).astype(np.int32) % n
            frac = (idx - np.floor(idx))[:, None]
            wheel_row = wheel_cols[i0] * (1.0 - frac) + wheel_cols[(i0 + 1) % n] * frac
            band = np.clip((a - 0.42) * 2.2, 0.0, 1.0) * aurora * 0.20
            # faint at the very top and bottom: sky glow, not a wallpaper
            yy = np.linspace(0.0, 1.0, self.height, dtype=np.float32)[:, None]
            band = band * (0.35 + 0.65 * np.clip(np.sin(np.pi * yy), 0.0, 1.0) ** 0.7)
            bg += wheel_row[None, :, :] * band[:, :, None]

        if gold > 0.0:
            yy = np.linspace(0.0, 1.0, self.height, dtype=np.float32)[:, None]
            halo = np.clip(1.0 - np.sqrt(((np.linspace(-1, 1, self.width, dtype=np.float32)) ** 2)[None, :] * 0.6 + (yy - 0.35) ** 2 * 1.2), 0, 1)
            bg += halo[:, :, None] * np.array(palette.GOLD_DEEP, dtype=np.float32) * (0.5 * gold)

        return bg * dark


class StarField:
    """Tiny twinkling characters scattered over the whole art area."""

    def __init__(self, grid: Grid, rng: np.random.Generator, count: int = 320, bright: int = 26):
        g = grid
        self.cols = rng.integers(0, g.cols, count)
        self.rows = rng.integers(0, g.rows, count)
        self.phase = rng.random(count) * 6.283
        self.speed = 0.6 + rng.random(count) * 1.8
        self.base = 0.25 + rng.random(count) * 0.75
        self.chars = np.array([".", ".", ",", "'", "*", "+", "·", ":"])
        self.ci = rng.integers(0, len(self.chars), count)
        order = np.argsort(rng.random(count))
        self.bright_idx = order[-bright:]

    def draw(self, frame: FloatFrame, grid: Grid, t: float, gain: float = 1.0, drift: float = 0.0) -> int:
        if gain <= 0:
            return 0
        drawn = 0
        atlas = grid.atlas
        n = len(self.cols)
        tw = 0.55 + 0.45 * np.sin(self.phase + t * self.speed)
        for i in range(n):
            a = gain * self.base[i] * tw[i]
            if a < 0.04:
                continue
            ch = self.chars[self.ci[i]]
            col = palette.mix((0.55, 0.68, 1.0), (1.0, 1.0, 1.0), self.base[i])
            x = grid.cell_x(self.cols[i])
            y = grid.cell_y(self.rows[i] + drift)
            frame.stamp(atlas.mask(str(ch)), x, int(y), col, a * 1.15)
            drawn += 1
        for i in self.bright_idx:
            a = gain * min(1.0, self.base[i] * (0.6 + 0.9 * max(0.0, np.sin(self.phase[i] + t * self.speed[i]))))
            frame.stamp(atlas.mask("+"), grid.cell_x(self.cols[i]), grid.cell_y(self.rows[i] + drift), (0.85, 0.92, 1.0), a)
        return drawn
