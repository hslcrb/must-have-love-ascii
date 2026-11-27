"""Resolve the bundled, unmodified ChosunGu and a system monospace face.

The renderer works without a font download. See fonts/CHOSUNGU-NOTICE.md.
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
FONT_DIR = Path(__file__).resolve().parent / "fonts"
BUNDLED_CHOSUNGU = FONT_DIR / "ChosunGu.TTF"
FONT_SUFFIXES = {".ttf", ".otf", ".ttc"}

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


def _inside_font_dir(path: Path) -> bool:
    try:
        return (path.suffix.lower() in FONT_SUFFIXES and path.is_file()
                and path.resolve().parent == FONT_DIR.resolve())
    except (OSError, RuntimeError):
        return False


def available_fonts() -> tuple[Path, ...]:
    """List directly selectable fonts without following links outside the folder."""
    if not FONT_DIR.is_dir():
        return ()
    return tuple(sorted(
        (path for path in FONT_DIR.iterdir() if _inside_font_dir(path)),
        key=lambda path: (path.name.casefold(), path.name),
    ))


def display_font_path(selection: str | Path | None = None) -> Path:
    """Resolve a single local display face; an explicit typo is never a fallback."""
    name = selection if selection is not None else os.environ.get("CHOSUNGU_PATH")
    if not name:
        path = BUNDLED_CHOSUNGU
    else:
        path = Path(name).expanduser()
        if not path.is_absolute():
            if path.name != str(name) or "/" in str(name) or "\\" in str(name):
                raise ValueError("--font takes a filename from the fonts directory")
            path = FONT_DIR / path
        if path.parent.resolve() != FONT_DIR.resolve():
            raise ValueError(f"Display fonts must be directly inside {FONT_DIR}")
    if not _inside_font_dir(path):
        raise FileNotFoundError(f"Font not found or not selectable: {path.name}. Use --list-fonts.")
    return path.resolve()


def mono_font_path() -> Path:
    path = _first_existing(MONO_CANDIDATES)
    if path is None:
        # Last resort: whatever PIL can open by family name.
        return Path("DejaVuSansMono.ttf")
    return path


@lru_cache(maxsize=64)
def _load(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def display_font(size: int, selection: str | Path | None = None) -> ImageFont.FreeTypeFont:
    """Load one verified display face at the requested size."""
    return _load(str(display_font_path(selection)), size)


def mono_font(size: int) -> ImageFont.FreeTypeFont:
    return _load(str(mono_font_path()), size)


def font_report(selection: str | Path | None = None) -> str:
    d = display_font_path(selection)
    m = mono_font_path()
    kind = "ChosunGu" if d.name.lower().startswith("chosungu") else "local font"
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
        print("chosungu present:", BUNDLED_CHOSUNGU.is_file())
        return 0
    print(__doc__)
    print(font_report())
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(_main(sys.argv[1:]))
