"""Overlays: the stage badge, the maker's signature, live telemetry and the clock.

Top-left carries the act badge the fourth reference uses (``2/2 ANSI.``): the
stage number in white and the stage name in green. Under it sits the signature
and the numbers that are actually true for the frame being drawn (the tree's
rotation, how many characters were stamped). Top-right is the running timer.
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw, ImageFont

from .ascii_lyrics import CHOSUN_OBLIQUE_DEGREES, oblique_line
from . import fonts, palette
from .engine.easing import pulse

DIM = (150, 160, 176)
BRIGHT = (214, 226, 245)
STAGE_GREEN = (126, 224, 138)
TEAL = (77, 216, 230)


def _fmt_int(n: int) -> str:
    return f"{int(n):,}"


def draw_telemetry(
    canvas: Image.Image,
    t: float,
    *,
    stage: tuple[int, int, str] = (1, 4, "STARS"),
    signature: str = "@the_yunseul.kr · Rheehose",
    rotation: float = 0.0,
    letters: int = 0,
    lights: int = 0,
    fps: int = 30,
    art_height: int = 1215,
    gain: float = 1.0,
    clock: str | None = None,
) -> None:
    if gain <= 0.01:
        return
    d = ImageDraw.Draw(canvas, "RGBA")
    big = fonts.mono_font(25)
    small = fonts.mono_font(17)
    tiny = fonts.mono_font(15)

    def blend(colour, a):
        return (colour[0], colour[1], colour[2], int(255 * min(1.0, a * gain)))

    x, y = 40, 30
    index, total, label = stage
    head = f"{index}/{total}"
    d.text((x, y), head, font=big, fill=blend((236, 244, 255), 0.96))
    d.text((x + big.getlength(head) + 12, y), label, font=big, fill=blend(STAGE_GREEN, 0.92))
    d.text((x, y + 34), signature, font=tiny, fill=blend(DIM, 0.72))

    rows = (
        ("rotation", f"{rotation:6.2f}°"),
        ("letters", f"{_fmt_int(letters):>7}"),
        ("lights", f"{_fmt_int(lights):>7}"),
    )
    yy = y + 60
    for name, value in rows:
        d.text((x, yy), name, font=small, fill=blend(DIM, 0.78))
        d.text((x + 92, yy), value, font=small, fill=blend(BRIGHT, 0.88))
        yy += 23

    # clock, top right: the record's own time, and the video's under it
    label_t = f"t  {t:05.2f}s"
    tw = small.getlength(label_t)
    dot_x = canvas.width - tw - 64
    a = 0.55 + 0.45 * pulse(t, 1.6)
    d.ellipse([dot_x, y + 8, dot_x + 9, y + 17],
              fill=(255, 196, 92, int(255 * a * gain)))
    d.text((canvas.width - tw - 42, y + 1), label_t, font=small,
           fill=blend((225, 232, 244), 0.9))
    if clock:
        d.text((canvas.width - small.getlength(clock) - 42, y + 24),
               clock, font=tiny, fill=blend((210, 200, 170), 0.72))


def draw_credit(canvas: Image.Image, text: str, *, y: int = 1140, gain: float = 1.0, size: int = 24,
                font_face: ImageFont.FreeTypeFont | None = None) -> None:
    """A single oblique credit line using the same display face as the lyrics."""
    if gain <= 0.01:
        return
    font = font_face or fonts.display_font(size)
    mask = oblique_line(text, font, CHOSUN_OBLIQUE_DEGREES, margin=2)
    mask = mask.point(lambda v: round(v * min(1.0, 0.62 * gain)))
    canvas.paste((226, 232, 245), ((canvas.width - mask.width) // 2, y), mask)
