#!/usr/bin/env python3
"""Must Have Love — ASCII-art music video.

    python3 main.py                          # full render (30 fps, 40 s)
    python3 main.py --audio my_song.mp3      # same picture, your recording
    python3 main.py --still 17 --out t.png   # one frame, for a look
    python3 main.py --stills output/stills   # the six key frames

The video is 1080x1920: the top ~63 % is the ASCII art, the bottom ~37 % is an
editor panel showing the source file that is drawing the current act.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from must_have_love_ascii.cli import run  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(run(sys.argv[1:]))
