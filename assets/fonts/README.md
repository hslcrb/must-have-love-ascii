# assets/fonts

The Hangul in this project is set in **조선굴림체 (ChosunGu)**, the typeface of
조선일보. Its file is *not* committed here, for two reasons: the repository stays
small, and the licence asks that the font be redistributed only in the exact
form the publisher ships.

Fetch it once:

```bash
python3 main.py --fetch-fonts
# or, if you installed the package:
python3 -m must_have_love_ascii.fonts --fetch
```

That downloads `https://fontdown.chosun.com/100/ChosunGu.zip` — the official
link on <https://event.chosun.com/100/100font.html> — and unpacks
`ChosunGu.TTF` into this folder. You can also drop the file here yourself, or
point at it with `--font /path/to/ChosunGu.TTF` / `CHOSUNGU_PATH`.

## Licence (summary)

The intellectual property of Chosun Ilbo's nine exclusive typefaces belongs to
Chosun Ilbo Co., Ltd. They are provided free of charge to individuals and
companies, and users may pass them on to others freely — but the font may not
be modified and sold, and no fee may be charged for copying or distribution.
It must be used in the form in which it is distributed.

Read the full text at the publisher's page above. Without the font the renderer
falls back to any Korean system font (Noto Sans CJK KR, Apple SD Gothic Neo,
Malgun Gothic), so the project still runs.
