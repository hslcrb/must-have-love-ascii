# Code Tree Video Production Prompt

Give this entire Markdown file to the production agent. Choose a new song for each piece, but keep the two-part screen layout. When the tools are available, deliver runnable source, stills, and a rendered video, not just a production plan.

## 1. Ask for the song first

If the user has not supplied a song, ask and wait for their answer:

> What song should I turn into a Code Tree? Share the title and artist, plus a link if you want a particular version. You can specify a section or lyric passage, or I can choose the highlight. Let me know if you prefer a programming language or font.

- Do not ask for information the user already gave you. Confirm the recording only when a shared title, live performance, or remix could change the timing or meter.
- **Section priority:** Use the user's timestamps or chosen lyric passage first, then their chosen verse or chorus, then the strongest highlight you can verify. Do not trim a user-specified range just to hit a default duration.
- **Programming language:** Use the language the user requests, including languages not listed below. Default to Python when none is specified. Keep supporting tools such as the encoder or font rasterizer separate. If the requested runtime cannot perform a step on its own, explain the division of work. Never quietly swap languages or display decorative code unrelated to the renderer.
- **Typeface:** Default to Chosun Gulim (`ChosunGu.TTF`). If the user selects another font, use it if it covers the required glyphs. Disclose any substitution by name and explain why it was needed.
- **Content language:** Keep lyrics in their original language and line order. Use the user's preferred language for the on-screen interface and README, or match their conversation language if they did not specify one. Keep a requested translation separate from the original.

## 2. Build the timeline from the lyrics and music

1. Prefer user-provided lyrics, LRC/SRT files, or material you are allowed to use. If publication rights do not cover the lyrics, preserve the title, section, and mood using original copy or no lyrics. Never invent lyrics and present them as the song's words. Do not automatically acquire recordings or commit them to the repository.
2. Use a permitted recording or timing sheet to check the version and in/out points. If no recording is available, confirm only what the available material supports and mark the rest as estimated or unverified. If you picked the highlight yourself, give one sentence explaining the choice: chorus, transition, or vocal phrasing.
3. For every cue, record **song timestamp / video in and out / lyric or instrumental / action on stage / source file and function**. `Video time = song time - selected start time`. If the clip begins at 01:46 in the song, 9.0 seconds into the video is 01:55.0 in the song. Check whether supplied audio is already trimmed so you do not apply the offset twice.
4. As a starting point, bring in each lyric card about 0.55 seconds before the vocal. Clamp the first card to frame zero; for closely spaced cues, follow the vocal phrasing. Start with a 0.30-second line entrance and a 0.22-second card fade. For Korean, aim for about 4–9 syllables per line. For other writing systems, use measured width and natural word breaks. During an instrumental passage, clear the previous lyric and give the space to a title, a still life, or movement in the tree.

Keep lyric and cue data separate from rendering code. Use the reference project's `PART <style> <mm:ss.cc> <maximum display time in seconds>` header followed by the display lines, or use LRC/JSON with equivalent fields. If the user does not specify a duration, let the highlight determine it. The reference runs 40 seconds; other songs need not.

## 3. Keep this layout in every piece

| Region | At 1080 × 1920 | Fixed rule |
| --- | ---: | --- |
| Top: Code Tree stage | 1080 × 1215 | The tree leads. Use glyph particles, a song-specific palette, lyrics, instrumental titles, and credits. |
| Bottom: source editor | 1080 × 705 | Grayscale only. Show the actual scene source, file and function names, line numbers, and exactly one highlighted line. |

- Default to portrait 9:16, 1080 × 1920, at 30 fps. If another resolution is requested, retain the top/bottom order and roughly 63:37 split. Keep lyrics, props, and camera framing clear of the editor. Start with about 84 px of horizontal safe margin at the reference resolution.
- **Draw the stage with actual characters.** Build the 3D tree by placing glyphs along branches and tapered surfaces, with yaw/pitch, perspective projection, depth, and lighting. Points, lines, shapes, and masks may compute placement, depth, color, or coverage. In the final stage, render props such as stars, bells, gifts, snow, and aurora using ASCII glyphs such as `.`, `:`, `+`, `*`, `#`, and `@`. Do not substitute SVG, a character filter laid over an illustration, or direct compositing of the original shape pixels. Lyrics and interface text may use the characters their languages require.
- Compute glyph density from cell coverage with a contribution from local highlights. Preserve narrow outlines without overfilling a dark sky. Use a fixed seed for placements and anchor sparse patterns to screen coordinates so they do not flicker from frame to frame. Cache glyph masks, accumulate their light additively, then apply bloom and tone mapping. Reduce bloom if it obscures character edges or lyric strokes.
- **Keep the editor black, charcoal, and white.** Start with `#0f0f0f` for the background, `#282828` for the current line, and `#161616` for the header and status bar. Put a thin gray tick at the left of the current line. Use brightness, not hue, to distinguish syntax. Keep stage colors out of the editor. Avoid a green terminal tint and full-function highlights.
- Derive the `filename >>> function(…)` header and line numbers from **the source that renders the current scene**. Use the AST for Python; for other languages use parser or linter source ranges, or verifiable anchors and line numbers. Move the highlight through the function as the scene progresses. Do not call it a debugger trace. Aim for roughly 68 characters per displayed source line. Expand tabs and measure the actual monospace glyph width, including the last column. Wrap the real source or scale it to fit rather than clipping it.

