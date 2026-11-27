"""Command line: render the short, dump stills, inspect fonts, make the score."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import audio_synth, fonts
from .timeline import DURATION


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="must-have-love-ascii",
        description="Render a 9:16 ASCII-art music video: four acts of light, a 3D ASCII "
                    "Christmas tree in royal gold, and the lyrics of 'Must Have Love' as "
                    "ChosunGu-rasterised ASCII art.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "examples:\n"
            "  python3 main.py\n"
            "  python3 main.py --audio ~/Music/MustHaveLove.mp3 --out love.mp4\n"
            "  python3 main.py --still 12.5 --out preview_act4.png\n"
            "  python3 main.py --stills output/stills\n"
            "  python3 -m must_have_love_ascii.fonts --check\n"
        ),
    )
    p.add_argument("--out", default="output/must_have_love_ascii_1080x1920.mp4",
                   help="output video (or .png when --still is given)")
    p.add_argument("--audio", default=None,
                   help="your own recording of the song (mp3/m4a/wav); default: built-in synth score")
    p.add_argument("--audio-start", type=float, default=0.0, metavar="SECONDS",
                   help="start this far into the audio file, e.g. 106 for 1:46")
    p.add_argument("--fps", type=int, default=30, help="frames per second (default 30)")
    p.add_argument("--duration", type=float, default=DURATION,
                   help=f"length in seconds (default {DURATION:g})")
    p.add_argument("--still", type=float, default=None, metavar="SECONDS",
                   help="render a single PNG frame at this time instead of a video")
    p.add_argument("--stills", default=None, metavar="DIR",
                   help="render the four key stills into DIR")
    p.add_argument("--lyrics", default=None, help="lyrics file (default lyrics/must_have_love.txt)")
    p.add_argument("--font", default=None, help="display font filename inside the fonts directory")
    p.add_argument("--seed", type=int, default=11, help="random seed for the tree and stars")
    p.add_argument("--exposure", type=float, default=1.16, help="overall light gain")
    p.add_argument("--bloom", type=float, default=1.0, help="halo strength multiplier")
    p.add_argument("--handle", default="@the_yunseul.kr · Rheehose", help="the signature shown under the stage badge")
    p.add_argument("--no-ui", action="store_true", help="hide the telemetry overlays")
    p.add_argument("--start", type=float, default=0.0, help="start time (seconds)")
    p.add_argument("--end", type=float, default=None, help="end time (seconds)")
    p.add_argument("--mute", action="store_true", help="render without any audio track")
    p.add_argument("--quiet", action="store_true", help="no progress output")
    p.add_argument("--fetch-fonts", action="store_true", help="legacy option: report the bundled font without downloading")
    p.add_argument("--list-fonts", action="store_true", help="list selectable local display fonts")
    return p


KEY_STILLS = (("01_gift_boxes", 2.0), ("02_golden_bells", 9.2),
               ("03_lyric_card", 14.6), ("04_royal_gold_tree", 20.5),
               ("05_title_break", 27.0), ("06_last_couple", 39.2))


def run(argv: list[str]) -> int:
    args = build_parser().parse_args(argv)

    if args.fetch_fonts:
        return fonts.report_bundled_font()

    if args.list_fonts:
        print(f"fonts: {fonts.FONT_DIR}")
        for path in fonts.available_fonts():
            suffix = " (default)" if path == fonts.BUNDLED_CHOSUNGU else ""
            print(f"  {path.name}{suffix}")
        return 0

    try:
        display_face = fonts.display_font_path(args.font)
        fonts.display_font(16, display_face)
    except (ValueError, OSError) as error:
        print(f"Font error: {error}", file=sys.stderr)
        return 2
    print(fonts.font_report(display_face))

    from .render import Renderer

    renderer = Renderer(
        fps=args.fps,
        duration=args.duration,
        seed=args.seed,
        lyrics_path=args.lyrics,
        display_face=display_face,
        exposure=args.exposure,
        bloom_scale=args.bloom,
        handle=args.handle,
        show_ui=not args.no_ui,
    )

    if args.still is not None:
        path = renderer.still(args.still, args.out if args.out.endswith(".png") else "output/still.png")
        print(f"· still {args.still:g}s → {path}")
        return 0

    if args.stills:
        out_dir = Path(args.stills)
        for name, when in KEY_STILLS:
            p = renderer.still(when, out_dir / f"{name}.png")
            print(f"· {when:5.1f}s → {p}")
        return 0

    out = Path(args.out)
    print(f"· rendering {args.duration:g}s at {args.fps} fps → {out}")
    renderer.render(out, audio=args.audio, mute=args.mute,
                    progress=not args.quiet, start=args.start,
                    end=args.end, audio_start=args.audio_start)
    size = out.stat().st_size / 1e6 if out.exists() else 0.0
    print(f"✓ {out}  ({size:.1f} MB)")
    return 0


def main() -> int:  # pragma: no cover
    return run(sys.argv[1:])


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
