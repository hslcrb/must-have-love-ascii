"""The frame machine: draws one 1080x1920 frame at time t, and streams the video out.

Per frame:
    1. background (sky / aurora)            — pixels, not characters
    2. characters                            — additive glyph layer, HDR
    3. bloom                                 — the halo that turns glyphs into light
    4. tone map + vignette                   — the only place highlights clip
    5. editor panel                          — real source code underneath
    6. overlays                              — handle, telemetry, clock, credit
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import audio_synth, fonts, palette, ui
from .code_panel import CodePanel, SourceIndex
from .ascii_lyrics import TextRaster
from .engine import FloatFrame, GlyphAtlas, Grid, clamp01, ease_out_cubic, fade_window, multi_bloom, smoothstep
from .scenes import act1_stars, act2_streaks, act3_scurve, act4_tree, act5_lyrics
from .scenes.sky import Sky, StarField
from .timeline import DURATION, cue_at, moment, stage_at

REPO_ROOT = Path(__file__).resolve().parents[2]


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
    raise RuntimeError("ffmpeg not found: install ffmpeg or `pip install imageio-ffmpeg`")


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
        lyric_font_size: int = 10,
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

        # --- character grids (coarse for the art, fine for the lyrics) -----
        self.atlas = GlyphAtlas(fonts.mono_font(font_size))
        self.grid = Grid.for_region(self.atlas, width, art_height)
        self.fine_atlas = GlyphAtlas(fonts.mono_font(lyric_font_size))
        self.fine_grid = Grid.for_region(self.fine_atlas, width, art_height)

        # --- content ------------------------------------------------------
        rng = np.random.default_rng(seed)
        self.sky = Sky(width, art_height, seed=seed)
        self.field = StarField(self.grid, rng, count=340)
        self.sparkles = act1_stars.build_sparkles()
        self.tree = act4_tree.build_tree(seed=seed)
        lyr = Path(lyrics_path) if lyrics_path else REPO_ROOT / "lyrics" / "must_have_love.txt"
        self.sheet = act5_lyrics.LyricSheet.load(lyr) if lyr.exists() else act5_lyrics.LyricSheet([])
        self.raster = TextRaster(self.fine_grid, str(fonts.display_font_path()), ramp=palette.RAMP_LYRIC)

        # --- UI -----------------------------------------------------------
        self.panel = CodePanel(
            SourceIndex(REPO_ROOT),
            fonts.mono_font(15),
            width=width,
            height=height - art_height,
            top=art_height,
            line_h=24,
            fps=fps,
        )

    # ------------------------------------------------------------------
    # one frame
    # ------------------------------------------------------------------
    def frame(self, t: float) -> Image.Image:
        m = moment(t)
        art = FloatFrame(self.width, self.art_height)
        tele = {"letters": 0, "lights": 0, "rotation": 0.0, "stage": ""}
        aurora = 0.0
        gold_bg = 0.0
        wheel = 0.0
        field_gain = 0.55

        if m.key == "stars":
            tele["letters"] += self.field.draw(art, self.grid, t, gain=field_gain)
            r = act1_stars.draw_act1(art, self.grid, self.sparkles, t)
            tele["letters"] += r["letters"]
            tele["lights"] = r["lights"]
            aurora, wheel = 0.0, 0.0

        elif m.key == "streaks":
            tele["letters"] += self.field.draw(art, self.grid, t, gain=field_gain * 0.85)
            r = act2_streaks.draw_act2(art, self.grid, self.sparkles, t)
            tele["letters"] += r["letters"]
            tele["lights"] = r["lights"]

        elif m.key == "scurve":
            tele["letters"] += self.field.draw(art, self.grid, t, gain=field_gain * 0.8)
            r = act3_scurve.draw_act3(art, self.grid, t)
            tele["letters"] += r["letters"]
            aurora = 0.12 * m.progress
            wheel = 0.08 * m.progress

        elif m.key == "tree":
            tele["letters"] += self.field.draw(art, self.grid, t, gain=field_gain * 0.7)
            grow = ease_out_cubic(clamp01(m.local / 4.2))
            gold_amt = smoothstep(2.6, 6.2, m.local)
            aurora = 0.55 * smoothstep(3.0, 7.2, m.local)
            gold_bg = 0.35 * smoothstep(2.2, 5.0, m.local)
            wheel = 0.30 + 0.05 * m.local
            # 흐려짐: a soft bloom pools around the tree before the gold settles
            soft = fade_window(m.local, 3.0, 9.5, fade=1.4) * 0.9
            act4_tree.soft_glow(art, t, soft)
            r = act4_tree.draw_tree(
                art, self.grid, self.tree, t,
                yaw=0.35 + m.local * 0.30,
                grow=grow,
                gold=gold_amt,
                center=(540.0, 1005.0),
                focal=1400.0,
                scale=0.95,
            )
            tele["letters"] += r["letters"] + act4_tree.light_rain(
                art, self.grid, t, top_row=58, count=240,
                gain=0.35 * smoothstep(3.0, 6.0, m.local),
            )
            tele["rotation"] = r["rotation"]
            tele["lights"] = int((self.tree.kind > 0).sum())

        elif m.key == "lyrics":
            aurora = 0.55
            gold_bg = 0.34
            wheel = 0.55
            tele["letters"] += self.field.draw(art, self.grid, t, gain=0.35)
            r = act4_tree.draw_tree(
                art, self.grid, self.tree, t,
                yaw=0.35 + (t - 11.0) * 0.16,
                grow=1.0,
                gold=0.8,
                gain=0.42,
                center=(540.0, 600.0),
                focal=1400.0,
                scale=0.52,
            )
            tele["rotation"] = r["rotation"]
            tele["lights"] = int((self.tree.kind > 0).sum())
            tele["letters"] += act4_tree.light_rain(art, self.grid, t, top_row=34, count=140, gain=0.22)
            tele["letters"] += self._draw_lyrics(art, m.local)

        else:  # outro
            aurora = 0.92
            gold_bg = 0.45
            wheel = 0.62
            tele["letters"] += self.field.draw(art, self.grid, t, gain=0.4)
            r = act4_tree.draw_tree(
                art, self.grid, self.tree, t,
                yaw=0.35 + (t - 11.0) * 0.16,
                grow=1.0,
                gold=0.9,
                gain=0.62,
                center=(540.0, 480.0),
                focal=1400.0,
                scale=0.42,
            )
            tele["letters"] += r["letters"]
            tele["rotation"] = r["rotation"]
            tele["lights"] = int((self.tree.kind > 0).sum())
            title_gain = smoothstep(0.0, 1.4, m.local)
            res = act5_lyrics.draw_title(
                art, self.fine_grid, self.raster, "MUST HAVE LOVE",
                t, gain=2.0 * title_gain, center_y=760, size=132,
            )
            tele["letters"] += res["letters"]

        # --- light -------------------------------------------------------
        bg = self.sky.background(t, aurora=aurora, gold=gold_bg, wheel_pos=wheel)
        glow = multi_bloom(art.buf) * (0.60 * self.bloom_scale)
        hdr = bg + art.buf + glow * 0.95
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
            credit_gain = smoothstep(18.5, 20.5, t) * (1.0 - smoothstep(36.0, 37.0, t))
            if credit_gain > 0:
                ui.draw_credit(canvas, "SG 워너비 × 브라운아이드걸스 · Must Have Love", y=1150, gain=credit_gain)
            if fade < 1.0:
                canvas = Image.blend(Image.new("RGB", canvas.size, (0, 0, 0)), canvas, fade)
        return canvas

    # ------------------------------------------------------------------
    def _draw_lyrics(self, art: FloatFrame, local: float) -> int:
        """One lyric card at a time, from 19 s to the outro."""
        blocks = self.sheet.blocks
        if not blocks:
            return 0
        start, end = 19.0, 36.6
        span = (end - start) / len(blocks)
        idx = min(len(blocks) - 1, int(local / span))
        t_local = local - idx * span
        block = blocks[idx]
        r = act5_lyrics.draw_block(
            art, self.fine_grid, self.raster, block, 19.0 + local,
            t_local=t_local, dur=span, top=700, gain=1.0,
            fade_in=0.85, fade_out=0.55,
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
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.width}x{self.height}",
            "-r", str(self.fps), "-i", "-",
        ]
        if audio_path is not None:
            cmd += ["-ss", f"{start:.3f}", "-i", str(audio_path),
                    "-c:a", "aac", "-b:a", "192k", "-shortest"]
        else:
            cmd += ["-an"]
        cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", str(out)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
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
                        f"\r  rendering {done*100:5.1f}%  frame {i+1}/{n_frames}  "
                        f"t={t:5.2f}s  elapsed {elapsed:5.0f}s  eta {eta:5.0f}s",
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