## 4. Let the song lead the palette

These palettes are starting points for the **upper stage only**. The song and the user's taste come first. A Python project need not turn blue, and a Ruby project should not turn the editor red.

| Programming language | Example stage palette | Motion and texture |
| --- | --- | --- |
| Python | Versatile: deep navy and warm gold, or any palette that suits the song | Smooth shifts in density; independent scene functions |
| Ruby | Ruby red, burgundy, coral, and warm amber accents | Brief gem-like flashes and rich red shadows |
| JavaScript / TypeScript | Lemon amber / cobalt and ice blue | Beat-driven garlands with clean transitions |
| Rust / C or C++ | Copper and charcoal / steel and cool silver | Crisp structures, metallic glints, restrained bursts of particles |
| Go / Kotlin / Swift | Cyan and white / violet and peach / orange and cream | Adjust contrast, speed, and particle size to suit the song |

For an unlisted language, choose a dominant hue, a companion hue, and a light tone for legibility. Keep the tree and editor in place through the opening, build, pause, and ending. Vary props, color, camera work, and particles. Gifts and gold bells suit the reference Christmas song; they are not mandatory.

## 5. Fonts, project structure, and outputs

- Keep the original Chosun Gulim in a local `fonts/` directory. Do not fetch it during a render. Use an existing bundled original or confirm the official source and redistribution terms and keep its notice separate. Let users select local TTF, OTF, or TTC files by name. Report missing files or unsupported glyphs. Do not bundle a font unless redistribution is allowed.
- Rasterize lyrics, instrumental titles, and credits with the selected face. Keep each baseline horizontal and apply about **5° of rightward horizontal shear** to the glyph image, not a rotation of the whole line. Reinforce thin strokes by about half a cell before sampling onto the glyph grid. Check the baseline, line spacing, sheared overhang, and last character. The editor and stage particles retain their separate monospace fonts.
- Separate the CLI entry point, render engine, scene source, timeline, lyric data, local fonts, and preview/development docs. Adapt file names and packaging to the chosen language. Give copyable README commands for setup, one still, a short preview, a full render, and font selection.
- Inspect stills from the opening, lyric card, instrumental, transition, and ending; then render a short preview before encoding the whole video. The default public output is H.264 MP4 at 1080 × 1920, 30 fps, about CRF 18, with **no audio track**. No silent PCM, automatic synthesized score, or unrequested recording. If the user asks for audio and supplies a permitted input, synchronize it in a separate output. When reusing the reference Python CLI, pass `--mute` explicitly; otherwise it may add a synthesized score.
- Deliver 5–6 real stills with video and song times and alt text, the MP4, a reproducible cue table, and a development log covering commands, sources, limitations, and what changed after testing. If you cannot render the video, separate completed and missing outputs and provide the actual render command.

## 6. Final checks

- [ ] The song, artist, version, section, programming language, and font are settled. The user's lyric passage or time range took precedence.
- [ ] The tree and glyph scenery are above; the real scene source is below. No SVG or original shape pixels bypass the glyph renderer.
- [ ] Stills confirm glyph coverage, horizontal baselines, safe margins, code width, and the single highlighted line.
- [ ] The file, function, and line track the stage action across multiple cues. Instrumental passages carry no stray lyrics.
- [ ] FFprobe or an equivalent check confirms duration, dimensions, frame rate, frame count, and audio track presence or absence. Report test results separately from actual renders.
- [ ] Sources and publication rights for music, lyrics, fonts, and code are checked. Publish or create releases only when requested.

### Reference project

- [Must Have Love ASCII development log](https://github.com/hslcrb/must-have-love-ascii/blob/main/docs/DEVLOG.md)
- [Reference CLI and font selection](https://github.com/hslcrb/must-have-love-ascii/blob/main/docs/CLI.md)
- [Reference silent video and stills](https://github.com/hslcrb/must-have-love-ascii)
