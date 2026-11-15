"""Colour: the night sky, the tree, the royal gold, and the iridescent "형형색색" sky."""
from __future__ import annotations

import colorsys
import math

import numpy as np

RGB = tuple[float, float, float]


def hex_rgb(value: str) -> RGB:
    v = value.lstrip("#")
    return tuple(int(v[i:i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


def mix(a: RGB, b: RGB, t: float) -> RGB:
    t = min(1.0, max(0.0, t))
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def scale(c: RGB, k: float) -> RGB:
    return (c[0] * k, c[1] * k, c[2] * k)


def hsv(h: float, s: float, v: float) -> RGB:
    return colorsys.hsv_to_rgb(h % 1.0, min(1.0, max(0.0, s)), min(1.0, max(0.0, v)))


def hue_shift(c: RGB, delta: float, sat_mul: float = 1.0) -> RGB:
    h, s, v = colorsys.rgb_to_hsv(*c)
    return colorsys.hsv_to_rgb((h + delta) % 1.0, min(1.0, s * sat_mul), v)


# ---------------------------------------------------------------- night sky
SKY_TOP = hex_rgb("#03050b")
SKY_BOTTOM = hex_rgb("#0a1224")
SKY_DEEP = hex_rgb("#010206")

# ---------------------------------------------------------------- the tree
PINE_DARK = hex_rgb("#0d4a26")
PINE = hex_rgb("#1c7a3c")
PINE_LIT = hex_rgb("#3ecf6b")
PINE_HIGHLIGHT = hex_rgb("#9df5a8")
PINE_SHADOW = hex_rgb("#062915")

BAUBLE_RED = hex_rgb("#ff3b47")
BAUBLE_GOLD = hex_rgb("#ffd25e")
BAUBLE_SILVER = hex_rgb("#dfe9f5")
BAUBLE_BLUE = hex_rgb("#4d8dff")
BAUBLE_PINK = hex_rgb("#ff6fc8")

#: jewel tones: the ornaments read as cut stones, not painted dots
RUBY = hex_rgb("#ff2f5e")
EMERALD = hex_rgb("#2effa8")
SAPPHIRE = hex_rgb("#4d7dff")
AMETHYST = hex_rgb("#b07dff")
TOPAZ = hex_rgb("#ffb020")
PEARL = hex_rgb("#fff4d6")

TRUNK = hex_rgb("#6b4525")
TRUNK_DARK = hex_rgb("#3a2413")

# ---------------------------------------------------------------- the props
#: the wrapped presents: a saturated body, a deep side and a bright ribbon
GIFT_RED = hex_rgb("#ff2f4a")
GIFT_RED_DEEP = hex_rgb("#a8122c")
GIFT_SCARLET = hex_rgb("#ff5a3c")
GIFT_EMERALD = hex_rgb("#19e07a")
GIFT_EMERALD_DEEP = hex_rgb("#0a7a44")
GIFT_SAPPHIRE = hex_rgb("#3f7bff")
GIFT_SAPPHIRE_DEEP = hex_rgb("#1d3f9e")
GIFT_VIOLET = hex_rgb("#a865ff")
GIFT_VIOLET_DEEP = hex_rgb("#5b2aa8")
GIFT_ROSE = hex_rgb("#ff6fae")
GIFT_ROSE_DEEP = hex_rgb("#a82f68")
GIFT_TEAL = hex_rgb("#1fd8d0")
GIFT_TEAL_DEEP = hex_rgb("#0b6e77")

RIBBON_GOLD = hex_rgb("#ffd867")
RIBBON_SILVER = hex_rgb("#f2f7ff")
RIBBON_ROSE = hex_rgb("#ff9ec4")

#: candy canes, bells, snow and the light of the pyrotechnics
CANDY_RED = hex_rgb("#ff3347")
CANDY_WHITE = hex_rgb("#fff6ec")
BELL_GOLD = hex_rgb("#ffc94a")
BELL_DEEP = hex_rgb("#9a5c0e")
BELL_WHITE = hex_rgb("#fff8dc")
SNOW = hex_rgb("#f4f9ff")
SNOW_ICE = hex_rgb("#b6dcff")
SPARK_PINK = hex_rgb("#ff8ad0")
SPARK_CYAN = hex_rgb("#8ce8ff")
SPARK_LIME = hex_rgb("#b6ff9a")

#: the little lights on the tree: each bulb one of these
CHERRY = hex_rgb("#ff4d6d")
ICE_BLUE = hex_rgb("#5fc8ff")
LIME = hex_rgb("#86ff5c")
VIOLET_LIGHT = hex_rgb("#c08bff")
ROSE_LIGHT = hex_rgb("#ff9ecf")

# ---------------------------------------------------------------- royal gold
GOLD_DEEP = hex_rgb("#8a5a12")
GOLD = hex_rgb("#ffc23c")
GOLD_LIGHT = hex_rgb("#ffe9a3")
GOLD_WHITE = hex_rgb("#fffbe8")
GOLD_ROSE = hex_rgb("#ffb37a")

# ---------------------------------------------------------------- iridescent sky
AURORA_TEAL = hex_rgb("#1de3c2")
AURORA_JADE = hex_rgb("#12c98a")
AURORA_SKY = hex_rgb("#5fb4ff")
AURORA_GREEN = hex_rgb("#46e08a")
AURORA_ICE = hex_rgb("#7fd8ff")
AURORA_VIOLET = hex_rgb("#8b6bff")
AURORA_MAGENTA = hex_rgb("#ff5cc8")
AURORA_ROSE = hex_rgb("#ff8f6b")
AURORA_AMBER = hex_rgb("#ffc857")

AURORA_WHEEL = (
    AURORA_TEAL,
    AURORA_GREEN,
    AURORA_ICE,
    AURORA_VIOLET,
    AURORA_MAGENTA,
    AURORA_ROSE,
    AURORA_AMBER,
)

#: the fireworks: a jewel burst reads better than a white one
BURST_WHEEL = (
    GOLD,
    RUBY,
    EMERALD,
    SAPPHIRE,
    AMETHYST,
    TOPAZ,
    SPARK_PINK,
    SPARK_CYAN,
    GOLD_WHITE,
)


def wheel(pos: float) -> RGB:
    """Sample the aurora colour wheel at pos in [0,1)."""
    n = len(AURORA_WHEEL)
    x = (pos % 1.0) * n
    i = int(math.floor(x)) % n
    f = x - math.floor(x)
    return mix(AURORA_WHEEL[i], AURORA_WHEEL[(i + 1) % n], f)


def temperature(k: float) -> RGB:
    """Warm (0) → ice (1) tint, used for depth cueing."""
    return mix(hex_rgb("#ffd9a0"), hex_rgb("#a8c6ff"), k)


# ---------------------------------------------------------------- ASCII ramps
#: density ramps: index 0 = empty, last = densest
RAMP_SOFT = " .'\",:;~+*o#@"
RAMP_PINE = " .`:;irsxXA2S3h5H9GB&@"
RAMP_DENSE = " .,:;-=+*#%@" + "░▒▓█"
#: lyrics read best with a block-heavy ramp: strokes stay strokes
RAMP_LYRIC = " .'`:;~+*#%" + "░▒▓█"
#: the star topper is drawn from its own polygon, so it wants solid shades
RAMP_STAR = " .:-+x*#%@" + "▓█"
