# Code Tree Video Production Prompt

Give this entire Markdown file to the production agent. Choose a new song for each piece, but keep the two-part screen layout. When the tools are available, deliver runnable source, stills, and a rendered video, not just a production plan.

## 0. Confirm the write target and output

- A linked reference is read-only unless the user explicitly identifies it as the destination. Keep the reference URL, working repository, and release repository separate. Before writing, pushing, or publishing, verify the exact owner/repository, branch, and tag target. If a write target is missing, keep working locally and ask only before publishing.
- A request for a visual correction is not a request to rewrite the lyric text or shift its timings. Keep known-good inputs, releases, and unrelated properties fixed. If an existing video omitted what the user requested, say what it omitted and fix the deliverable, not just its documentation.

## 1. Ask for the song first

If the user has not supplied a song, ask and wait for their answer:

> What song should I turn into a Code Tree? Share the title and artist, plus a link if you want a particular version. You can specify a section or lyric passage, or I can choose the highlight. Let me know if you prefer a programming language or font.

- Do not ask for information the user already gave you. Confirm the recording only when a shared title, live performance, or remix could change the timing or meter.
- **Section priority:** Use the user's timestamps or chosen lyric passage first, then their chosen verse or chorus, then the strongest highlight you can verify. Do not trim a user-specified range just to hit a default duration.
- **Programming language:** Use the language the user requests, including languages not listed below. Default to Python when none is specified. Keep supporting tools such as the encoder or font rasterizer separate. If the requested runtime cannot perform a step on its own, explain the division of work. Never quietly swap languages or display decorative code unrelated to the renderer.
- **Typeface:** Default to Chosun Gulim (`ChosunGu.TTF`). If the user selects another font, use it if it covers the required glyphs. Disclose any substitution by name and explain why it was needed.
- **Content language:** Keep lyrics in their original language and line order. Use the user's preferred language for the on-screen interface and README, or match their conversation language if they did not specify one. Keep a requested translation separate from the original.

## 2. Build the timeline from the lyrics and music

1. **Lock the source before timing.** Record title, artist, recording or mix, source URL, timebase, duration, and the chosen start/end. Prefer the exact official recording or a matching authorized local copy. A live version, remix, reissue, music video intro, or an already-trimmed file can move every cue. Do not assume the duration or title alone proves a match.
2. **Keep words and times independent.** Preserve user-provided lyric wording, punctuation, language, order, and repetitions. Use an authorized timed source, a matching timed file supplied by the user, or measure timing against a permitted recording. If the supplied text is untimed, align it to the reference by line and section, not just by index; confirm counts and check repeated refrains and the last line. If sources disagree, check the recording before picking or changing the offsets. Do not average competing timings or invent missing lyrics. If lyric text is not available for the intended use, keep working on the layout and report that the lyric cut is incomplete; do not present original copy or a test card as the requested lyric video. Do not automatically download, commit, or bundle the recording.
3. **Use two clocks.** Store song cue timestamps and the actual clip offset separately from local render time. `Video time = song time - recording time at video frame 0`; apply that offset once. Stage choreography and editor highlighting may be stretched to fit the clip, but captions must stay on the recording clock. For a full-song request, start at the recording's beginning and cover the requested duration; do not silently deliver just a highlight. For example, a clip starting at 01:46 reaches 01:55 at video time 9.0 s.
4. **Make display rules deliberate.** Record the original vocal or reference timestamp and any display lead as separate fields. Default to no offset for an exact-onset request. The reference clip's 0.55-second early reveal is an optional house style, not a timing correction. Do not use a fade, per-character wipe, or stagger that hides words at a required cue boundary. For explicit in/out cues, use an inclusive start and exclusive end. At constant frame rate the first displayed frame is the first frame at or after cue start. Make confirmed instrumental gaps blank and explicitly clear the last cue instead of leaving it over the outro.
5. **Report the right kind of evidence.** "Matches the LRC/cue sheet" requires checking the encoded frames against those times. "Checked against the vocals" additionally requires timing against the exact recording, not a generic source, a written lyric page, or FFprobe. Check first-vocal onsets across the cut, including repeated hooks and late cues; log the procedure, checked locations, observed offsets and corrections. If you could only verify the file's cue conformance, say so and do not call the result independently vocal-verified. Do not block a good layout or caption test on missing audio, but label that output accurately.

Keep lyric and cue data separate from rendering code. For each cue store **source/recording, song in/out, video in/out or frame indices, lyric line ID or instrumental state, display lead, scene function, and verification status**. The reference `PART <style> <mm:ss.cc> <display length>` format, LRC, SRT, or JSON is acceptable if the render can reproduce those fields. Keep original playback media out of the repo. A timing-only public manifest can use numeric cue IDs and timestamps if lyric or audio source files should remain local.

## 3. Keep this layout in every piece

| Region | At 1080 × 1920 | Fixed rule |
| --- | ---: | --- |
| Top: Code Tree stage | 1080 × 1215 | The tree leads. Use glyph particles, a song-specific palette, lyrics, instrumental titles, and credits. |
| Bottom: source editor | 1080 × 705 | Grayscale only. Show the actual scene source, file and function names, line numbers, and exactly one highlighted line. |

