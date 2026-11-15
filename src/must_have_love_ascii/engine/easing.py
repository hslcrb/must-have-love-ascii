"""Easing, interpolation and small maths helpers used by every act."""
from __future__ import annotations

import math


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if x < lo else hi if x > hi else x


def clamp01(x: float) -> float:
    return clamp(x, 0.0, 1.0)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def inverse_lerp(a: float, b: float, x: float) -> float:
    if b == a:
        return 0.0
    return clamp01((x - a) / (b - a))


def smoothstep(a: float, b: float, x: float) -> float:
    t = inverse_lerp(a, b, x)
    return t * t * (3.0 - 2.0 * t)


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - pow(-2.0 * t + 2.0, 3.0) / 2.0


def ease_in_out_sine(t: float) -> float:
    return -(math.cos(math.pi * clamp01(t)) - 1.0) / 2.0


def ease_in_out_quad(t: float) -> float:
    t = clamp01(t)
    return 2.0 * t * t if t < 0.5 else 1.0 - pow(-2.0 * t + 2.0, 2.0) / 2.0


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - pow(1.0 - t, 3.0)


def ease_in_cubic(t: float) -> float:
    t = clamp01(t)
    return t * t * t


def ease_out_back(t: float, s: float = 1.70158) -> float:
    t = clamp01(t) - 1.0
    return 1.0 + (s + 1.0) * t * t * t + s * t * t


def pulse(t: float, period: float, phase: float = 0.0) -> float:
    """0..1 sine pulse."""
    return 0.5 + 0.5 * math.sin(2.0 * math.pi * (t / period) + phase)


def fade_window(t: float, start: float, end: float, fade: float = 0.6) -> float:
    """1.0 inside [start, end] with `fade`-second ramps at both edges."""
    if t <= start or t >= end:
        return 0.0
    return min(1.0, (t - start) / fade, (end - t) / fade)
