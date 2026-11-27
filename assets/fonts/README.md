# Optional local font overrides

A fresh checkout and the installed Python package already contain the unmodified
[ChosunGu font and publisher notice](../../src/must_have_love_ascii/data/CHOSUNGU-NOTICE.md).
There is nothing to download before rendering.

To use another local font, pass `--font /path/to/font.ttf` or set `CHOSUNGU_PATH`.
Existing checkouts with a local font in this directory can still use it via either
override. When no explicit path is supplied, the bundled font takes precedence.
