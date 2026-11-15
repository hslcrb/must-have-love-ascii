"""The bottom panel: an editor that shows the code that is actually running.

Nothing here is a picture of code. ``SourceIndex`` opens the real files of this
repository and parses them with ``ast``; a cue names a file and a function, and
the panel scrolls that function into view and walks a highlight down its body as
the scene plays, so the line lit up under the tree is the statement in
``act4_tree.py`` that is drawing it.

The header follows the fourth reference: ``file.py   >>>   call(args)`` with the
call in cyan, and the executing block tinted teal/emerald instead of the plain
blue of a stock theme.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# --- palette: Dark+ syntax on a near-black panel, emerald execution tint -----
BG = (16, 17, 20)
LINE_NO = (110, 116, 126)
LINE_NO_ACTIVE = (170, 240, 220)
CURRENT_LINE = (16, 48, 44)
SYMBOL_BG = (12, 27, 26)
ACTIVE_BORDER = (45, 212, 191)
TAB_BG = (18, 19, 23)
TAB_TEXT = (236, 242, 250)
CALLOUT = (94, 234, 240)
STATUS_BG = (13, 92, 82)
STATUS_TEXT = (222, 250, 244)
DOT_GREEN = (78, 201, 176)
TEXT = (206, 212, 222)
C_KEYWORD = (96, 160, 220)
C_CONTROL = (198, 140, 196)
C_DEF = (222, 222, 168)
C_CLASS = (86, 204, 182)
C_STRING = (204, 148, 124)
C_COMMENT = (104, 148, 92)
C_NUMBER = (178, 204, 164)
C_SELF = (156, 220, 254)
C_OPERATOR = (170, 176, 188)
C_BUILTIN = (222, 222, 168)

KEYWORDS = {
    "def", "class", "import", "from", "as", "return", "yield", "with", "lambda",
    "and", "or", "not", "in", "is", "None", "True", "False", "global", "nonlocal",
    "async", "await", "assert", "del", "pass", "raise", "try", "except", "finally",
}
CONTROL = {"if", "elif", "else", "for", "while", "break", "continue", "match", "case"}
BUILTINS = {
    "print", "len", "range", "int", "float", "str", "list", "dict", "tuple", "set",
    "min", "max", "abs", "round", "enumerate", "zip", "sorted", "sum", "open",
}

TOKEN_RE = re.compile(
    r"(?P<comment>#.*$)"
    r"|(?P<string>[frbu]{0,2}\"(?:\\.|[^\"\\])*\"|[frbu]{0,2}'(?:\\.|[^'\\])*')"
    r"|(?P<decorator>@[A-Za-z_][\w.]*)"
    r"|(?P<number>\b\d+(?:\.\d+)?\b)"
    r"|(?P<name>[A-Za-z_]\w*)"
    r"|(?P<space>\s+)"
    r"|(?P<other>.)"
)


def highlight(line: str) -> list[tuple[str, tuple[int, int, int]]]:
    """Split a source line into coloured runs (good enough for a 24 px panel)."""
    out: list[tuple[str, tuple[int, int, int]]] = []
    for m in TOKEN_RE.finditer(line):
        kind = m.lastgroup
        text = m.group()
        if kind == "comment":
            out.append((text, C_COMMENT))
        elif kind == "string":
            out.append((text, C_STRING))
        elif kind == "decorator":
            out.append((text, C_DEF))
        elif kind == "number":
            out.append((text, C_NUMBER))
        elif kind == "name":
            if text in CONTROL:
                out.append((text, C_CONTROL))
            elif text in KEYWORDS:
                out.append((text, C_KEYWORD))
            elif text == "self":
                out.append((text, C_SELF))
            elif text in BUILTINS:
                out.append((text, C_BUILTIN))
            elif text[:1].isupper():
                out.append((text, C_CLASS))
            else:
                out.append((text, TEXT))
        else:
            out.append((text, C_OPERATOR))
    return out


@dataclass
class CodeCue:
    """What the panel shows between ``start`` and ``end`` seconds."""

    file: str
    symbol: str | None
    start: float
    end: float
    call: str = ""
    caption: str = ""


class SourceIndex:
    """Real repository sources, cached, with function spans from the AST."""

    def __init__(self, root: str | Path):
        self.root = Path(root)
        self._lines: dict[str, list[str]] = {}
        self._spans: dict[tuple[str, str], tuple[int, int]] = {}

    def lines(self, rel: str) -> list[str]:
        if rel not in self._lines:
            path = self.root / rel
            self._lines[rel] = path.read_text(encoding="utf-8").splitlines() if path.exists() else [f"# missing: {rel}"]
        return self._lines[rel]

    def span(self, rel: str, symbol: str | None) -> tuple[int, int]:
        """0-based (first_line, last_line) of a function/method, or the whole file."""
        key = (rel, symbol or "")
        if key in self._spans:
            return self._spans[key]
        text = "\n".join(self.lines(rel))
        start, end = 0, max(0, len(self.lines(rel)) - 1)
        if symbol:
            try:
                tree = ast.parse(text)
            except SyntaxError:
                tree = None
            if tree is not None:
                found: ast.AST | None = None
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == symbol:
                        found = node
                        break
                if found is not None:
                    first = min([found.lineno] + [d.lineno for d in getattr(found, "decorator_list", [])])
                    start = first - 1
                    end = (found.end_lineno or found.lineno) - 1
        self._spans[key] = (start, end)
        return start, end


class CodePanel:
    """Draws the editor band at the bottom of the frame.

    The font is chosen so the widest visible line still ends at least
    ``right_pad`` pixels before the right edge: no source line can be cut off.
    """

    def __init__(
        self,
        index: SourceIndex,
        font: ImageFont.FreeTypeFont,
        *,
        width: int = 1080,
        height: int = 705,
        top: int = 1215,
        line_h: int = 24,
        pad_x: int = 22,
        right_pad: int = 18,
        fps: int = 30,
    ):
        self.index = index
        self.font = font
        self.base_size = font.size
        self.width = width
        self.height = height
        self.top = top
        self.line_h = line_h
        self.pad_x = pad_x
        self.right_pad = right_pad
        self.fps = fps
        self.header_h = 40
        self.status_h = 28
        self.body_top = top + self.header_h
        self.body_h = height - self.header_h - self.status_h
        self.visible_lines = self.body_h // line_h
        self._total = 0
        self._fonts: dict[int, ImageFont.FreeTypeFont] = {self.base_size: font}

    def _font(self, size: int) -> ImageFont.FreeTypeFont:
        f = self._fonts.get(size)
        if f is None:
            path = Path(getattr(self.font, "path", "") or "")
            try:
                f = ImageFont.truetype(str(path), size)
            except OSError:
                f = self.font
            self._fonts[size] = f
        return f

    def _fit(self, lines: list[str], first: int, last: int) -> ImageFont.FreeTypeFont:
        """Largest font size at which the widest of these lines fits."""
        width = max((self.font.getlength(lines[i].replace("\t", "    "))
                     for i in range(first, min(last, len(lines)))),
                    default=0.0)
        avail = self.width - self.pad_x - self.right_pad - 58
        if width <= 0 or self.font.getlength("0") <= 0:
            return self.font
        if width < avail * 0.92:
            return self.font
        size = int(self.base_size * avail / max(width, 1.0))
        return self._font(max(10, min(self.base_size, size)))

    # ------------------------------------------------------------------
    def _scroll_for(self, cursor: int, start: int, end: int) -> int:
        """Keep the cursor (and, when the function fits, the whole function) in view."""
        span = end - start + 1
        if span <= self.visible_lines:
            base = max(0, start - 3)
        else:
            base = max(0, cursor - int(self.visible_lines * 0.45))
        return max(0, min(base, max(0, self._total - self.visible_lines)))

    def draw(self, canvas: Image.Image, cue: CodeCue, t: float, telemetry: dict | None = None) -> int:
        telemetry = telemetry or {}
        d = ImageDraw.Draw(canvas)
        x0, y0 = 0, self.top

        d.rectangle([0, y0, self.width, y0 + self.height], fill=BG)
        for i in range(3):
            d.line([(0, y0 - 1 - i), (self.width, y0 - 1 - i)],
                   fill=(18 + i * 7, 22 + i * 7, 26 + i * 7))

        lines = self.index.lines(cue.file)
        start, end = self.index.span(cue.file, cue.symbol)
        self._total = len(lines)

        p = 0.0 if cue.end <= cue.start else min(1.0, max(0.0, (t - cue.start) / (cue.end - cue.start)))
        cursor = start + int(round(p * max(0, (end - start))))
        scroll = self._scroll_for(cursor, start, end)
        font = self._fit(lines, scroll, scroll + self.visible_lines)

        # header:  file.py   >>>   call(args)   ● running · 30 fps
        d.rectangle([0, y0, self.width, y0 + self.header_h], fill=TAB_BG)
        x = self.pad_x
        name = Path(cue.file).name
        name_font = self._font_bold()
        d.text((x, y0 + 11), name, font=name_font, fill=TAB_TEXT)
        x += name_font.getlength(name) + 18
        d.text((x, y0 + 11), ">>>", font=self.font, fill=(120, 128, 140))
        x += self.font.getlength(">>>") + 14
        call = cue.call or f"{cue.symbol or 'main'}()"
        d.text((x, y0 + 11), call, font=self.font, fill=CALLOUT)
        status = f"● running · {self.fps} fps"
        d.text((self.width - self.font.getlength(status) - self.pad_x, y0 + 11),
               status, font=self.font, fill=DOT_GREEN)
        d.line([(0, y0 + self.header_h - 1), (self.width, y0 + self.header_h - 1)],
               fill=(28, 40, 40))

        # code body
        gutter = 18 + int(font.getlength("0") * max(3, len(str(self._total))))
        tx = gutter + 12
        for row in range(self.visible_lines):
            ln = scroll + row
            if ln >= self._total:
                break
            y = self.body_top + row * self.line_h
            active = ln == cursor
            in_symbol = start <= ln <= end
            if in_symbol:
                d.rectangle([0, y, self.width, y + self.line_h], fill=SYMBOL_BG)
            if active:
                d.rectangle([0, y, self.width, y + self.line_h], fill=CURRENT_LINE)
                d.rectangle([0, y, 3, y + self.line_h], fill=ACTIVE_BORDER)

            num = f"{ln + 1:>4}"
            d.text((gutter - 10 - font.getlength(num), y + 4), num, font=font,
                   fill=LINE_NO_ACTIVE if active else LINE_NO)

            for text, colour in highlight(lines[ln].replace("\t", "    ")):
                d.text((tx, y + 4), text, font=font, fill=colour)
                tx += font.getlength(text)
            tx = gutter + 12

        # status bar (its own smaller face: the two halves must not meet)
        sfont = self._font(15)
        sy = y0 + self.height - self.status_h
        d.rectangle([0, sy, self.width, sy + self.status_h], fill=STATUS_BG)
        left = (f"{telemetry.get('stage', '')}   "
                f"solve {telemetry.get('solve', 0.0):.1f}deg   "
                f"built {telemetry.get('built', 0):.0f}%")
        right = (f"Ln {cursor + 1}   UTF-8   Python 3.12   {self.fps} fps")
        d.text((12, sy + 5), left, font=sfont, fill=STATUS_TEXT)
        d.text((self.width - sfont.getlength(right) - 12, sy + 5), right,
               font=sfont, fill=STATUS_TEXT)
        return cursor

    def _font_bold(self):
        """A heavier cut of the mono face for the file name, if one exists."""
        if getattr(self, "_bold", None) is None:
            path = Path(getattr(self.font, "path", "") or "")
            candidates = [
                path.with_name(path.name.replace("Regular", "Bold")) if "Regular" in path.name else None,
                Path("/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"),
                Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"),
            ]
            self._bold = self.font
            for cand in candidates:
                if cand and cand.exists():
                    try:
                        self._bold = ImageFont.truetype(str(cand), self.font.size)
                        break
                    except OSError:
                        continue
        return self._bold
