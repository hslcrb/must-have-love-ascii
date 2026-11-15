"""The frame machine: draws one 1080x1920 frame at time t, and streams video.

Per frame:
    1. background (night sky, aurora, bokeh orbs)
    2. characters (additive glyph layer, HDR)
    3. bloom (the halo that turns glyphs into light)
    4. tone map and vignette (the only place highlights clip)
    5. editor panel (real source code underneath)
    6. overlays (handle, telemetry, clock, credit)
"""
from __future__ import annotations

import os
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

from . import audio_synth, fonts, palette, ui
from .ascii_lyrics import TextRaster
from .code_panel import CodePanel, SourceIndex
from .engine import (FloatFrame, GlyphAtlas, Grid, clamp01, ease_out_cubic,
                     multi_bloom, smoothstep)
from .scenes import act1_stars, act2_streaks, act3_scurve, act4_tree, act5_lyrics
from .scenes.sky import Sky, StarField
from .timeline import (BAR, CARD, DURATION, LYRIC_END, LYRIC_START,
                       bar_phase, beat_phase, card_at, cue_at, moment,
                       stage_at)

REPO_ROOT = fonts.REPO_ROOT


def ffmpeg_exe() -> str:
    env = os.environ.get("FFMPEG")
    if env:
        return env
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # noqa: BLE001
        found = shutil.which("ffmpeg")
        if found:
            return found
    raise RuntimeError("ffmpeg not found: install ffmpeg or pip install imageio-ffmpeg")


