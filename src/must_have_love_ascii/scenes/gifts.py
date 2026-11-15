"""The presents: 3D ASCII gift boxes, ribbons, bows and candy canes.

Each box is a real box: eight corners in space, turned around Y and
seen a little from above, so its top and two sides stay visible as
it rotates. Each face is a coloured panel with a sparse character
texture, the edges are drawn as lines of light, a ribbon runs over
the top and down every side, and a bow sits where they cross. The
lid lifts when a box opens, and warm light climbs out of the gap.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from .. import palette
from ..engine.easing import clamp01, ease_out_back, ease_out_cubic
from ..engine.image import FloatFrame, Grid

TAU = 2.0 * math.pi
#: screen y the presents stand on, just under the tree
FLOOR = 792.0
#: how far a step toward the viewer drops a point on screen
TILT = 0.50

THEMES = (
    (palette.GIFT_RED, palette.GIFT_RED_DEEP, palette.RIBBON_GOLD),
    (palette.GIFT_EMERALD, palette.GIFT_EMERALD_DEEP,
     palette.RIBBON_SILVER),
    (palette.GIFT_SAPPHIRE, palette.GIFT_SAPPHIRE_DEEP,
     palette.RIBBON_GOLD),
    (palette.GIFT_VIOLET, palette.GIFT_VIOLET_DEEP,
     palette.RIBBON_ROSE),
    (palette.GIFT_ROSE, palette.GIFT_ROSE_DEEP,
     palette.RIBBON_GOLD),
    (palette.GIFT_TEAL, palette.GIFT_TEAL_DEEP,
     palette.RIBBON_SILVER),
    (palette.GIFT_SCARLET, palette.GIFT_RED_DEEP,
     palette.RIBBON_GOLD),
)

SHADES = {"top": 1.00, "front": 0.72, "left": 0.42, "right": 0.42}
BANDS = {"top": (0, 1), "front": (0,), "left": (0,), "right": (0,)}


@dataclass
class Gift:
    x: float            # screen x of the base centre
    base: float         # screen y of the base centre
    half_w: float
    height: float
    half_d: float
    yaw: float
    theme: int
    delay: float        # when it pops up
    spin: float = 0.0   # radians per second
    bow: float = 1.0    # bow size factor, 0 = no bow


@dataclass
class Box:
    """One cuboid, placed in screen space with a little depth."""

    x: float
    base: float
    half_w: float
    height: float
    half_d: float
    yaw: float

    def corner(self, sx: float, sy: float, sz: float):
        cw, sw = math.cos(self.yaw), math.sin(self.yaw)
        x = sx * self.half_w
        z = sz * self.half_d
        px = x * cw + z * sw
        pz = -x * sw + z * cw
        y = self.base - sy * self.height + pz * TILT
        return (self.x + px, y)

    def quad(self, face: str) -> tuple:
        """Four corners, in order, from the face's own (0,0)."""
        c = self.corner
        if face == "top":
            return (c(-1, 1, 1), c(1, 1, 1),
                    c(1, 1, -1), c(-1, 1, -1))
        if face == "front":
            return (c(-1, 0, 1), c(1, 0, 1),
                    c(1, 1, 1), c(-1, 1, 1))
        if face == "right":
            return (c(1, 0, 1), c(1, 0, -1),
                    c(1, 1, -1), c(1, 1, 1))
        return (c(-1, 0, -1), c(-1, 0, 1),
                c(-1, 1, 1), c(-1, 1, -1))


def build_gifts(seed: int = 11) -> list[Gift]:
    """Where the presents stand, big in front, small behind."""
    return [
        Gift(x=300, base=FLOOR + 6, half_w=78, height=118,
             half_d=36, yaw=0.38, theme=0, delay=0.18, spin=0.09),
        Gift(x=768, base=FLOOR + 6, half_w=68, height=106,
             half_d=32, yaw=-0.26, theme=1, delay=0.32, spin=-0.11),
        Gift(x=524, base=FLOOR - 48, half_w=42, height=70,
             half_d=21, yaw=0.10, theme=2, delay=0.46, bow=0.9),
        Gift(x=142, base=FLOOR + 4, half_w=34, height=60,
             half_d=18, yaw=-0.50, theme=4, delay=0.60, bow=0.8),
        Gift(x=944, base=FLOOR + 4, half_w=32, height=56,
             half_d=17, yaw=0.62, theme=3, delay=0.72, bow=0.8),
        Gift(x=392, base=FLOOR - 86, half_w=24, height=40,
             half_d=13, yaw=-0.20, theme=5, delay=0.84, bow=0.6),
        Gift(x=664, base=FLOOR - 88, half_w=22, height=38,
             half_d=12, yaw=0.26, theme=6, delay=0.96, bow=0.6),
    ]


