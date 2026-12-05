"""Compile one restricted multilingual Markdown source into TSX and static HTML."""
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LANGS = ('ko', 'en', 'ja')
LINK = re.compile(r'- \[(E\d{2})\]\((https://github\.com/hslcrb/must-have-love-ascii/[A-Za-z0-9./_-]+)\)')
REF = re.compile(r'\[(E\d{2})\]')


def parse(raw):
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    if not lines or not lines[0].startswith('# '):
        raise ValueError('missing title')
    title = lines.pop(0)[2:]
    sections = {lang: [] for lang in LANGS}
    evidence = {}
    seen = []
    current = None
    for line in lines:
        if line.startswith('## '):
            current = line[3:]
            seen.append(current)
        elif current == 'evidence':
            match = LINK.fullmatch(line)
            if not match or match[1] in evidence:
                raise ValueError('invalid or duplicate evidence link')
            evidence[match[1]] = match[2]
        elif current in sections and line.startswith('### '):
            sections[current].append((line[4:], []))
        elif current in sections and sections[current] and not line.startswith(('#', '-', '`')):
            sections[current][-1][1].append(line)
        else:
            raise ValueError('unsupported Markdown structure')
    if seen != [*LANGS, 'evidence'] or not evidence:
        raise ValueError('missing, duplicate or reordered language/evidence blocks')
    signatures = []
    for lang in LANGS:
        if not sections[lang] or any(not h or not p for h, p in sections[lang]):
            raise ValueError('empty section')
        signature = [tuple(REF.findall(' '.join(p))) for _, p in sections[lang]]
        if any(not ids for ids in signature) or set(sum(signature, ())) != set(evidence):
            raise ValueError('missing or unknown evidence')
        signatures.append(signature)
    if signatures[0] != signatures[1] or signatures[0] != signatures[2]:
        raise ValueError('language evidence mismatch')
    return title, sections, evidence


def generate(raw):
    title, sections, evidence = parse(raw)
    literal = json.dumps
    text = lambda value: '{' + literal(value) + '}'
    out = ['// Generated; edit integrated.md instead.', 'import {h, page} from "./view";', 'const body = <main><nav aria-label="Languages"><a href="#ko">한국어</a><a href="#en">English</a><a href="#ja">日本語</a><a href="#evidence">Evidence</a></nav>']
    for lang, items in sections.items():
        out.append(f'<article id="{lang}" lang="{lang}"><h1>{text(title)}</h1>')
        for heading, paragraphs in items:
            out.append(f'<h2>{text(heading)}</h2>')
            out.extend(f'<p>{text(p)}</p>' for p in paragraphs)
        out.append('</article>')
    out.append('<section id="evidence" lang="en"><h2>Evidence</h2><ul>')
    out.extend(f'<li><a href={text(url)}>{text(key)}</a></li>' for key, url in evidence.items())
    out.append('</ul></section></main>;')
    digest = hashlib.sha256(raw.encode('utf-8')).hexdigest()
    out.append(f'console.log(page({literal(title)}, body, {literal(digest)}));')
    return '\n'.join(out) + '\n'


def build(source=ROOT / 'integrated.md', output=ROOT / 'dist'):
    if subprocess.check_output(['tsc', '--version'], text=True).strip() != 'Version 5.8.3':
        raise RuntimeError('TypeScript 5.8.3 required')
    generated = generate(source.read_text(encoding='utf-8'))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / 'generated.tsx').write_text(generated, encoding='utf-8')
        shutil.copyfile(ROOT / 'view.ts', path / 'view.ts')
        subprocess.run(['tsc', '--strict', '--jsx', 'react', '--jsxFactory', 'h', '--target', 'ES2022', '--module', 'commonjs', 'generated.tsx', 'view.ts'], cwd=path, check=True)
        html = subprocess.check_output(['node', 'generated.js'], cwd=path)
        output.mkdir(parents=True, exist_ok=True)
        for name, data in [('generated.tsx', generated.encode('utf-8')), ('index.html', html)]:
            temp = output / (name + '.tmp')
            temp.write_bytes(data)
            temp.replace(output / name)
    print('Built', output / 'index.html')


if __name__ == '__main__':
    build()
