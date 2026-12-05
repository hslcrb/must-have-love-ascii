# Integrated history development log

## Implementation
The original renderer remains unchanged. The sole multilingual narrative is [integrated.md](integrated.md); five aligned topics, three locales, nine references. The source is parsed with a deliberately restricted grammar, evidence order and locale coverage are validated, and TSX is generated at build time. TypeScript compiles the TSX using a small escaped HTML JSX factory; no React or npm dependency is introduced into the Python product. The static page uses charcoal, light text and warm gold links inspired by the existing art and panel. No third-party artwork, song lyrics, font binary or audio is added by this change.

From the repository root:

~~~sh
cd docs/history
python build.py
python -m unittest -v test_build.py
~~~

Requires Python 3.10+, Node, and TypeScript CLI 5.8.3 (verified locally with Python 3.13.5 and Node v22.16.0). Outputs dist/generated.tsx and dist/index.html. Build again after editing integrated.md. Dist is ignored by Git; open the local HTML in a permitted browser. The document build is deliberately independent of the video package and production publishing. No install or deployment changes.

## Direct and historical evidence
Cutoff: 6ee2326dced8f3c920d65edd45dd4cfc483d9d9c. Main has 21 listed commits with 20 linear parent edges; four tags point to commits within that list. Selected initial, character conversion, bundled font, font relocation and prompt diffs were inspected. Current preview composite (02308a71c94e5b2ecc11eb7e6c7e0731b27b9319) and oblique close-up (635a902e9643eee0c92293a948d99abafa64e9f4) were decoded and visually inspected: golden text assembled from cells, horizontal line alignment, colored tree and gifts, charcoal source panel. This is inspection of stored images, not freshly rendered frames.

The bundled ChosunGu.TTF was retrieved as base64 and decoded: 4,972,060 bytes, Git blob 953386f09aee424a7e8e8cb08ea4c44733bdedcb. A SHA-256 computation validated against the standard abc test vector returned d6fab61a754bc7bfd0e5e4259b3ab4156f0386a0ada0679329a31d130f38da81, matching the repository notice. This verifies bundled bytes against the notice, not independent re-download of the publisher ZIP. MIT covers code; the separate font notice cites publisher terms. Existing README attributes lyric rights to holders. Neither code license nor absence of the original audio proves lyric or video redistribution permission. Release metadata for the silent MP4 lists 42,418,593 bytes and sha256:d3185b55e0cfbbe4d3f2a830d9324b7b8b799d12aee436c056b44b9ed8d05861, consistent with previous devlog; no new MP4 byte check.

## Actual document tests
Local authored source mirror, not complete product checkout. Git blob hashes for the tested MD, build.py, view.ts, test_build.py and .gitignore match the uploaded blobs.
- python build.py: exit 0; generated TSX and HTML.
- python -m unittest -v test_build.py: 3 tests, OK, exit 0 (locale evidence parity, deterministic generation, missing-language/unsafe-link rejection, source editing, escaping script-like text, preservation of prior output when validation fails).
- SHA-256 generated.tsx: e85cfcb721d4952c6c6d4696bd9f7d814dcb37a33e49ab07c917d7e900e0f165.
- SHA-256 index.html: a3ff76555abf2617c2361d457c47f3e56722ec9c9b97e2088c6d7221b72db1b6.
- Browser launch Chromium 144.0.7559.96 succeeded, but opening the local file returned Page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR; browser test exit 1. Actual URL and accessibility audit remain incomplete.

## Remaining work
git clone --no-checkout https://github.com/hslcrb/must-have-love-ascii.git source returned exit 128, fatal: unable to access 'https://github.com/hslcrb/must-have-love-ascii.git/': Could not resolve host: github.com. Full product checkout, original unit tests, packaging, six stills and 1,200-frame video reproduction were not run. Prior devlog test results are historical, not new results. Complete semantic diff review and asset rights confirmation remain pending. The new documentation is a partial evidence-based history, not an assertion of complete audit. No original assets or renderer modified; no merge/deployment performed.