def faces_at(yaw: float) -> tuple[str, ...]:
    """Top plus the two sides that look at the viewer."""
    side = "right" if yaw < 0 else "left"
    return ("top", "front", side)


# ------------------------------------------------------------------
# one face
# ------------------------------------------------------------------
def _cells_in_quad(quad, cw: int, ch: int, cols: int, rows: int):
    """Yield (col, row, u, v) for cells inside the quad."""
    a, b, d = quad[0], quad[1], quad[3]
    e1x, e1y = b[0] - a[0], b[1] - a[1]
    e2x, e2y = d[0] - a[0], d[1] - a[1]
    det = e1x * e2y - e1y * e2x
    if abs(det) < 1e-6:
        return
    xs = (a[0], b[0], d[0], b[0] + e2x)
    ys = (a[1], b[1], d[1], b[1] + e2y)
    c0 = max(0, int(min(xs)) // cw)
    c1 = min(cols - 1, int(max(xs)) // cw + 1)
    r0 = max(0, int(min(ys)) // ch)
    r1 = min(rows - 1, int(max(ys)) // ch + 1)
    for row in range(r0, r1 + 1):
        py = row * ch + ch * 0.5 - a[1]
        for col in range(c0, c1 + 1):
            px = col * cw + cw * 0.5 - a[0]
            u = (px * e2y - py * e2x) / det
            v = (e1x * py - e1y * px) / det
            if 0.0 <= u <= 1.0 and 0.0 <= v <= 1.0:
                yield col, row, u, v


def _sub_quad(quad, u0: float, u1: float, v0: float, v1: float):
    """The part of a quad between these local coordinates."""
    a, b, d = quad[0], quad[1], quad[3]
    e1x, e1y = b[0] - a[0], b[1] - a[1]
    e2x, e2y = d[0] - a[0], d[1] - a[1]

    def at(u, v):
        return (a[0] + e1x * u + e2x * v, a[1] + e1y * u + e2y * v)

    return (at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1))


def _fill_face(frame: FloatFrame, grid: Grid, quad, body, dark,
               ribbon, gain: float, shade: float, bands: tuple,
               sheen: float = 0.0) -> int:
    """One face: a coloured panel, a little texture, its ribbon."""
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    drawn = 0
    panel = palette.mix(dark, body, min(1.0, shade + sheen * 0.5))
    frame.polygon(quad, panel, gain * 0.44)
    for col, row, u, v in _cells_in_quad(quad, cw, ch,
                                         grid.cols, grid.rows):
        if (col * 3 + row) % 7:
            continue
        frame.stamp(atlas.mask("." if shade > 0.5 else ":"),
                    col * cw, row * ch,
                    palette.mix(body, palette.GOLD_WHITE, 0.40),
                    gain * 0.12)
        drawn += 1
    for axis in bands:
        if axis == 0:
            sub = _sub_quad(quad, 0.40, 0.60, 0.0, 1.0)
        else:
            sub = _sub_quad(quad, 0.0, 1.0, 0.40, 0.60)
        frame.polygon(sub, ribbon, gain * 0.30)
        frame.line(sub[0], sub[1], ribbon, gain * 0.60, width=2.0)
        frame.line(sub[3], sub[2], ribbon, gain * 0.60, width=2.0)
        drawn += 2
    return drawn


def _bow(frame: FloatFrame, grid: Grid, cx: float, cy: float,
         size: float, ribbon, gain: float) -> int:
    """Two loops, a knot and two tails: a bow seen from above."""
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    drawn = 0
    for side in (-1.0, 1.0):
        loop = [(cx, cy),
                (cx + side * size * 0.55, cy - size * 0.62),
                (cx + side * size * 1.10, cy - size * 0.18),
                (cx + side * size * 0.85, cy + size * 0.34)]
        frame.polygon(loop, ribbon, gain * 0.24)
        for k in range(4):
            frame.line(loop[k], loop[(k + 1) % 4],
                       palette.mix(ribbon, palette.GOLD_WHITE,
                                   0.35),
                       gain * 0.45, width=2.2)
            drawn += 1
        for k in (1, 2, 3):
            frame.stamp(atlas.mask("+"), int(loop[k][0]) // cw * cw,
                        int(loop[k][1]) // ch * ch, ribbon,
                        gain * 0.40)
            drawn += 1
        for k in range(1, 6):
            f = k / 6.0
            px = cx + side * size * (0.18 + 0.40 * f) * f
            py = cy + size * (0.24 + 0.86 * f) * f
            frame.stamp(atlas.mask("." if k > 3 else ":"),
                        int(px) // cw * cw, int(py) // ch * ch,
                        ribbon, gain * (0.55 - 0.07 * k))
            drawn += 1
    frame.spot(cx, cy, size * 0.26, size * 0.20, ribbon,
               0.12 * gain, 2.0)
    frame.stamp(atlas.mask("@"), int((cx - cw * 0.5) // cw) * cw,
                int((cy - ch * 0.5) // ch) * ch, palette.GOLD_WHITE,
                gain * 0.9)
    return drawn


def _light_rays(frame: FloatFrame, grid: Grid, cx: float, cy: float,
                spread: float, height: float, gain: float) -> int:
    """Light climbing out of an open lid."""
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    drawn = 0
    for k in range(7):
        f = (k + 0.5) / 7.0 - 0.5
        x = cx + f * spread
        top = cy - height * (0.55 + 0.45 * math.cos(f * 3.4))
        steps = int((cy - top) / 12.0)
        for s in range(steps):
            g = s / max(1, steps - 1)
            y = int(cy - s * 12.0)
            frame.stamp(atlas.mask("." if g > 0.4 else ":"),
                        int(x) // cw * cw, y // ch * ch,
                        palette.GOLD_LIGHT, gain * 0.30 * (1.0 - g))
            drawn += 1
    frame.spot(cx, cy - height * 0.25, spread * 0.60, height * 0.60,
               palette.GOLD, 0.10 * gain, 2.2)
    return drawn


# ------------------------------------------------------------------
# the presents
# ------------------------------------------------------------------
def draw_gift(frame: FloatFrame, grid: Grid, g: Gift, t: float, *,
              gain: float = 1.0, rise: float = 0.0,
              open_lid: float = 0.0, spin: float = 0.0,
              scale: float = 1.0, beams: float = 1.0) -> int:
    """One present: body, lid, ribbon, bow, edge light and glow."""
    if gain <= 0.01:
        return 0
    body_c, dark_c, ribbon = THEMES[g.theme % len(THEMES)]
    yaw = g.yaw + spin
    base = g.base + rise
    h = g.height * scale
    lid_h = max(7.0, h * 0.15)
    body = Box(g.x, base, g.half_w * scale, h - lid_h,
               g.half_d * scale, yaw)
    drawn = 0

    frame.spot(g.x, base + 2, g.half_w * 1.8 * scale,
               g.half_d * 2.6 * scale, palette.GOLD_DEEP,
               0.07 * gain, 2.4)
    frame.spot(g.x, base - body.height * 0.45, body.half_w * 1.6,
               body.height * 1.0, body_c, 0.030 * gain, 2.6)

    for face in faces_at(yaw):
        if face == "top" and open_lid <= 0.06:
            # a closed lid hides this face, so drawing it would
            # only double the light of the top
            continue
        quad = body.quad(face)
        drawn += _fill_face(frame, grid, quad, body_c, dark_c,
                            ribbon, gain, SHADES[face],
                            BANDS[face],
                            0.14 if face == "top" else 0.08)
        edge = (palette.GOLD_LIGHT if face == "top"
                else palette.mix(body_c, palette.GOLD_WHITE, 0.55))
        for k in range(4):
            frame.line(quad[k], quad[(k + 1) % 4], edge,
                       gain * 0.55, width=2.2)
            drawn += 1

    # the lid: a slab that lifts and carries the bow
    lift = open_lid * h * 0.34
    lid = Box(body.x, base - body.height - lift,
              body.half_w * 1.06, lid_h, body.half_d * 1.06,
              yaw + 0.03 * open_lid)
    for face in faces_at(yaw):
        quad = lid.quad(face)
        drawn += _fill_face(frame, grid, quad, body_c, dark_c,
                            ribbon, gain * 1.10, SHADES[face],
                            BANDS[face],
                            0.16 if face == "top" else 0.0)
        for k in range(4):
            frame.line(quad[k], quad[(k + 1) % 4],
                       palette.GOLD_LIGHT, gain * 0.55, width=2.0)
            drawn += 1
    if open_lid > 0.05 and beams > 0:
        gap = base - body.height - lift * 1.03
        drawn += _light_rays(frame, grid, body.x, gap,
                             body.half_w * 1.3, h * 1.4,
                             gain * beams * open_lid)
    if g.bow > 0:
        drawn += _bow(frame, grid, body.x, lid.base - lid_h - 4.0,
                      body.half_w * 0.50 * g.bow, ribbon, gain)
    return drawn


def open_gifts(frame: FloatFrame, grid: Grid, gifts: list[Gift],
               t: float, gain: float = 1.0) -> dict:
    """Act 1: the presents rise, and their lids open."""
    drawn = 0
    for g in gifts:
        since = t - g.delay
        p = clamp01(since / 0.62)
        if p <= 0.0:
            continue
        pop = ease_out_back(p, 1.4)
        rise = (1.0 - pop) * 110.0
        opened = ease_out_cubic(clamp01((since - 0.30) / 0.55))
        opened *= 1.0 - 0.40 * clamp01((since - 1.10) / 0.9)
        alpha = clamp01(p * 2.2)
        drawn += draw_gift(
            frame, grid, g, t, gain=gain * alpha,
            rise=rise,
            open_lid=max(0.0, opened),
            spin=since * g.spin,
            scale=0.84 + 0.16 * min(1.0, pop),
        )
    return {"letters": drawn, "lights": len(gifts)}


def parade_gifts(frame: FloatFrame, grid: Grid, gifts: list[Gift],
                 t: float, gain: float = 1.0,
                 zoom: float = 0.0) -> dict:
    """The break: the presents turn, ribbons catching light."""
    drawn = 0
    breathe = 0.92 + 0.08 * math.sin(t * 1.3)
    for i, g in enumerate(gifts):
        wobble = 0.16 * math.sin(t * 1.6 + i * 1.3)
        drawn += draw_gift(
            frame, grid, g, t, gain=gain * breathe,
            open_lid=0.02 + 0.03 * math.sin(t * 1.1 + i),
            spin=(t - g.delay) * g.spin * 2.2 + wobble,
            scale=1.0 + 0.05 * math.sin(t * 1.9 + i) + 0.07 * zoom,
            rise=6.0 * zoom,
            beams=0.0,
        )
    return {"letters": drawn, "lights": len(gifts)}


# ------------------------------------------------------------------
# candy canes
# ------------------------------------------------------------------
def draw_candy(frame: FloatFrame, grid: Grid, x: float, y: float,
               size: float, lean: float, t: float,
               gain: float = 1.0) -> int:
    """A striped sugar cane: a shaft, a hook and a rim light."""
    if gain <= 0.01:
        return 0
    atlas = grid.atlas
    cw, ch = atlas.cell_w, atlas.cell_h
    hook = size * 0.32
    pts: list[tuple[float, float]] = []
    for k in range(24):
        f = 1.0 - k / 24.0
        pts.append((x + lean * f * 9.0, y - size * f))
    for k in range(1, 15):
        a = math.pi * k / 14.0
        pts.append((x + hook - math.cos(a) * hook,
                    y - size - math.sin(a) * hook))
    for k in range(1, 5):
        pts.append((x + 2.0 * hook,
                    y - size + k / 4.0 * hook * 0.55))
    drawn = 0
    phase = int(t * 3.0) % 2
    for k in range(len(pts) - 1):
        p0, p1 = pts[k], pts[k + 1]
        stripe = ((k + phase) // 2) % 2
        colour = (palette.CANDY_RED if stripe
                  else palette.CANDY_WHITE)
        frame.line(p0, p1, colour, 0.34 * gain, width=7.0)
        frame.line(p0, p1,
                   palette.mix(colour, palette.GOLD_WHITE, 0.5),
                   0.16 * gain, width=3.0)
        cx = int((p0[0] + p1[0]) * 0.5 // cw) * cw
        cy = int((p0[1] + p1[1]) * 0.5 // ch) * ch
        frame.stamp(atlas.mask("█" if stripe else "▓"), cx, cy,
                    colour, 0.45 * gain)
        drawn += 1
    frame.spot(x, y - size * 0.5, size * 0.5, size * 0.8,
               palette.CANDY_RED, 0.05 * gain, 2.4)
    return drawn


def candy_row(frame: FloatFrame, grid: Grid, t: float,
              gain: float = 1.0) -> int:
    """Two canes leaning in from the sides, and two small ones."""
    if gain <= 0.01:
        return 0
    rise = 1.0 - ease_out_cubic(clamp01((t - 6.4) / 1.2))
    drawn = 0
    for x, y, size, lean in ((84, FLOOR + 70 * rise, 226.0, 0.5),
                             (996, FLOOR + 48 * rise, 204.0, -0.5),
                             (150, FLOOR - 46, 118.0, 0.35),
                             (938, FLOOR - 42, 110.0, -0.35)):
        drawn += draw_candy(frame, grid, x, y, size, lean, t, gain)
    return drawn
