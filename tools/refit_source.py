#!/usr/bin/env python3
"""Refit the files the editor panel shows to a readable line width.

The panel under the picture draws the real source of the act on screen. A line
wider than the panel would be cut at the right edge, so every file the panel can
show is kept inside 68 columns: prose is rewrapped paragraph by paragraph, long
calls are broken at a comma and continued under the open bracket.

    python3 tools/refit_source.py            # rewrite in place
    python3 tools/refit_source.py --check    # report only, exit 1 on a long line
"""
from __future__ import annotations

import io
import re
import sys
import textwrap
import tokenize
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 68

FILES = (
    "src/must_have_love_ascii/scenes/act1_stars.py",
    "src/must_have_love_ascii/scenes/act2_streaks.py",
    "src/must_have_love_ascii/scenes/act3_scurve.py",
    "src/must_have_love_ascii/scenes/act4_tree.py",
    "src/must_have_love_ascii/scenes/act5_lyrics.py",
    "must_have_love.py",
)

CODE_HINT = re.compile(r"^(python3|git |pip |\$ |import |def |from )")


def dw(text: str) -> int:
    """Display width: Hangul and other wide characters count twice."""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1
               for c in text)


def indent_of(line: str) -> str:
    return line[: len(line) - len(line.lstrip(" "))]


# ----------------------------------------------------------------------
# strings
# ----------------------------------------------------------------------
def refit_docstring(raw: str, indent: str) -> str:
    """Rewrap the prose of a triple quoted string, keeping code samples."""
    m = re.match(r'^([A-Za-z]*)("""|\'\'\')(.*)(\2)$', raw, re.S)
    if not m:
        return raw
    prefix, quote, body = m.group(1), m.group(2), m.group(3)
    lines = body.split("\n")
    if len(lines) < 2:
        text = body.strip()
        if dw(indent + prefix + quote + text + quote) <= LIMIT:
            return raw
        width = max(24, LIMIT - len(indent))
        wrapped = textwrap.wrap(text, width=width, break_long_words=False,
                                break_on_hyphens=False)
        if len(wrapped) == 1:
            return raw
        return (indent + prefix + quote + wrapped[0] + "\n"
                + "\n".join(indent + w for w in wrapped[1:])
                + "\n" + indent + quote)
    head, rest = lines[0], lines[1:]
    # a closing quote on its own line is part of the shape, drop it for now
    tail_quote = ""
    if rest and rest[-1].strip() == "":
        rest = rest[:-1]
    inner = [ln for ln in rest if ln.strip()]
    common = min((len(ln) - len(ln.lstrip()) for ln in inner), default=0)
    stripped = [ln[common:] if ln.strip() else "" for ln in rest]

    blocks: list[list[str]] = [[]]
    for ln in stripped:
        if not ln.strip():
            blocks.append([])
        else:
            blocks[-1].append(ln)

    width = max(24, LIMIT - len(indent))
    out: list[str] = []
    first_text = head.strip()
    if first_text:
        out.append(first_text)
    for block in blocks:
        if not block:
            out.append("")
            continue
        if any(CODE_HINT.match(ln.strip()) for ln in block):
            out.extend(block)
            continue
        text = " ".join(ln.strip() for ln in block)
        out.extend(textwrap.wrap(text, width=width, break_long_words=False,
                                 break_on_hyphens=False))

    if out and out[0] == "":
        out = out[1:]
    if not out:
        return raw
    body_lines = [out[0]]
    body_lines.extend(out[1:])
    rendered = (indent + prefix + quote + body_lines[0] + "\n"
                + "\n".join(indent + ln if ln else "" for ln in body_lines[1:])
                + "\n" + indent + quote)
    return rendered


def refit_strings(lines: list[str], src: str) -> list[str]:
    spans = []
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.STRING and tok.start[0] != tok.end[0]:
            text = "\n".join(lines[tok.start[0] - 1:tok.end[0]])
            spans.append((tok.start[0], tok.end[0], text,
                          tok.start[1]))
    for start, end, text, col in reversed(spans):
        new = refit_docstring(text, " " * col)
        if new != text:
            lines[start - 1:end] = new.split("\n")
    return lines


# ----------------------------------------------------------------------
# comments
# ----------------------------------------------------------------------
def refit_comments(lines: list[str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.lstrip()
        if stripped.startswith("#") and stripped.strip("#- ").strip():
            lead = indent_of(line)
            j = i
            while (j + 1 < len(lines)
                   and lines[j + 1].lstrip().startswith("#")
                   and lines[j + 1].strip("#- ").strip()
                   and indent_of(lines[j + 1]) == lead):
                j += 1
            block = lines[i:j + 1]
            if max(dw(b) for b in block) > LIMIT:
                marker = "#: " if stripped.startswith("#:") else "# "
                words = []
                for b in block:
                    body = re.sub(r"^#+:?\s?", "", b.strip())
                    words.append(body)
                text = " ".join(words)
                width = max(24, LIMIT - dw(lead + marker))
                wrapped = textwrap.wrap(text, width=width,
                                        break_long_words=False,
                                        break_on_hyphens=False)
                out.extend(lead + marker + w for w in wrapped)
                i = j + 1
                continue
        out.append(line)
        i += 1
    return out


# ----------------------------------------------------------------------
# code
# ----------------------------------------------------------------------
def split_code(line: str, limit: int = LIMIT) -> list[str]:
    """Break one long statement at its commas (or at an operator)."""
    out: list[str] = []
    cur = line
    guard = 0
    while dw(cur) > limit and guard < 10:
        guard += 1
        depth = 0
        quote = ""
        commas: list[int] = []
        ops: list[int] = []
        for i, ch in enumerate(cur):
            if quote:
                if ch == quote and cur[i - 1] != "\\":
                    quote = ""
                continue
            if ch in "\"'":
                quote = ch
            elif ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
            elif ch == "," and depth > 0:
                commas.append(i + 1)
            elif cur.startswith((" + ", " - ", " * ", " / ", " and ",
                                 " or ", " if ", " else "), i):
                ops.append(i + 1)
        pool = commas or ops
        best = None
        for pos in pool:
            head = cur[:pos].rstrip()
            if limit * 0.40 < dw(head) <= limit:
                best = pos
        if best is None:
            # a comment can simply be pushed to its own line
            pos = cur.find("  # ")
            if pos > 0 and dw(cur[:pos]) <= limit:
                out.append(cur[:pos].rstrip())
                out.append(indent_of(cur) + "    " + cur[pos:].strip())
                cur = out.pop()
                break
            break
        out.append(cur[:best].rstrip())
        pad = indent_of(cur) + " " * 4
        cur = pad + cur[best:].strip()
    out.append(cur)
    return out


def refit(path: Path) -> bool:
    src = path.read_text(encoding="utf-8")
    lines = refit_strings(src.splitlines(), src)
    lines = refit_comments(lines)
    # only prose is rewritten automatically: code lines are hand wrapped,
    # because a machine split statement reads badly in the panel
    final: list[str] = []
    for line in lines:
        final.append(line)
    new = "\n".join(final) + "\n"
    if new != src:
        path.write_text(new, encoding="utf-8")
        return True
    return False


def report() -> int:
    bad = 0
    for name in FILES:
        path = ROOT / name
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if dw(line) > LIMIT:
                bad += 1
                print(f"{name}:{n}  {dw(line):3d}  {line}")
    print(f"{bad} line(s) over {LIMIT} columns")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--check" in argv:
        return report()
    for name in FILES:
        path = ROOT / name
        changed = refit(path)
        print(f"{'rewrote' if changed else 'ok     '} {name}")
    return report()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
