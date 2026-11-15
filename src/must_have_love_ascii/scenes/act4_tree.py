"""Act 4: the 3D ASCII Christmas tree, and the light around it.

The tree is a cone of needles, with brighter branch arms spiralling
up it, a ring of needles at each tier, jewel ornaments on the tips,
little bulbs that breathe out of step, two gold garlands winding
through the volume and a trunk below. It rotates around Y and is
projected with a soft perspective, and every point is lit at draw
time from an upper right key light, so the right flank turns royal
gold while the left keeps a cool emerald edge. The topper is a
filled five point star with a starburst.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw

from .. import palette
from ..ascii_lyrics import mask_to_cells
from ..engine.easing import smoothstep
from ..engine.image import FloatFrame, Grid
from ..engine.projection import project, rotate

TAU = 2.0 * math.pi

NEEDLE_CHARS = ".:;~*=+xXsi"
#: one ramp per kind, dim to bright: brightness picks the glyph
CHARS_BY_KIND = (
    ".,:;+*xX#%@",
    "+*xX@",
    "O0@",
    ".|:|x",
    "oO0@",
)
TIP_CHARS = "+*xX"
ORNAMENT_CHARS = "Oo0@"
GEM_COLORS = (palette.RUBY, palette.EMERALD, palette.SAPPHIRE,
              palette.TOPAZ, palette.AMETHYST, palette.PEARL)
BULB_COLORS = (palette.GOLD_LIGHT, palette.GOLD_WHITE,
               palette.CHERRY, palette.ICE_BLUE, palette.LIME,
               palette.VIOLET_LIGHT, palette.ROSE_LIGHT)


@dataclass
class TreeGeometry:
    xyz: np.ndarray       # (N,3) local space, y up
    colors: np.ndarray    # (N,3) base colour
    chars: np.ndarray     # (N,) glyph strings
    kind: np.ndarray      # (N,) 0 needle 1 garland 2 gem 3 trunk
    phase: np.ndarray     # (N,) twinkle phase
    gain: np.ndarray      # (N,) per point base brightness
    normal: np.ndarray    # (N,3) normal for the key light
    height: float

    @property
    def count(self) -> int:
        return len(self.xyz)


def _emerald(f: np.ndarray, rnd: np.ndarray) -> np.ndarray:
    """Emerald body: deep at the base, bright at the crown."""
    deep = np.array(palette.PINE_SHADOW, dtype=np.float32)
    mid = np.array(palette.PINE, dtype=np.float32)
    lit = np.array(palette.PINE_LIT, dtype=np.float32)
    hi = np.array(palette.PINE_HIGHLIGHT, dtype=np.float32)
    t = f[:, None]
    cols = deep * (1.0 - t) * 0.45 + mid * (0.55 + 0.45 * t)
    spark = np.clip((f - 0.45) / 0.55, 0.0, 1.0)[:, None]
    cols = cols * (1 - spark) + lit * spark
    gold = np.clip(rnd - 0.86, 0.0, 0.14)[:, None] * 6.0
    warm = np.array(palette.GOLD_LIGHT, dtype=np.float32)
    cols = cols * (1 - gold) + warm * gold
    crown = np.clip((f - 0.92) / 0.08, 0.0, 1.0)[:, None]
    return cols * (1 - crown) + hi * crown * 0.30


def build_tree(seed: int = 11, height: float = 6.6,
               radius: float = 2.80,
               tiers: int = 16) -> TreeGeometry:
    """Sample a tree: shell, arms, tiers, gems, bulbs and garlands.
    """
    rng = np.random.default_rng(seed)
    H, R = height, radius
    pts: list = []
    cols: list = []
    chars: list = []
    kinds: list = []
    gains: list = []
    normals: list = []

    def add(p, c, ch, kind, gain, nrm):
        pts.append(np.asarray(p, dtype=np.float32).reshape(3))
        cols.append(np.asarray(c, dtype=np.float32).reshape(3))
        chars.append(ch)
        kinds.append(kind)
        gains.append(float(gain))
        normals.append(np.asarray(nrm, dtype=np.float32).reshape(3))

    def pick() -> str:
        return NEEDLE_CHARS[int(rng.integers(0, len(NEEDLE_CHARS)))]

    # the needle shell: a cone with scalloped branch edges
    n_shell = 2500
    u = rng.random(n_shell)
    y = H * (1.0 - np.sqrt(u))
    f = y / H
    ang = rng.random(n_shell) * TAU
    rad = R * np.clip(1.0 - f, 0.02, 1.0) ** 0.90
    scallop = (1.0 + 0.055 * np.sin(ang * 9.0 + y * 2.6)
               + 0.030 * np.sin(y * 6.3))
    rad = rad * scallop * (1.0 + 0.06 * (rng.random(n_shell) - 0.5))
    shell = 0.88 + 0.12 * rng.random(n_shell)
    x = np.cos(ang) * rad * shell
    z = np.sin(ang) * rad * shell
    base = _emerald(f, rng.random(n_shell))
    tint = rng.random(n_shell)
    teal = (tint > 0.80) & (tint < 0.90)
    pearl = (tint > 0.90) & (tint < 0.95)
    aqua = np.array(palette.AURORA_TEAL, dtype=np.float32)
    pale = np.array(palette.PEARL, dtype=np.float32)
    base[teal] = 0.55 * base[teal] + 0.45 * aqua
    base[pearl] = 0.55 * base[pearl] + 0.45 * pale
    for i in range(n_shell):
        crown = 1.0 - 0.42 * max(0.0, (float(f[i]) - 0.78) / 0.22)
        add((x[i], y[i], z[i]), base[i], pick(), 0,
            (0.40 + 0.30 * float(f[i])) * crown, (x[i], 0.32, z[i]))

    # branch arms: brighter ridges spiralling up the cone
    for tier in range(tiers):
        f = (tier + 0.5) / tiers
        y0 = H * f * 0.96 + 0.12
        r_t = R * (1.0 - f) ** 0.90
        n_arms = 9
        for a in range(n_arms):
            ang0 = tier * 0.55 + a * TAU / n_arms
            for k in range(11):
                s = (k + 1.0) / 11.0
                rr = r_t * (0.30 + 0.70 * s) * 1.01
                ak = ang0 + 0.22 * s
                xx = math.cos(ak) * rr
                zz = math.sin(ak) * rr
                yy = y0 - 0.11 * s ** 1.4
                yy += 0.03 * (rng.random() - 0.5)
                warm = rng.random() < 0.30
                base_c = (palette.GOLD_LIGHT if warm
                          else palette.PINE_LIT)
                c = np.array(base_c, dtype=np.float32)
                c *= 0.80 + 0.30 * rng.random()
                add((xx, yy, zz), c,
                    TIP_CHARS[int(rng.integers(0, 4))], 0,
                    0.72 + 0.30 * s, (xx, 0.25, zz))

    # branch tiers: a ring of brighter needles at each layer,
    # drooping at the tips, so the cone reads as a fir and not as a
    # haze
    for tier in range(13):
        f = (tier + 0.75) / 13.0
        yy0 = H * f * 0.97
        r_t = R * (1.0 - f) ** 0.90
        n = 54
        for k in range(n):
            a = k / n * TAU + tier * 0.42
            rr = r_t * (0.84 + 0.18 * rng.random())
            drop = 0.12 * (rr / max(r_t, 1e-3)) ** 2
            xx, zz = math.cos(a) * rr, math.sin(a) * rr
            c = np.array(palette.PINE_LIT, dtype=np.float32)
            c *= 0.85 + 0.35 * rng.random()
            add((xx, yy0 - drop, zz), c,
                TIP_CHARS[int(rng.integers(0, 4))], 0,
                0.58 + 0.22 * rng.random(), (xx, 0.12, zz))

    # interior filler: just enough volume to read as a cone
    for _ in range(300):
        f = rng.random() ** 0.8
        yy = H * f * 0.94 + 0.16
        rr = R * (1.0 - f) ** 0.90 * rng.uniform(0.10, 0.80)
        a = rng.random() * TAU
        xx, zz = math.cos(a) * rr, math.sin(a) * rr
        seed_col = np.array([rng.random()])
        c = _emerald(np.array([f]), seed_col)[0] * 0.5
        add((xx, yy, zz), c,
            NEEDLE_CHARS[int(rng.integers(0, 5))], 0, 0.16,
            (xx, 0.4, zz))

    # trunk
    for _ in range(60):
        yy = rng.uniform(-0.30, 0.24)
        a = rng.random() * TAU
        rr = 0.26 * (0.7 + 0.3 * rng.random())
        xx, zz = math.cos(a) * rr, math.sin(a) * rr
        c = np.array(palette.TRUNK, dtype=np.float32) * 0.9
        add((xx, yy, zz), c,
            NEEDLE_CHARS[int(rng.integers(2, 7))], 3, 0.26,
            (xx, 0.0, zz))

    # jewel ornaments on the outer shell
    for _ in range(150):
        f = rng.uniform(0.06, 0.96)
        yy = H * f * 0.96 + 0.10
        r_t = R * (1.0 - f) ** 0.90 * rng.uniform(0.96, 1.04)
        a = rng.random() * TAU
        xx, zz = math.cos(a) * r_t, math.sin(a) * r_t
        gem = GEM_COLORS[int(rng.integers(0, len(GEM_COLORS)))]
        c = np.array(gem, dtype=np.float32)
        ch = ORNAMENT_CHARS[int(rng.integers(0,
            len(ORNAMENT_CHARS)))]
        add((xx, yy - 0.04, zz), c, ch, 2, 1.5, (xx, 0.2, zz))

    # little bulbs: the lights that make the tree breathe
    for _ in range(260):
        f = rng.uniform(0.04, 0.97)
        yy = H * f * 0.97 + 0.08
        r_t = R * (1.0 - f) ** 0.90 * rng.uniform(1.01, 1.08)
        a = rng.random() * TAU
        xx, zz = math.cos(a) * r_t, math.sin(a) * r_t
        c = np.array(BULB_COLORS[int(rng.integers(0,
            len(BULB_COLORS)))],
                     dtype=np.float32)
        add((xx, yy, zz), c, "oO0"[int(rng.integers(0, 3))], 4,
            0.62 + 0.22 * rng.random(), (xx, 0.3, zz))

    # two gold garlands spiralling around the volume
    for band in range(2):
        n = 220
        for k in range(n):
            s = (k + 0.5) / n
            yy = 0.34 + s * (H - 0.62)
            f = yy / H
            r_t = R * max(0.04, 1.0 - f) ** 0.90 * 1.045
            a = s * TAU * 2.4 + band * math.pi + 0.35
            xx, zz = math.cos(a) * r_t, math.sin(a) * r_t
            tw = 0.60 + 0.40 * math.sin(k * 1.6 + band)
            c = np.array(palette.GOLD_LIGHT, dtype=np.float32) * tw
            add((xx, yy, zz), c,
                TIP_CHARS[int(rng.integers(0, 4))], 1,
                0.95 * tw, (xx, 0.2, zz))

    xyz = np.array(pts, dtype=np.float32)
    colors = np.array(cols, dtype=np.float32)
    normals = np.array(normals, dtype=np.float32)
    ln = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = normals / np.maximum(ln, 1e-5)
    return TreeGeometry(
        xyz=xyz,
        colors=colors,
        chars=np.array(chars),
        kind=np.array(kinds, dtype=np.int8),
        phase=rng.random(len(xyz)).astype(np.float32) * TAU,
        gain=np.array(gains, dtype=np.float32),
        normal=normals,
        height=H,
    )


LIGHT = np.array([0.46, 0.58, 0.67], dtype=np.float32)
LIGHT /= np.linalg.norm(LIGHT)


def _star_mask(radius: int) -> np.ndarray:
    """Filled five point star, supersampled twice, as a mask."""
    size = radius * 2 + 4
    ss = 2
    img = Image.new("L", (size * ss, size * ss), 0)
    d = ImageDraw.Draw(img)
    cx = cy = size * ss / 2.0
    r_out = radius * ss * 0.94
    r_in = r_out * 0.43
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    d.polygon(pts, fill=255)
    img = img.resize((size, size), Image.LANCZOS)
    return np.asarray(img, dtype=np.float32) / 255.0


def _star_points(cx: float, cy: float,
                 radius: float) -> list[tuple[float, float]]:
    pts = []
    r_in = radius * 0.43
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = radius if i % 2 == 0 else r_in
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


_STAR_CACHE: dict = {}


def draw_topper(frame: FloatFrame, grid: Grid, cx: float, cy: float,
                radius: float, gain: float) -> int:
    """The topper: a sharp five point star and a starburst."""
    if gain <= 0:
        return 0
    r = max(8, int(round(radius)))
    cw, ch = grid.atlas.cell_w, grid.atlas.cell_h
    key = (r, cw, ch)
    if key not in _STAR_CACHE:
        mask = _star_mask(r)
        cells, dims = mask_to_cells(mask, cw, ch,
                                    palette.RAMP_STAR,
                                    threshold=0.12)
        _STAR_CACHE[key] = (cells, dims, mask)
    cells, dims, mask = _STAR_CACHE[key]
    atlas = grid.atlas
    x0 = int(cx - mask.shape[1] // 2)
    y0 = int(cy - mask.shape[0] // 2)
    drawn = 0

    pts = _star_points(cx, cy, radius * 0.94)
    frame.polygon(pts, palette.GOLD_DEEP, 0.18 * gain)
    ccx = mask.shape[1] / 5.0 / cw
    ccy = mask.shape[0] / 5.0 / ch
    hot_span = max(1.0, radius / 5.0 / cw)
    for cell in cells:
        v = cell.ink
        rr = ((cell.col - ccx) ** 2 + (cell.row - ccy) ** 2) ** 0.5
        hot = max(0.0, 1.0 - rr / hot_span)
        col = palette.mix(palette.GOLD, palette.GOLD_WHITE,
                          min(1.0, 0.10 + 0.55 * hot))
        frame.stamp(atlas.mask(str(cell.char)),
                    x0 + cell.col * cw, y0 + cell.row * ch,
                    col, gain * (0.45 + 0.70 * v))
        drawn += 1
    for i in range(10):
        frame.line(pts[i], pts[(i + 1) % 10], palette.GOLD_WHITE,
                   0.85 * gain, width=2.4)

    # halo and eight spikes, so the crown really shines
    frame.spot(cx, cy, radius * 1.6, radius * 1.6, palette.GOLD,
               0.065 * gain, 2.6)
    frame.spot(cx, cy, radius * 0.55, radius * 0.55,
               palette.GOLD_LIGHT, 0.18 * gain, 2.0)
    spikes = ((1, 0), (-1, 0), (0, 1), (0, -1),
              (0.7, 0.7), (-0.7, 0.7), (0.7, -0.7), (-0.7, -0.7))
    for k, (dx, dy) in enumerate(spikes):
        far = radius * (1.70 if k < 4 else 1.30)
        frame.line((cx, cy), (cx + dx * far, cy + dy * far),
                   palette.GOLD_LIGHT, 0.11 * gain, width=1.6)
        steps = int(far / 11.0)
        for s in range(1, steps + 1):
            t = s / (steps + 1.0)
            frame.stamp(atlas.mask("+" if t < 0.5 else "."),
                        int(cx + dx * 11.0 * s) - cw // 2,
                        int(cy + dy * 11.0 * s) - ch // 2,
                        palette.GOLD_WHITE,
                        gain * (1.0 - t) ** 1.6 * 0.55)
            drawn += 1
    return drawn


def draw_tree(frame: FloatFrame, grid: Grid, tree: TreeGeometry,
              t: float, *, yaw: float = 0.0, pitch: float = 0.0,
              grow: float = 1.0, gold: float = 0.0,
              gain: float = 1.0,
              center: tuple[float, float] = (540.0, 690.0),
              focal: float = 1500.0, dist: float = 9.4,
              scale: float = 1.0, topper: bool = True,
              topper_grid: Grid | None = None) -> dict:
    """Draw the tree; returns its letters and rotation."""
    deg = float(np.degrees(yaw)) % 360.0
    if gain <= 0.0 or grow <= 0.0:
        return {"letters": 0, "rotation": deg}
    p = rotate(tree.xyz, yaw=yaw, pitch=pitch)
    xy, near = project(p, yaw=0.0, pitch=0.0, dist=dist,
                       focal=focal, center=center, scale=scale)

    reveal = tree.xyz[:, 1] / (tree.height + 0.8)
    visible = reveal <= grow * 1.10
    edge = np.clip((grow * 1.10 - reveal) / 0.07, 0.0, 1.0)

    atlas = grid.atlas
    lam = np.clip(tree.normal @ LIGHT, -1.0, 1.0)
    shade = np.clip(0.30 + 0.92 * lam, 0.14, 1.42)
    rim = np.clip((lam - 0.58) / 0.42, 0.0, 1.0)
    warm = np.array(palette.GOLD_LIGHT, dtype=np.float32)
    colors = tree.colors * shade[:, None]
    colors = (colors * (1.0 - rim[:, None] * 0.50)
              + warm * (rim[:, None] * 0.50))

    if gold > 0.0:
        g = np.array(palette.GOLD_LIGHT, dtype=np.float32)
        needle = (tree.kind == 0).reshape(-1, 1)
        amt = (0.10 + 0.26 * rim)[:, None] * min(1.0, gold)
        mixed = colors * (1.0 - amt) + g * amt
        colors = np.where(needle, mixed, colors)

    tw = 0.68 + 0.32 * np.sin(tree.phase + t * 1.3)
    depth = np.clip(0.42 + 0.85 * near, 0.10, 1.60)
    layer = 0.80 + 0.20 * np.sin(tree.xyz[:, 1] * 15.0 - 1.2)
    amps = tree.gain * tw * depth * edge * layer * gain

    limits = np.array([len(c) - 1 for c in CHARS_BY_KIND])
    lvl = (amps * 3.4).astype(np.int32)
    lvl = np.clip(lvl, 1, limits[tree.kind])
    order = np.argsort(near)
    xs = xy[:, 0]
    ys = xy[:, 1]
    n_drawn = 0
    gems = []
    for i in order:
        if not visible[i] or amps[i] < 0.03:
            continue
        x = int(xs[i])
        y = int(ys[i])
        if x < -10 or y < -10 or x > frame.width + 10:
            continue
        if y > frame.height + 10:
            continue
        ch = CHARS_BY_KIND[tree.kind[i]][int(lvl[i])]
        frame.stamp(atlas.mask(ch), x, y, colors[i], float(amps[i]))
        n_drawn += 1
        if tree.kind[i] == 2:
            gems.append((x, y, colors[i], amps[i]))
    for x, y, c, a in gems:
        frame.spot(x + 4, y + 7, 22.0, 22.0, c,
                   0.18 * min(a, 1.8), 2.2)
        frame.spot(x + 4, y + 7, 9.0, 9.0,
                   palette.mix(c, palette.GOLD_WHITE, 0.60),
                   0.14 * min(a, 1.8), 2.0)

    # bulbs breathe out of step with each other
    for i in order:
        if tree.kind[i] != 4 or not visible[i]:
            continue
        pulse = 0.50 + 0.50 * math.sin(tree.phase[i] + t * 2.3)
        frame.spot(xs[i] + 4, ys[i] + 7, 9.0, 9.0, colors[i],
                   0.13 * float(pulse) * float(amps[i]), 2.0)

    # a few needles carry a real glint, so the tree sparkles as it
    # turns
    for i in order:
        if tree.phase[i] < 5.75 or not visible[i] or amps[i] < 0.20:
            continue
        frame.spot(xs[i] + 4, ys[i] + 7, 7.0, 7.0, colors[i],
                   0.20 * float(amps[i]), 1.8)

    if topper and grow > 0.86:
        top = np.array([[0.0, tree.height + 0.42, 0.0]],
                       dtype=np.float32)
        top = rotate(top, yaw, pitch)
        txy, _ = project(top, yaw=0.0, dist=dist, focal=focal,
                         center=center, scale=scale)
        tx, ty = float(txy[0, 0]), float(txy[0, 1])
        pulse = 0.94 + 0.06 * math.sin(t * 2.1)
        tgrid = topper_grid or grid
        lift = smoothstep(0.86, 1.0, grow) * 0.95
        n_drawn += draw_topper(frame, tgrid, tx, ty,
                               100.0 * scale * pulse,
                               gain * 1.1 * lift)
    return {"letters": n_drawn, "rotation": deg}


def ground_light(frame: FloatFrame, t: float, gain: float,
                 center=(540.0, 1112.0)) -> None:
    """A pool of gold under the tree, breathing slowly."""
    if gain <= 0:
        return
    breath = 0.90 + 0.10 * math.sin(t * 1.1)
    cx, cy = center
    frame.spot(cx, cy, 380.0, 62.0, palette.GOLD,
               0.16 * gain * breath, 2.4)
    frame.spot(cx, cy - 6, 180.0, 24.0, palette.GOLD_LIGHT,
               0.14 * gain * breath, 2.0)


def light_rain(frame: FloatFrame, grid: Grid, t: float, *,
               top_row: float = 60.0,
               bottom_row: float | None = None,
               count: int = 220, gain: float = 0.5,
               seed: int = 3) -> int:
    """Vertical motes drifting down behind the tree."""
    if gain <= 0:
        return 0
    atlas = grid.atlas
    rng = np.random.default_rng(seed)
    bottom = float(grid.rows if bottom_row is None else bottom_row)
    cols = rng.integers(0, grid.cols, count)
    phase = rng.random(count)
    speed = 0.05 + rng.random(count) * 0.12
    tone = rng.random(count)
    drawn = 0
    for i in range(count):
        span = max(1.0, bottom - top_row)
        row = top_row + ((phase[i] + speed[i] * t) % 1.0) * span
        fade = 1.0 - (row - top_row) / span
        if tone[i] > 0.86:
            ch = "'"
        elif tone[i] > 0.4:
            ch = ":"
        else:
            ch = "."
        col = palette.mix(palette.AURORA_ICE, palette.GOLD_LIGHT,
                          tone[i])
        frame.stamp(atlas.mask(ch), grid.cell_x(cols[i]),
                    grid.cell_y(row), col,
                    gain * (0.22 + 0.78 * fade))
        drawn += 1
    return drawn


def soft_glow(frame: FloatFrame, t: float, intensity: float,
              center=(540.0, 700.0)) -> None:
    """The soft bloom that pools light behind the tree."""
    if intensity <= 0:
        return
    breath = 0.92 + 0.08 * math.sin(t * 1.7)
    frame.spot(center[0], center[1], 430.0, 400.0,
               palette.GOLD_DEEP, 0.055 * intensity * breath, 2.2)
    frame.spot(center[0], center[1] - 150, 200.0, 200.0,
               palette.GOLD_ROSE, 0.022 * intensity, 2.6)