class Renderer:
    def __init__(
        self,
        *,
        width: int = 1080,
        height: int = 1920,
        fps: int = 30,
        duration: float = DURATION,
        art_height: int = 1215,
        seed: int = 11,
        lyrics_path: str | Path | None = None,
        font_size: int = 13,
        lyric_font_size: int = 9,
        handle: str = "@the_yunseul.kr · Rheehose",
        show_ui: bool = True,
        bloom_scale: float = 1.0,
        exposure: float = 1.16,
        code_lines: int | None = None,
    ):
        self.width = width
        self.height = height
        self.fps = fps
        self.duration = duration
        self.art_height = art_height
        self.handle = handle
        self.show_ui = show_ui
        self.bloom_scale = bloom_scale
        self.exposure = exposure

        # character grids: coarse for the art, fine for lyrics and the star
        self.atlas = GlyphAtlas(fonts.mono_font(font_size))
        self.grid = Grid.for_region(self.atlas, width, art_height)
        self.fine_atlas = GlyphAtlas(fonts.mono_font(lyric_font_size))
        self.fine_grid = Grid.for_region(self.fine_atlas, width, art_height)

        rng = np.random.default_rng(seed)
        self.sky = Sky(width, art_height, seed=seed)
        self.field = StarField(self.grid, rng, count=640, bright=95)
        self.sparkles = act1_stars.build_sparkles()
        self.tree = act4_tree.build_tree(seed=seed)
        lyr = Path(lyrics_path) if lyrics_path else (
            REPO_ROOT / "lyrics" / "must_have_love.txt")
        self.sheet = (act5_lyrics.LyricSheet.load(lyr) if lyr.exists()
                      else act5_lyrics.LyricSheet([]))
        self.raster = TextRaster(self.fine_grid, str(fonts.display_font_path()),
                                 ramp=palette.RAMP_LYRIC)

        self.panel = CodePanel(
            SourceIndex(REPO_ROOT),
            fonts.mono_font(19),
            width=width,
            height=height - art_height,
            top=art_height,
            line_h=28,
            fps=fps,
        )

    # ------------------------------------------------------------------
    def frame(self, t: float) -> Image.Image:
        m = moment(t)
        art = FloatFrame(self.width, self.art_height)
        tele = {"letters": 0, "lights": 0, "rotation": 0.0, "stage": ""}
        aurora = 0.0
        gold_bg = 0.0
        wheel = 0.0
        bokeh = 0.30
        field_gain = 0.62

        if m.key == "stars":
            tele["letters"] += self.field.draw(art, self.grid, t,
                                               gain=field_gain)
            r = act1_stars.draw_act1(art, self.grid, self.sparkles, t)
            tele["letters"] += r["letters"]
            tele["lights"] = r["lights"]
            bokeh = 0.34

        elif m.key == "streaks":
            tele["letters"] += self.field.draw(art, self.grid, t,
                                               gain=field_gain * 0.9)
            r = act2_streaks.draw_act2(art, self.grid, self.sparkles, t)
            tele["letters"] += r["letters"]
            tele["lights"] = r["lights"]
            aurora = 0.10
            bokeh = 0.45

        elif m.key == "scurve":
            tele["letters"] += self.field.draw(art, self.grid, t,
                                               gain=field_gain * 0.85)
            r = act3_scurve.draw_act3(art, self.grid, t)
            tele["letters"] += r["letters"]
            aurora = 0.10 + 0.18 * m.progress
            gold_bg = 0.10 * m.progress
            wheel = 0.10 + 0.10 * m.progress
            bokeh = 0.55

        elif m.key == "tree":
            tele["letters"] += self.field.draw(art, self.grid, t,
                                               gain=field_gain * 0.75)
            # the tree fills the bar before the chorus, then holds for two
            # beats and lifts, so the first lyric card lands on a downbeat
            grow = ease_out_cubic(clamp01(m.local / 3.2))
            gold_amt = smoothstep(1.4, 4.6, m.local)
            aurora = 0.22 + 0.40 * smoothstep(1.4, 5.4, m.local)
            ghost = 1.0 - smoothstep(0.0, 1.6, m.local)
            tele["letters"] += act3_scurve.ghost_ribbon(
                art, self.grid, t, gain=0.40 * ghost)
            gold_bg = 0.55 * smoothstep(1.2, 4.6, m.local)
            bokeh = 0.55 + 0.55 * smoothstep(1.2, 4.8, m.local)
            wheel = 0.26 + 0.05 * m.local
            soft = 0.45 * smoothstep(2.0, 5.6, m.local)
            act4_tree.soft_glow(art, t, soft, center=(540.0, 760.0))
            act4_tree.ground_light(art, t, 0.6 * smoothstep(1.0, 3.6, m.local))
            # the lift into the chorus: a swell on the last bar
            lift = smoothstep(LYRIC_START - 1.2, LYRIC_START, t)
            if lift > 0:
                act4_tree.soft_glow(art, t, 0.55 * lift,
                                    center=(540.0, 700.0))
            r = act4_tree.draw_tree(
                art, self.grid, self.tree, t,
                yaw=0.30 + m.local * 0.30,
                grow=grow,
                gold=gold_amt,
                gain=1.0 + 0.16 * lift,
                center=(540.0, 1120.0),
                focal=1500.0,
                scale=0.84,
                topper_grid=self.fine_grid,
            )
            tele["letters"] += r["letters"] + act4_tree.light_rain(
                art, self.grid, t, top_row=60, count=260,
                gain=0.30 * smoothstep(2.4, 5.0, m.local))
            tele["rotation"] = r["rotation"]
            tele["lights"] = int((self.tree.kind > 0).sum())

        elif m.key == "lyrics":
            aurora = 0.86
            gold_bg = 0.42
            wheel = 0.50
            bokeh = 1.0
            # the whole card breathes with the bar
            beat = 1.0 - bar_phase(t)
            tele["letters"] += self.field.draw(art, self.grid, t, gain=0.35)
            r = act4_tree.draw_tree(
                art, self.grid, self.tree, t,
                yaw=0.30 + (t - 11.0) * 0.15,
                grow=1.0,
                gold=0.85,
                gain=0.40,
                center=(540.0, 620.0),
                focal=1500.0,
                scale=0.46,
            )
            tele["rotation"] = r["rotation"]
            tele["lights"] = int((self.tree.kind > 0).sum())
            tele["letters"] += act4_tree.light_rain(
                art, self.grid, t, top_row=34, count=150, gain=0.18)
            tele["letters"] += self._draw_lyrics(art, t)

        else:  # outro
            aurora = 1.0
            gold_bg = 0.5
            wheel = 0.62
            bokeh = 1.15
            tele["letters"] += self.field.draw(art, self.grid, t, gain=0.45)
            r = act4_tree.draw_tree(
                art, self.grid, self.tree, t,
                yaw=0.30 + (t - 11.0) * 0.15,
                grow=1.0,
                gold=0.9,
                gain=0.5,
                center=(540.0, 470.0),
                focal=1500.0,
                scale=0.38,
            )
            tele["letters"] += r["letters"]
            tele["rotation"] = r["rotation"]
            tele["lights"] = int((self.tree.kind > 0).sum())
            title_gain = smoothstep(0.0, 0.7, m.local)
            res = act5_lyrics.draw_title(
                art, self.fine_grid, self.raster,
                ["MUST HAVE", "LOVE"],
                t, gain=1.0 * title_gain, center_y=880, effect="sparkle",
            )
            tele["letters"] += res["letters"]

        # light: background, characters, halo, tone map
        bg = self.sky.background(t, aurora=aurora, gold=gold_bg,
                                 wheel_pos=wheel, bokeh=bokeh)
        glow = multi_bloom(art.buf) * (0.62 * self.bloom_scale)
        hdr = bg + art.buf + glow
        hdr *= self.sky.vignette
        tone = np.clip(1.0 - np.exp(-hdr * self.exposure), 0.0, 1.0) ** 1.02
        art_img = Image.fromarray((tone * 255.0 + 0.5).astype(np.uint8), "RGB")

        canvas = Image.new("RGB", (self.width, self.height), (9, 10, 13))
        canvas.paste(art_img, (0, 0))

        stage = stage_at(t)
        tele["stage"] = f"{stage.index}/{stage.total} {stage.label}"
        tele["solve"] = (tele["rotation"] * 1.7) % 360.0
        tele["built"] = 100.0 * clamp01(t / max(0.1, self.duration))
        cue = cue_at(t)
        self.panel.draw(canvas, cue, t, tele)

        if self.show_ui:
            fade = min(1.0, t / 0.55) * min(1.0, max(0.0, (self.duration - t) / 1.1))
            ui.draw_telemetry(
                canvas, t,
                stage=(stage.index, stage.total, stage.label),
                signature=self.handle,
                rotation=tele["rotation"],
                letters=tele["letters"],
                lights=tele["lights"],
                fps=self.fps,
                gain=0.9 * fade,
            )
            credit_gain = (smoothstep(LYRIC_START, LYRIC_START + 1.2, t)
                           * (1.0 - smoothstep(LYRIC_END - 0.9,
                                               LYRIC_END - 0.1, t)))
            if credit_gain > 0:
                ui.draw_credit(canvas, "SG 워너비 × 브라운아이드걸스 · Must Have Love",
                               y=1168, gain=credit_gain)
            if fade < 1.0:
                canvas = Image.blend(Image.new("RGB", canvas.size, (0, 0, 0)),
                                     canvas, fade)
        return canvas

    # ------------------------------------------------------------------
    def _draw_lyrics(self, art: FloatFrame, t: float) -> int:
        """One card at a time, cut to the bar grid of the song."""
        blocks = self.sheet.blocks
        if not blocks:
            return 0
        idx, t_local = card_at(t)
        block = blocks[min(idx, len(blocks) - 1)]
        r = act5_lyrics.draw_block(
            art, self.fine_grid, self.raster, block, t,
            t_local=t_local, dur=CARD, top=860, gain=1.0,
            fade_in=0.22, fade_out=0.35, line_step=BAR,
        )
        return r.get("letters", 0)

    # ------------------------------------------------------------------
    # output
    # ------------------------------------------------------------------
    def still(self, t: float, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.frame(t).save(path)
        return path

    def render(
        self,
        out: str | Path,
        *,
        audio: str | Path | None = None,
        mute: bool = False,
        progress: bool = True,
        start: float = 0.0,
        end: float | None = None,
        audio_start: float = 0.0,
    ) -> Path:
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        end = self.duration if end is None else end
        n_frames = max(1, int(round((end - start) * self.fps)))

        audio_path: Path | None = None
        if not mute:
            audio_path = Path(audio) if audio else out.with_suffix(".wav")
            if not audio_path.exists():
                if audio:
                    raise FileNotFoundError(audio_path)
                audio_synth.write_score(audio_path, duration=self.duration)

        cmd = [
            ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
            f"{self.width}x{self.height}", "-r", str(self.fps), "-i", "-",
        ]
        if audio_path is not None:
            offset = start + max(0.0, audio_start)
            cmd += ["-ss", f"{offset:.3f}", "-i", str(audio_path),
                    "-c:a", "aac", "-b:a", "192k", "-shortest"]
        else:
            cmd += ["-an"]
        cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE)
        t0 = time.time()
        try:
            for i in range(n_frames):
                t = start + i / self.fps
                img = self.frame(t)
                proc.stdin.write(img.tobytes())  # type: ignore[union-attr]
                if progress and (i % 30 == 0 or i == n_frames - 1):
                    done = (i + 1) / n_frames
                    elapsed = time.time() - t0
                    eta = elapsed / max(done, 1e-6) - elapsed
                    print(
                        f"\r  rendering {done*100:5.1f}%  frame {i+1}/{n_frames}"
                        f"  t={t:5.2f}s  elapsed {elapsed:5.0f}s  eta {eta:5.0f}s",
                        end="", flush=True,
                    )
            if progress:
                print()
        finally:
            if proc.stdin:
                proc.stdin.close()
            err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
            code = proc.wait()
            if code != 0:
                raise RuntimeError(f"ffmpeg failed ({code}):\n{err[-2000:]}")
        return out
