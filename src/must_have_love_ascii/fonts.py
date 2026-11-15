"""Font resolution: ChosunGu (조선굴림체) for the Hangul, a monospace face for the ASCII grid.

ChosunGu is the typeface of 조선일보 (Chosun Ilbo). It is free for personal
and commercial use and may be passed on to others **unmodified** — but the
font file is not vendored in this repository, both to keep the repository
small and because the licence asks that the file stay exactly as distributed.
Fetch it once from the publisher:

    python -m must_have_love_ascii.fonts --fetch

That downloads https://fontdown.chosun.com/100/ChosunGu.zip (the official
link on https://event.chosun.com/100/100font.html) and unpacks ChosunGu.TTF
into ``assets/fonts/``. Without it the renderer falls back to any Korean
system font it can find (Noto Sans CJK KR, Apple SD Gothic Neo, Malgun Gothic),
so the project still runs — only the typography changes.
"""
from __future__ import annotations

import io
import os
import sys
import unicodedata
import zipfile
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

CHOSUNGU_ZIP_URL = "https://fontdown.chosun.com/100/ChosunGu.zip"
CHOSUNGU_LICENSE_URL = "https://event.chosun.com/100/100font.html"

#: Where a downloaded ChosunGu.TTF may live, in priority order.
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
    candidates += [str(ASSET_FONT_DIR / name) for name in DISPLAY_FONT_NAMES]
    return _first_existing(candidates)


def display_font_path() -> Path:
    """ChosunGu when available, otherwise the best Korean font on this machine."""
    path = chosungu_path() or _first_existing(KOREAN_FALLBACKS)
    if path is None:
        raise FileNotFoundError(
            "No Korean-capable font found. Run `python -m must_have_love_ascii.fonts --fetch` "
            "to download ChosunGu, or install a Korean system font."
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


def fetch_chosungu(dest: Path | None = None, url: str = CHOSUNGU_ZIP_URL) -> Path:
    """Download and unpack ChosunGu.TTF into ``assets/fonts/``."""
    import urllib.request

    dest = Path(dest or ASSET_FONT_DIR)
    dest.mkdir(parents=True, exist_ok=True)
    print(f"· downloading {url}")
    with urllib.request.urlopen(url, timeout=60) as resp:  # noqa: S310 - fixed https URL
        blob = resp.read()
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        names = [n for n in zf.namelist() if n.lower().endswith((".ttf", ".otf"))]
        if not names:
            raise RuntimeError("ChosunGu archive contained no font file")
        zf.extract(names[0], dest)
        out = dest / Path(names[0]).name
    print(f"· saved {out} ({out.stat().st_size/1e6:.2f} MB)")
    print(f"· licence: free for personal & commercial use, redistribute unmodified only")
    print(f"           {CHOSUNGU_LICENSE_URL}")
    return out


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
        fetch_chosungu()
        return 0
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
