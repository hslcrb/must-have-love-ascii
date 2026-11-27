"""Resolve the bundled, unmodified ChosunGu and a system monospace face.

The renderer works without a font download. See data/CHOSUNGU-NOTICE.md.
"""
from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

def _find_repo_root() -> Path:
    """The checkout that contains main.py and lyrics/ (falls back to cwd)."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "main.py").exists() and (parent / "lyrics").exists():
            return parent
    return Path.cwd()


REPO_ROOT = _find_repo_root()
ASSET_FONT_DIR = REPO_ROOT / "assets" / "fonts"

BUNDLED_CHOSUNGU = Path(__file__).resolve().parent / "data" / "ChosunGu.TTF"

#: Optional local fonts from checkouts that predate the bundled copy.
DISPLAY_FONT_NAMES = ("ChosunGu.TTF", "ChosunGu.ttf", "ChosunGu.otf")

#: Korean fallbacks when ChosunGu is absent (Linux / macOS / Windows).
KOREAN_FALLBACKS = (
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
    "/System/Library/Fonts/AppleGothic.ttf",
    "C:/Windows/Fonts/malgun.ttf",
)

#: Monospace faces for the ASCII grid and the code panel.
MONO_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf",
    "/usr/share/fonts/pickle-hwp/NotoSansMonoCJKkr-Regular.otf",
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/SFNSMono.ttf",
    "C:/Windows/Fonts/consola.ttf",
)


def _first_existing(paths) -> Path | None:
    for p in paths:
        if not p:
            continue
        path = Path(p).expanduser()
        if path.is_file():
            return path
    return None


def chosungu_path() -> Path | None:
    """Path of a local ChosunGu file, or None."""
    env = os.environ.get("CHOSUNGU_PATH")
    candidates = [env] if env else []
    candidates.append(BUNDLED_CHOSUNGU)
    candidates.extend(ASSET_FONT_DIR / name for name in DISPLAY_FONT_NAMES)
    return _first_existing(candidates)


def display_font_path() -> Path:
    """ChosunGu when available, otherwise the best Korean font on this machine."""
    path = chosungu_path() or _first_existing(KOREAN_FALLBACKS)
    if path is None:
        raise FileNotFoundError(
            "No Korean-capable font found. Reinstall to restore bundled ChosunGu "
            "or set CHOSUNGU_PATH to a local font file."
        )
    return path


def mono_font_path() -> Path:
    path = _first_existing(MONO_CANDIDATES)
    if path is None:
        # Last resort: whatever PIL can open by family name.
        return Path("DejaVuSansMono.ttf")
    return path


@lru_cache(maxsize=64)
def _load(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def display_font(size: int) -> ImageFont.FreeTypeFont:
    """ChosunGu at `size` px (falls back to a Korean sans)."""
    return _load(str(display_font_path()), size)


def mono_font(size: int) -> ImageFont.FreeTypeFont:
    return _load(str(mono_font_path()), size)


def font_report() -> str:
    d = display_font_path()
    m = mono_font_path()
    kind = "ChosunGu" if d.name.lower().startswith("chosungu") else "fallback"
    return f"display: {d} ({kind})\nmono:    {m}"


def report_bundled_font() -> int:
    """Compatibility for the old fetch commands; no network or file writes."""
    if not BUNDLED_CHOSUNGU.is_file():
        print("Bundled ChosunGu is missing. Reinstall or use CHOSUNGU_PATH.",
              file=sys.stderr)
        return 1
    print(f"ChosunGu is bundled at {BUNDLED_CHOSUNGU}; nothing to download.")
    return 0


def hangul_coverage(path: Path) -> float:
    """Fraction of a Hangul sample the font actually has glyphs for (0..1)."""
    from fontTools.ttLib import TTFont  # optional dependency; only for the report

    sample = "함께있단이유로행복했었던우리들의겨울날소중한기억들"
    try:
        with TTFont(str(path), fontNumber=0, lazy=True) as tt:
            cmap = tt.getBestCmap()
    except Exception:  # noqa: BLE001 - report only
        return -1.0
    hits = sum(1 for ch in sample if ord(ch) in cmap)
    return hits / len(sample)


def _main(argv: list[str]) -> int:
    if "--fetch" in argv:
        return report_bundled_font()
    if "--check" in argv:
        print(font_report())
        p = chosungu_path()
        print("chosungu present:", bool(p))
        return 0
    print(__doc__)
    print(font_report())
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(_main(sys.argv[1:]))
