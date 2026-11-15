"""Act 4 — the light blooms into a 3D ASCII Christmas tree.

A cone of ~4,000 characters, sampled uniformly over the surface (denser at the
wide bottom, where a real tree has more needles), rotated slowly around Y and
projected with a soft perspective. Baubles, a spiral garland, a five-point star
and a trunk are drawn as brighter, larger glyphs. Every point carries its own
twinkle phase so the volume breathes instead of flickering as one body.
"""
from __future__ import annotations

from dataclasses import dataclass

import math

import numpy as np

from .. import palette
from ..engine.easing import clamp01, ease_out_cubic, smoothstep
from ..engine.image import FloatFrame, Grid
from ..engine.projection import project

TAU = 2.0 * math.pi

PINE_CHARS = ".:;irsxXA2S3h5H9GB&@#"
LIGHT_CHARS = "+*xX"
BAUBLE_CHARS = "Oo0@●"
STAR_CHARS = "*+xX♦"


@dataclass
class TreeGeometry:
    xyz: np.ndarray          # (N,3) local space, y up
    colors: np.ndarray       # (N,3)
    chars: np.ndarray        # (N,) glyph strings
    kind: np.ndarray         # (N,) 0 pine, 1 light, 2 bauble, 3 trunk, 4 star
    phase: np.ndarray        # (N,) twinkle phase
    gain: np.ndarray         # (N,) per-point base brightness
    height: float

    @property
    def count(self) -> int:
        return len(self.xyz)


