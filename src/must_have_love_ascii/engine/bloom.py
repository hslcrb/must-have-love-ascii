"""Bloom / glow: what makes characters read as light instead of text.

The reels' look comes from two things happening at once — a crisp glyph layer
and a very soft halo bleeding far beyond it. We simulate the halo the way a
lens does it: threshold the bright parts, blur them at several radii on a
downsampled copy, and add them back.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter

# Highlight headroom kept while blurring (float frames often exceed 1.0).
_HEADROOM = 6.0


def _to_img(arr: np.ndarray) -> Image.Image:
    v = np.clip(arr / _HEADROOM, 0.0, 1.0) * 255.0
    return Image.fromarray(v.astype(np.uint8), "RGB")


def _from_img(img: Image.Image) -> np.ndarray:
    return np.asarray(img, dtype=np.float32) / 255.0 * _HEADROOM


def blur_rgb(arr: np.ndarray, radius: float) -> np.ndarray:
    if radius <= 0:
        return arr
    return _from_img(_to_img(arr).filter(ImageFilter.GaussianBlur(radius)))


def downsample(arr: np.ndarray, factor: int) -> np.ndarray:
    h, w = arr.shape[0] // factor * factor, arr.shape[1] // factor * factor
    v = arr[:h, :w]
    # max-pool keeps single bright glyphs visible in the halo instead of averaging them away
    v = v.reshape(h // factor, factor, w // factor, factor, 3).max(axis=(1, 3))
    return v


def upsample(arr: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """size = (width, height)."""
    img = _to_img(arr).resize(size, Image.BICUBIC)
    return _from_img(img)


def bloom(arr: np.ndarray, radius: float = 10.0, threshold: float = 0.25, factor: int = 4) -> np.ndarray:
    small = downsample(arr, factor)
    small = np.maximum(small - threshold, 0.0)
    small = blur_rgb(small, max(0.6, radius / factor))
    return upsample(small, (arr.shape[1], arr.shape[0]))


def multi_bloom(arr: np.ndarray, layers=((6.0, 0.18, 0.45), (18.0, 0.10, 0.35), (48.0, 0.06, 0.25))) -> np.ndarray:
    """Sum of blurs at several radii — the soft, breathing halo of the reels.

    ``layers`` = (radius_px, threshold, strength).
    """
    out = np.zeros_like(arr)
    for radius, threshold, strength in layers:
        factor = 4 if radius < 24 else 8
        out += bloom(arr, radius=radius, threshold=threshold, factor=factor) * strength
    return out


def glow_layer(arr: np.ndarray, strength: float = 0.7) -> np.ndarray:
    return multi_bloom(arr) * strength
