"""Golden bells, snow, fireworks and the light that orbits.

The bells are drawn from their silhouette: a crown, a body that
flares into a bright rim, a clapper below. They hang on a string and
swing, and the swing drags a couple of sound arcs behind them. The
snow drifts at three sizes, the fireworks open on the bar lines, and
the light trails circle the tree like a slow planet.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .. import palette
from ..engine.easing import smoothstep
from ..engine.image import FloatFrame, Grid

TAU = 2.0 * math.pi

#: (start, x, y, colour index, particles, speed px/s, life s)
BURSTS = (
    (6.60, 286, 268, 0, 26, 210, 1.9),
    (8.40, 796, 214, 2, 22, 190, 1.7),
    (10.30, 540, 158, 1, 30, 230, 2.0),
    (13.10, 208, 402, 3, 20, 180, 1.6),
    (15.10, 878, 356, 4, 22, 190, 1.7),
    (17.40, 540, 236, 0, 26, 210, 1.8),
    (19.50, 300, 300, 6, 24, 200, 1.8),
    (22.00, 232, 262, 5, 26, 200, 1.9),
    (24.30, 848, 300, 2, 24, 195, 1.8),
    (26.60, 540, 216, 8, 34, 240, 2.2),
    (29.20, 330, 380, 1, 24, 200, 1.8),
    (31.00, 760, 400, 7, 22, 190, 1.7),
    (32.80, 252, 292, 0, 30, 230, 2.1),
    (32.90, 540, 204, 6, 32, 240, 2.2),
    (33.00, 828, 292, 2, 30, 230, 2.1),
    (35.30, 360, 340, 4, 24, 200, 1.8),
    (36.60, 720, 320, 3, 24, 200, 1.8),
    (37.95, 540, 268, 8, 30, 230, 2.2),
    (39.10, 300, 420, 5, 26, 210, 2.0),
    (39.20, 790, 420, 1, 26, 210, 2.0),
)


@dataclass
class Bell:
    x: float
    y: float
    size: float
    period: float
    phase: float
    swing: float
    colour: tuple


def build_bells() -> list[Bell]:
    """Where the bells hang, and how each one swings."""
    return [
        Bell(x=190, y=250, size=88, period=3.1, phase=0.2,
             swing=0.13, colour=palette.BELL_GOLD),
        Bell(x=886, y=196, size=104, period=2.7, phase=1.5,
             swing=0.15, colour=palette.BELL_GOLD),
        Bell(x=118, y=470, size=64, period=3.4, phase=2.6,
             swing=0.10, colour=palette.TOPAZ),
        Bell(x=962, y=452, size=60, period=2.9, phase=4.0,
             swing=0.12, colour=palette.BELL_GOLD),
    ]


def _radius(s: float) -> float:
    """Half width of the bell at height s (0 crown, 1 rim)."""
    r = 0.30 + 0.62 * s ** 0.55
    if s > 0.86:
        r += 0.24 * ((s - 0.86) / 0.14) ** 1.6
    return r


def _turn(px: float, py: float, ca: float, sa: float):
    return (px * ca - py * sa, px * sa + py * ca)


def draw_bell(frame: FloatFrame, grid: Grid, b: Bell, t: float,
              gain: float = 1.0) -> int:
    """One swinging bell: body, rim, clapper and its sound arcs."""
    if gain <= 0.01:
        return 0
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    ang = b.swing * math.sin(TAU * t / b.period + b.phase)
    ca, sa = math.cos(ang), math.sin(ang)
    px0 = b.x
    py0 = b.y - 0.52 * b.size
    half = b.size * 0.54
    height = b.size * 0.94

    def place(x: float, y: float):
        rx, ry = _turn(x, y, ca, sa)
        return (px0 + rx, py0 + ry)

    prof = []
    for k in range(15):
        s = k / 14.0
        prof.append((_radius(s) * half, s * height))
    left = [place(-x, y) for x, y in prof]
    right = [place(x, y) for x, y in prof]
    drawn = 0

    frame.line((b.x, b.y - 1.85 * b.size), (px0, py0),
               palette.GOLD_DEEP, 0.22 * gain, width=1.8)
    frame.spot(b.x, b.y - 0.1 * b.size, b.size * 0.80,
               b.size * 0.95, b.colour, 0.075 * gain, 2.4)
    # the body: lit, darker at the crown, warmer at the rim
    frame.polygon(right + left[::-1], b.colour, 0.40 * gain)
    low = [place(x, y) for x, y in prof[7:]]
    frame.polygon(low + [place(-x, y) for x, y in prof[7:]][::-1],
                  palette.mix(b.colour, palette.GOLD_WHITE, 0.35),
                  0.26 * gain)
    crown = [place(x, y) for x, y in prof[:6]]
    frame.polygon(crown
                  + [place(-x, y) for x, y in prof[:6]][::-1],
                  palette.BELL_DEEP, 0.16 * gain)
    for i in range(len(prof) - 1):
        frame.line(right[i], right[i + 1],
                   palette.mix(b.colour, palette.GOLD_WHITE, 0.35),
                   gain * 0.30, width=1.6)
        frame.line(left[i], left[i + 1],
                   palette.mix(b.colour, palette.BELL_DEEP, 0.45),
                   gain * 0.24, width=1.6)
    # a few characters inside the body keep it in the ASCII idiom
    for k in (3, 6, 9, 12):
        s = k / 14.0
        x = _radius(s) * half * (0.30 if k % 2 else 0.58)
        q = place(x, s * height)
        frame.stamp(atlas.mask(":"), int(q[0]) // cw * cw,
                    int(q[1]) // ch * ch,
                    palette.mix(b.colour, palette.BELL_WHITE, 0.30),
                    gain * 0.20)
        drawn += 1
    # the rim: a bright lip, and the mouth seen from below
    arcs = (math.pi + k / 12.0 * math.pi for k in range(13))
    rim = [place(math.cos(a) * half * 1.16,
                 height + math.sin(a) * half * 0.20) for a in arcs]
    for k in range(len(rim) - 1):
        frame.line(rim[k], rim[k + 1], palette.GOLD_WHITE,
                   gain * 0.42, width=2.6)
        drawn += 1
    for k in range(3, len(rim) - 3, 2):
        frame.stamp(atlas.mask("+"), int(rim[k][0]) // cw * cw,
                    int(rim[k][1]) // ch * ch, palette.GOLD_WHITE,
                    gain * 0.30)
        drawn += 1
    # the clapper hangs in the mouth and catches the light
    cl = place(0.0, height + half * 0.16)
    frame.spot(cl[0], cl[1], half * 0.34, half * 0.34,
               palette.GOLD_WHITE, 0.22 * gain, 2.0)
    frame.stamp(atlas.mask("@"), int(cl[0]) // cw * cw,
                int(cl[1]) // ch * ch, palette.GOLD_WHITE,
                gain * 0.9)
    # sound arcs, unevenly pulsed, on both sides
    pulse = 0.55 + 0.45 * math.sin(
        TAU * t / b.period + b.phase + 1.1)
    for side in (-1.0, 1.0):
        for ring in range(2):
            r = b.size * (0.76 + 0.26 * ring)
            for k in range(7):
                a = -0.55 + k * 0.185
                x = b.x + side * math.cos(a) * r
                y = b.y - 0.20 * b.size + math.sin(a) * r * 0.62
                frame.stamp(atlas.mask("-" if ring else "."),
                            int(x) // cw * cw, int(y) // ch * ch,
                            palette.GOLD_LIGHT,
                            gain * pulse * (0.34 - 0.10 * ring))
                drawn += 1
    return drawn


def swing_bells(frame: FloatFrame, grid: Grid, bells: list[Bell],
                t: float, gain: float = 1.0) -> dict:
    """Act 2: the bells arrive one by one and start to ring."""
    drawn = 0
    for i, b in enumerate(bells):
        a = smoothstep(6.2 + 0.35 * i, 7.1 + 0.35 * i, t)
        if a <= 0.0:
            continue
        drawn += draw_bell(frame, grid, b, t, gain * a)
    return {"letters": drawn, "lights": len(bells)}


# ------------------------------------------------------------------
# snow and stardust
# ------------------------------------------------------------------
class Snow:
    """Snowflakes at three sizes, wrapping down the frame."""

    def __init__(self, seed: int = 5, count: int = 280):
        rng = np.random.default_rng(seed)
        self.n = count
        self.x = rng.random(count).astype(np.float32)
        self.y = rng.random(count).astype(np.float32)
        speed = 0.045 + rng.random(count) * 0.085
        self.speed = speed.astype(np.float32)
        sway = 6.0 + rng.random(count) * 26.0
        self.sway = sway.astype(np.float32)
        self.phase = (rng.random(count) * TAU).astype(np.float32)
        self.size = rng.integers(0, 3, count)
        self.hue = rng.random(count).astype(np.float32)
        self.gain = (0.25 + rng.random(count) ** 1.4 * 0.95).astype(
            np.float32)

    def draw(self, frame: FloatFrame, grid: Grid, t: float, *,
             gain: float = 1.0, top: float = 0.0,
             bottom: float = 1215.0) -> int:
        if gain <= 0.01:
            return 0
        atlas = grid.atlas
        cw, ch = atlas.cell_w, atlas.cell_h
        span = bottom - top
        drawn = 0
        for i in range(self.n):
            f = (self.y[i] + self.speed[i] * t) % 1.0
            y = top + f * span
            x = (self.x[i] * 1080.0
                 + math.sin(t * 0.7 + self.phase[i]) * self.sway[i])
            if x < -20.0 or x > 1100.0:
                continue
            big = int(self.size[i])
            glyph = ("*", "+", ".")[big]
            col = palette.mix(palette.SNOW, palette.SNOW_ICE,
                              float(self.hue[i]))
            a = gain * float(self.gain[i]) * (0.55 + 0.30 * big)
            frame.stamp(atlas.mask(glyph), int(x) // cw * cw,
                        int(y) // ch * ch, col, a)
            drawn += 1
            if big == 2:
                frame.spot(x, y, 6.0, 6.0, palette.SNOW_ICE,
                           0.09 * gain, 2.2)
        return drawn


# ------------------------------------------------------------------
# fireworks and orbiting light
# ------------------------------------------------------------------
def fireworks(frame: FloatFrame, grid: Grid, t: float,
              gain: float = 1.0, scale: float = 1.0) -> int:
    """Jewel bursts on the bar lines, with falling trails."""
    if gain <= 0.01:
        return 0
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    wheel = palette.BURST_WHEEL
    drawn = 0
    for bi, (t0, x, y, ci, n, speed, life) in enumerate(BURSTS):
        dt = t - t0
        if dt < 0.0 or dt > life:
            continue
        col = wheel[ci % len(wheel)]
        fade = (1.0 - dt / life) ** 1.6
        frame.spot(x, y, 130.0 * scale, 130.0 * scale, col,
                   0.16 * gain * math.exp(-dt * 3.2), 2.6)
        frame.spot(x, y, 26.0 * scale, 26.0 * scale,
                   palette.GOLD_WHITE,
                   0.30 * gain * math.exp(-dt * 5.0), 2.0)
        for k in range(n):
            ang = k / n * TAU + 0.37 * math.sin(bi * 2.1 + k)
            spd = speed * (0.72 + 0.28 * math.sin(k * 1.7 + bi))
            r = spd * dt * (1.0 - 0.30 * dt / life) * scale
            px = x + math.cos(ang) * r
            py = y + math.sin(ang) * r + 42.0 * dt * dt
            a = gain * fade * (0.55 + 0.45 * math.cos(k * 2.3))
            glyph = ("*" if fade > 0.55
                     else ("+" if fade > 0.25 else "."))
            frame.stamp(atlas.mask(glyph), int(px) // cw * cw,
                        int(py) // ch * ch, col, a * 1.5)
            tx = int(x + math.cos(ang) * r * 0.86) // cw * cw
            ty = int(y + math.sin(ang) * r * 0.86) // ch * ch
            frame.stamp(atlas.mask("."), tx, ty,
                        palette.mix(col, palette.GOLD_WHITE, 0.4),
                        a * 0.6)
            drawn += 2
    return drawn


def orbit_trails(frame: FloatFrame, grid: Grid, t: float,
                 gain: float = 1.0, center=(540.0, 560.0),
                 rx: float = 300.0, ry: float = 84.0,
                 depth: float = 30.0) -> int:
    """Light particles circling the tree, each with a tail."""
    if gain <= 0.01:
        return 0
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    cx, cy = center
    drawn = 0
    for i in range(3):
        speed = 0.55 + 0.13 * i
        phase = i * 2.1
        for k in range(9):
            a = t * speed - k * 0.075 + phase
            px = cx + math.cos(a) * rx
            bob = math.cos(a + 1.2) * depth * 0.2
            py = cy + math.sin(a) * ry + bob
            col = palette.wheel(0.10 + i * 0.22 + t * 0.03)
            amp = (gain * (0.55 - 0.05 * k)
                   * (0.5 + 0.5 * math.cos(a * 2)))
            if amp <= 0.02:
                continue
            glyph = "@" if k == 0 else ("+" if k < 3 else ".")
            frame.stamp(atlas.mask(glyph), int(px) // cw * cw,
                        int(py) // ch * ch, col, amp * 1.4)
            drawn += 1
    return drawn


def light_pillars(frame: FloatFrame, t: float, gain: float = 1.0,
                  xs=(300.0, 524.0, 768.0, 142.0, 944.0)) -> None:
    """Columns of warm light climbing out of the presents."""
    if gain <= 0.01:
        return
    for i, x in enumerate(xs):
        sway = 10.0 * math.sin(t * 1.4 + i)
        h = 240.0 + 90.0 * math.sin(t * 1.1 + i * 1.7)
        frame.line((x, 792.0), (x + sway, 792.0 - h),
                   palette.GOLD_LIGHT, 0.045 * gain, width=3.0)
        frame.spot(x + sway, 792.0 - h, 26.0, 40.0, palette.GOLD,
                   0.08 * gain, 2.2)


def grand_finale(frame: FloatFrame, grid: Grid, t: float,
                 gain: float = 1.0) -> int:
    """The last chorus: bursts, pillars and a sky of sparks."""
    if gain <= 0.01:
        return 0
    drawn = fireworks(frame, grid, t, gain=gain * 1.15, scale=1.10)
    light_pillars(frame, t, gain)
    beat = 0.5 + 0.5 * math.sin((t - 32.8) * 4.2)
    frame.spot(540.0, 430.0, 420.0, 380.0, palette.GOLD,
               0.035 * gain * (0.5 + 0.5 * beat), 2.2)
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    for k in range(26):
        ph = (k * 0.61 + t * 0.12) % 1.0
        x = 90.0 + ((k * 173.0) % 900.0)
        y = 1215.0 - ph * 900.0
        col = palette.wheel(k * 0.09 + t * 0.02)
        frame.stamp(atlas.mask("+" if k % 3 else "."),
                    int(x) // cw * cw, int(y) // ch * ch, col,
                    gain * 0.55 * (0.4 + 0.6 * (1.0 - ph)))
        drawn += 1
    return drawn