def build_tree(seed: int = 11, needles: int = 4600, baubles: int = 64, height: float = 5.6, radius: float = 2.25) -> TreeGeometry:
    rng = np.random.default_rng(seed)
    H, R = height, radius

    # ---- needles over the cone, uniform in surface area -------------------
    u = rng.random(needles).astype(np.float32)
    y = H * (1.0 - np.sqrt(u))
    y = np.clip(y, 0.0, H)
    rad = R * np.clip(1.0 - y / H, 0.02, 1.0) ** 0.92
    ang = rng.random(needles).astype(np.float32) * TAU
    # scalloped silhouette + shell thickness, so it reads as a volume not a cone
    noise = rng.random(needles).astype(np.float32) - 0.5
    rad = rad * (1.0 + 0.055 * np.sin(ang * 7.0 + y * 2.4) + 0.035 * np.sin(y * 7.4) + 0.06 * noise)
    shell = 0.70 + 0.30 * rng.random(needles).astype(np.float32) ** 0.6
    x = np.cos(ang) * rad * shell
    z = np.sin(ang) * rad * shell
    needles_xyz = np.stack([x, y, z], axis=1).astype(np.float32)

    # depth tint: far needles darker & cooler, near ones lit
    depth = (z / max(R, 1e-6)).astype(np.float32)
    shade = np.clip((depth + 1.0) * 0.5, 0.0, 1.0)
    base_dark = np.array(palette.PINE_SHADOW, dtype=np.float32)
    base_mid = np.array(palette.PINE, dtype=np.float32)
    base_lit = np.array(palette.PINE_LIT, dtype=np.float32)
    hi = np.array(palette.PINE_HIGHLIGHT, dtype=np.float32)
    t1 = shade[:, None]
    needle_cols = base_dark * (1 - t1) + base_mid * t1
    sparkle = np.clip((shade - 0.72) / 0.28, 0.0, 1.0)[:, None]
    needle_cols = needle_cols * (1 - sparkle) + base_lit * sparkle
    rnd_spark = rng.random(needles) < 0.05
    needle_cols[rnd_spark] = hi * 0.75

    # colour patches: the reference tree is not one green — gold, silver and teal
    # clusters sit on it like light falling through branches
    patch = 0.5 + 0.5 * np.sin(ang * 2.3 + y * 3.1)
    gold_m = patch > 0.86
    silver_m = patch < 0.10
    teal_m = (patch > 0.50) & (patch < 0.56)
    needle_cols[gold_m] = (needle_cols[gold_m] * 0.35
                           + np.array(palette.GOLD, dtype=np.float32) * 0.65)
    needle_cols[silver_m] = (needle_cols[silver_m] * 0.30
                             + np.array(palette.BAUBLE_SILVER, dtype=np.float32) * 0.70)
    needle_cols[teal_m] = (needle_cols[teal_m] * 0.45
                           + np.array(palette.AURORA_TEAL, dtype=np.float32) * 0.55)

    ci = rng.integers(0, len(PINE_CHARS), needles)
    needle_chars = np.array([PINE_CHARS[c] for c in ci])
    # sparser characters toward the top, denser at the bottom (reads as needled mass)
    topmask = y > H * 0.72
    needle_chars[topmask] = np.array([PINE_CHARS[min(len(PINE_CHARS) - 1, 4 + int(v))] for v in (rng.random(topmask.sum()) * 8)])

    # ---- trunk -----------------------------------------------------------
    n_trunk = 90
    ty = rng.uniform(-0.28, 0.22, n_trunk).astype(np.float32)
    ta = rng.random(n_trunk).astype(np.float32) * TAU
    tr = 0.26 * (0.7 + 0.3 * rng.random(n_trunk)).astype(np.float32)
    trunk_xyz = np.stack([np.cos(ta) * tr, ty, np.sin(ta) * tr], axis=1).astype(np.float32)
    trunk_cols = np.tile((np.array(palette.TRUNK, dtype=np.float32) * 0.75), (n_trunk, 1))
    trunk_cols *= (0.7 + 0.5 * rng.random((n_trunk, 1))).astype(np.float32)
    trunk_chars = np.array([PINE_CHARS[3 + int(v)] for v in rng.random(n_trunk) * 6])

    # ---- baubles ---------------------------------------------------------
    by = rng.uniform(0.15, 0.92, baubles).astype(np.float32) * H
    brad = R * np.clip(1.0 - by / H, 0.02, 1.0) ** 0.92 * 1.015
    bang = rng.random(baubles).astype(np.float32) * TAU
    bauble_xyz = np.stack([np.cos(bang) * brad, by, np.sin(bang) * brad], axis=1).astype(np.float32)
    bpalette = [palette.BAUBLE_RED, palette.BAUBLE_GOLD, palette.BAUBLE_SILVER, palette.BAUBLE_BLUE, palette.BAUBLE_PINK]
    bpick = rng.integers(0, len(bpalette), baubles)
    bauble_cols = np.array([bpalette[i] for i in bpick], dtype=np.float32)
    bauble_chars = np.array([BAUBLE_CHARS[int(v)] for v in rng.integers(0, len(BAUBLE_CHARS), baubles)])

    # ---- spiral garland --------------------------------------------------
    n_light = 150
    gl_t = np.linspace(0.0, 1.0, n_light, dtype=np.float32)
    gl_y = H * (1.0 - gl_t) * 0.95 + 0.08
    gl_r = R * np.clip(1.0 - gl_y / H, 0.02, 1.0) ** 0.92 * 1.05
    gl_ang = gl_t * np.pi * 4.6 + 1.9
    light_xyz = np.stack([np.cos(gl_ang) * gl_r, gl_y, np.sin(gl_ang) * gl_r], axis=1).astype(np.float32)
    warm = np.array(palette.GOLD_LIGHT, dtype=np.float32)
    light_cols = np.tile(warm, (n_light, 1)) * (0.55 + 0.45 * rng.random((n_light, 1))).astype(np.float32)
    light_chars = np.array([LIGHT_CHARS[int(v)] for v in rng.integers(0, len(LIGHT_CHARS), n_light)])

    # ---- star topper -----------------------------------------------------
    # Two flat five-point stars crossed at 90°, so the topper never turns edge-on
    # and vanish while the tree rotates.
    def star_outline(k: int, rot: np.ndarray) -> np.ndarray:
        idx = np.arange(k, dtype=np.float32)
        a = (idx / k) * TAU
        r_in, r_out, spikes = 0.13, 0.34, 5
        rr = r_out - (r_out - r_in) * (1.0 - np.abs(np.cos(spikes * a / 2.0)) ** 0.55)
        pts = np.stack([np.cos(a) * rr, np.sin(a) * rr, np.zeros(k, dtype=np.float32)], axis=1)
        return (pts @ rot.T).astype(np.float32)

    k = 340
    z_rot = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=np.float32)
    x_rot = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], dtype=np.float32)
    star_a = star_outline(k, z_rot)
    star_b = star_outline(k, x_rot)
    star_xyz = np.concatenate([star_a, star_b], axis=0)
    star_xyz[:, 1] += H + 0.36
    star_xyz += rng.normal(0, 0.004, star_xyz.shape).astype(np.float32)
    k_all = len(star_xyz)
    star_cols = np.tile(np.array(palette.GOLD_LIGHT, dtype=np.float32), (k_all, 1))
    star_cols[: k_all // 4] = np.array(palette.GOLD_WHITE, dtype=np.float32)
    star_chars = np.array([STAR_CHARS[int(v)] for v in rng.integers(0, len(STAR_CHARS), k_all)])

    xyz = np.concatenate([needles_xyz, trunk_xyz, bauble_xyz, light_xyz, star_xyz], axis=0)
    colors = np.concatenate([needle_cols, trunk_cols, bauble_cols, light_cols, star_cols], axis=0).astype(np.float32)
    chars = np.concatenate([needle_chars, trunk_chars, bauble_chars, light_chars, star_chars])
    kind = np.concatenate(
        [
            np.zeros(needles, dtype=np.int8),
            np.full(n_trunk, 3, dtype=np.int8),
            np.full(baubles, 2, dtype=np.int8),
            np.full(n_light, 1, dtype=np.int8),
            np.full(k_all, 4, dtype=np.int8),
        ]
    )
    phase = rng.random(len(xyz)).astype(np.float32) * TAU
    gain = np.concatenate(
        [
            np.full(needles, 0.44),
            np.full(n_trunk, 0.32),
            np.full(baubles, 1.35),
            np.full(n_light, 0.5),
            np.full(k_all, 0.30),
        ]
    ).astype(np.float32)
    return TreeGeometry(xyz, colors, chars, kind, phase, gain, H)


def draw_tree(
    frame: FloatFrame,
    grid: Grid,
    tree: TreeGeometry,
    t: float,
    *,
    yaw: float = 0.0,
    pitch: float = 0.0,
    grow: float = 1.0,
    gold: float = 0.0,
    gain: float = 1.0,
    center: tuple[float, float] = (540.0, 690.0),
    focal: float = 1500.0,
    dist: float = 9.4,
    scale: float = 1.0,
) -> dict:
    """Draw the tree; returns telemetry (letters drawn, rotation in degrees)."""
    if gain <= 0.0 or grow <= 0.0:
        return {"letters": 0, "rotation": float(np.degrees(yaw)) % 360.0}

    xy, near = project(tree.xyz, yaw=yaw, pitch=pitch, dist=dist, focal=focal, center=center, scale=scale)

    # grow: reveal from the trunk upward with a soft glowing edge
    reveal = tree.xyz[:, 1] / (tree.height + 1.0)
    visible = reveal <= grow * 1.12
    edge = np.clip((grow * 1.12 - reveal) / 0.10, 0.0, 1.0)

    atlas = grid.atlas
    colors = tree.colors
    if gold > 0.0:
        g = np.array(palette.GOLD, dtype=np.float32)
        # needles take the gold light, but the baubles and the star keep their own colour
        tint = np.where((tree.kind == 0).reshape(-1, 1), 0.30 * gold, 0.0).astype(np.float32)
        colors = colors * (1.0 - tint) + g * tint

    # Slight time-based twinkle, per point.
    tw = 0.72 + 0.28 * np.sin(tree.phase + t * (1.4 + tree.phase % 1.3))
    depths = np.clip(0.55 + 0.85 * near, 0.15, 1.6)
    amps = tree.gain * tw * depths * edge * gain

    order = np.argsort(near)  # far first, near over the top
    n_drawn = 0
    xs = xy[:, 0]
    ys = xy[:, 1]
    for i in order:
        if not visible[i] or amps[i] < 0.03:
            continue
        x = int(xs[i])
        y = int(ys[i])
        if x < -8 or y < -8 or x > frame.width + 8 or y > frame.height + 8:
            continue
        frame.stamp(atlas.mask(str(tree.chars[i])), x, y, colors[i], float(amps[i]))
        n_drawn += 1

    return {"letters": n_drawn, "rotation": float(np.degrees(yaw)) % 360.0}


def light_rain(
    frame: FloatFrame,
    grid: Grid,
    t: float,
    *,
    top_row: float = 60.0,
    bottom_row: float | None = None,
    count: int = 220,
    gain: float = 0.5,
    seed: int = 3,
) -> int:
    """Vertical dashed motes falling under the tree (the reference's light rain)."""
    if gain <= 0:
        return 0
    atlas = grid.atlas
    rng = np.random.default_rng(seed)
    bottom = float(bottom_row if bottom_row is not None else grid.rows)
    cols = rng.integers(0, grid.cols, count)
    phase = rng.random(count)
    speed = 0.045 + rng.random(count) * 0.10
    tone = rng.random(count)
    drawn = 0
    for i in range(count):
        span = max(1.0, bottom - top_row)
        row = top_row + ((phase[i] + speed[i] * t) % 1.0) * span
        fade = 1.0 - (row - top_row) / span
        ch = "|" if tone[i] > 0.75 else (":" if tone[i] > 0.35 else ".")
        colr = palette.mix(palette.AURORA_ICE, palette.GOLD_LIGHT, tone[i])
        frame.stamp(atlas.mask(ch), grid.cell_x(cols[i]), grid.cell_y(row), colr, gain * (0.25 + 0.75 * fade))
        drawn += 1
    return drawn


def soft_glow(frame: FloatFrame, t: float, intensity: float, center=(540.0, 620.0)) -> None:
    """The '흐려짐' bloom that pools light around the tree before the gold arrives."""
    if intensity <= 0:
        return
    breath = 0.92 + 0.08 * np.sin(t * 1.7)
    frame.disc(center[0], center[1], 300.0, palette.GOLD_DEEP, 0.10 * intensity * breath, soft=260.0)
    frame.disc(center[0], center[1] - 120, 150.0, palette.GOLD_ROSE, 0.08 * intensity, soft=150.0)