- Default to portrait 9:16, 1080 × 1920, at 30 fps. If another resolution is requested, retain the top/bottom order and roughly 63:37 split. Keep lyrics, props, and camera framing clear of the editor. Start with about 84 px of horizontal safe margin at the reference resolution.
- **Draw the stage with actual characters.** Build the 3D tree by placing glyphs along branches and tapered surfaces, with yaw/pitch, perspective projection, depth, and lighting. Points, lines, shapes, and masks may compute placement, depth, color, or coverage. In the final stage, render props such as stars, bells, gifts, snow, and aurora using ASCII glyphs such as `.`, `:`, `+`, `*`, `#`, and `@`. Do not substitute SVG, a character filter laid over an illustration, or direct compositing of the original shape pixels. **The song title and every large lyric line must also pass through the character renderer.** Do not place normal solid captions over an ASCII tree. Let the input text use its original writing system; the output must be a pattern of individually stamped monospace cells. Use a printable 7-bit ASCII ramp such as `. : + * # @` by default, and make it mandatory when the user says ASCII-only. The reference also uses Unicode block shades; they are an optional mode, not strict ASCII. Small metadata and the legible editor are separate from the headline and lyric lettering.
- **Keep captions large and free of progress decoration.** Make the lyric a clear visual focal point, usually one or two centered lines. Fit with measured glyph width and natural word breaks; do not rewrite the words, clip the last character, or shrink it before considering a better wrap. No segmented cue rail, karaoke underline, progress bar, or clock update around the lyrics unless the user asks for it. The single gray active-code row is not a lyric progress bar and must keep tracking the scene source.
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
- Rasterize the headline and lyric text into a temporary mask with the selected display face. Keep the baseline horizontal and shear the mask about **5° to the right**, rather than rotating the line. Reinforce thin strokes before sampling. Choose glyphs from cell coverage and local peaks, stamp the monospace glyphs into a transparent tile, and discard the mask. Cache tiles by text, font, size, styling, and ramp as appropriate. Never composite the mask, solid outlines, or a hidden smooth duplicate into the final frame. At native-size crop, the strokes must visibly break into discrete glyphs; if they look like a normal font, fix them before a full render. Check baseline, wrap, overhang, and tails of descenders.
- Separate the CLI entry point, render engine, scene source, timeline, lyric data, local fonts, and preview/development docs. Adapt file names and packaging to the chosen language. Give copyable README commands for setup, one still, a short preview, a full render, and font selection.
- Inspect stills from the opening, lyric card, instrumental, transition, and ending; then render a short preview before encoding the whole video. The default public output is H.264 MP4 at 1080 × 1920, 30 fps, about CRF 18, with **no audio track**. No silent PCM, automatic synthesized score, or unrequested recording. If the user asks for audio and supplies a permitted input, synchronize it in a separate output. When reusing the reference Python CLI, pass `--mute` explicitly; otherwise it may add a synthesized score.
- Deliver 5–6 real stills with video and song times and alt text, the MP4, a reproducible cue table, and a development log covering commands, sources, limitations, and what changed after testing. If you cannot render the video, separate completed and missing outputs and provide the actual render command.

## 6. Evidence required before handoff

- **One real cue first.** Render a representative two-line cue and inspect a native-size crop of both the headline and lyrics. Confirm individual cells are visible, margins hold, and no progress marks are present. Inspect a readable full-frame still separately.
- **Boundary tests.** Test missed prerequisites, duplicate or overlapping cues, a nonzero clip offset, repeated text, a genuine gap, the final clear, and one cue after any section split. For the final encoded file, decode at least the frame immediately before and the first frame at each cue boundary you claim to have verified. For short projects and claims such as "all 34 cues," check every boundary. Confirm the expected old/new text or blank state on each side. A screenshot of one cue, a passing parser test, or MP4 metadata is not sufficient.
- **Encoded output.** Inspect decoded frames for readable cell shapes, consistent frame spacing across join points, and no unintended audio track. Keep stream metadata, frame counts, and the checked cue table with the test record. If released, verify the public tag points to the intended source commit and the downloadable asset's hash matches the rendered file. Preserve existing release assets and latest-video labels when publishing a prompt-only update.

### Release checklist

- [ ] The song, artist, version, section, programming language, and font are settled. The user's lyric passage or time range took precedence.
- [ ] The tree and glyph scenery are above; the real scene source is below. No SVG or original shape pixels bypass the glyph renderer.
- [ ] Native-size stills show actual glyph cells inside the title and lyric strokes, readable large text, safe margins, and no lyric progress decoration. The grayscale editor shows exactly one active source row.
- [ ] The file, function, and line track the stage action across multiple cues. Instrumental passages carry no stray lyrics.
- [ ] FFprobe or an equivalent check confirms duration, dimensions, frame rate, frame count, and audio track presence or absence. The report separately identifies any recording-level vocal comparison, cue-sheet-to-frame checks, and playback guidance.
- [ ] Sources and applicable publication permissions are checked. Publish only when requested and only to the named destination. Verify the release asset and report unresolved checks plainly.

### Reference project

- [Must Have Love ASCII development log](https://github.com/hslcrb/must-have-love-ascii/blob/main/docs/DEVLOG.md)
- [Reference CLI and font selection](https://github.com/hslcrb/must-have-love-ascii/blob/main/docs/CLI.md)
- [Reference silent video and stills](https://github.com/hslcrb/must-have-love-ascii)
