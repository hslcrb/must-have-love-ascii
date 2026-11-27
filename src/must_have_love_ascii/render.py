"""The frame machine: draws one 1080x1920 frame at time t, and streams video.

The picture is one continuous holiday scene rather than four separate
acts: the tree grows out of the dark while the presents open, the
bells arrive, and the whole thing keeps turning while the lyric cards
land on the LRC timestamps of the record. What changes between acts
is how much of each prop is up and how bright the sky is.

Per frame:
    1. background colour field (sampled into ASCII cells)
    2. projected glyphs and ASCII-rasterised shapes (additive HDR)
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
from .engine.image import SKY_ASCII, glyph_field
from .engine import (FloatFrame, GlyphAtlas, Grid, clamp01,
                     ease_out_cubic, multi_bloom, smoothstep)
from .scenes import act4_tree, act5_lyrics, bells, gifts
from .scenes.sky import Sky, StarField
from .timeline import (DURATION, cue_at, moment, song_clock,
                       stage_at)

REPO_ROOT = fonts.REPO_ROOT

#: where the tree stands, and how big it is drawn
TREE_CY = 640.0
TREE_SCALE = 0.470
#: where the presents stand
FLOOR = gifts.FLOOR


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
        display_face: str | Path | None = None,
        handle: str = "@the_yunseul.kr · Rheehose",
        show_ui: bool = True,
        bloom_scale: float = 1.0,
        exposure: float = 1.16,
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

        # character grids: coarse for the art, fine for lyrics and the
        # star
        self.atlas = GlyphAtlas(fonts.mono_font(font_size))
        self.grid = Grid.for_region(self.atlas, width, art_height)
        self.fine_atlas = GlyphAtlas(fonts.mono_font(lyric_font_size))
        self.fine_grid = Grid.for_region(self.fine_atlas, width,
                                        art_height)

        rng = np.random.default_rng(seed)
        self.sky = Sky(width, art_height, seed=seed)
        self.field = StarField(self.grid, rng, count=620, bright=90)
        self.tree = act4_tree.build_tree(seed=seed)
        self.gifts = gifts.build_gifts(seed=seed)
        self.bells = bells.build_bells()
        self.snow = bells.Snow(seed=5, count=280)
        lyr = Path(lyrics_path) if lyrics_path else (
            REPO_ROOT / "lyrics" / "must_have_love.txt")
        self.sheet = (act5_lyrics.LyricSheet.load(lyr) if lyr.exists()
                      else act5_lyrics.LyricSheet([]))
        self.display_face = fonts.display_font_path(display_face)
        self.credit_face = fonts.display_font(16, self.display_face) if show_ui else None
        self.raster = TextRaster(self.fine_grid,
                                 str(self.display_face),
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
        key = m.key
        art = FloatFrame(self.width, self.art_height, glyph_grid=self.fine_grid)
        tele = {"letters": 0, "lights": 0, "rotation": 0.0, "stage": ""}
        aurora = 0.30
        gold_bg = 0.30
        wheel = 0.30
        bokeh = 0.60
        snow_gain = 0.75
        bursts = 0.0
        zoom = 0.0
        gift_gain = 0.95

        # the tree grows out of the dark in the first bars and then
        # stays; the presents open while it does
        grow = ease_out_cubic(clamp01(t / 3.4))
        gold = 0.55 * smoothstep(0.4, 4.2, t)
        tree_scale = TREE_SCALE
        tree_cy = TREE_CY

        if key == "gifts":
            aurora = 0.12 + 0.10 * m.progress
            gold_bg = 0.20 + 0.20 * m.progress
            bokeh = 0.45
            snow_gain = 0.55 + 0.25 * m.progress

        elif key == "bells":
            aurora = 0.42
            gold_bg = 0.55
            bokeh = 0.75
            snow_gain = 0.85
            bursts = 1.0
            wheel = 0.44

        elif key == "lyrics":
            aurora = 0.62
            gold_bg = 0.62
            bokeh = 0.90
            snow_gain = 0.85
            bursts = 1.0
            wheel = 0.55

        elif key == "tree":
            aurora = 0.70
            gold_bg = 0.70
            bokeh = 1.0
            snow_gain = 0.95
            bursts = 1.0
            wheel = 0.62
            tree_scale = TREE_SCALE * 1.06
            tree_cy = TREE_CY - 8.0

        elif key == "parade":
            # the break: the camera pushes in while the presents turn
            # and the title comes up in the space the lyrics left
            zoom = (smoothstep(22.6, 25.4, t)
                    * (1.0 - smoothstep(30.6, 32.5, t)))
            aurora = 0.80
            gold_bg = 0.80
            bokeh = 1.15
            snow_gain = 1.0
            bursts = 1.0
            wheel = 0.72 + 0.10 * zoom
            tree_scale = TREE_SCALE * (1.0 + 0.05 * zoom)
            tree_cy = TREE_CY - 10.0 * zoom
            gift_gain = 1.0

        else:  # finale
            aurora = 1.0
            gold_bg = 0.85
            bokeh = 1.20
            snow_gain = 1.0
            bursts = 1.2
            wheel = 0.86
            tree_scale = TREE_SCALE * 1.02

        if t > 4.2:
            gold = 0.55 + 0.42 * smoothstep(4.2, 12.0, t)

        # 1. sky stars, then the falling snow
        tele["letters"] += self.field.draw(art, self.grid, t, gain=0.45)
        tele["letters"] += self.snow.draw(art, self.grid, t,
                                          gain=snow_gain)

        # 2. fireworks behind the tree
        if bursts > 0.0:
            tele["letters"] += bells.fireworks(
                art, self.grid, t, gain=bursts, scale=zoom * 0.3 + 1.0)
        # 3. the hanging bells
        bells_gain = 1.0 if key != "gifts" else 0.55
        tele["letters"] += bells.swing_bells(
            art, self.grid, self.bells, t, bells_gain)["letters"]
        tele["lights"] += len(self.bells)

        # 4. the tree itself
        act4_tree.soft_glow(art, t,
                            0.16 + 0.16 * smoothstep(0.0, 4.0, t),
                            center=(540.0, tree_cy - 120.0))
        act4_tree.ground_light(art, t, 0.75,
                               center=(540.0, FLOOR + 10.0))
        r = act4_tree.draw_tree(
            art, self.grid, self.tree, t,
            yaw=0.30 + t * 0.16,
            grow=grow,
            gold=gold,
            gain=0.95,
            center=(540.0, tree_cy),
            focal=1500.0,
            scale=tree_scale,
            topper_grid=self.fine_grid,
        )
        tele["letters"] += r["letters"]
        tele["rotation"] = r["rotation"]
        tele["lights"] += int((self.tree.kind > 0).sum())
        tele["letters"] += act4_tree.light_rain(
            art, self.grid, t, top_row=26, count=190,
            gain=0.10 + 0.10 * smoothstep(1.0, 6.0, t))

        # 5. the presents, the canes and the orbiting light
        if key == "gifts":
            tele["letters"] += gifts.open_gifts(
                art, self.grid, self.gifts, t, gift_gain)["letters"]
        elif key == "parade":
            tele["letters"] += gifts.parade_gifts(
                art, self.grid, self.gifts, t, gift_gain,
                zoom=zoom)["letters"]
        else:
            tele["letters"] += gifts.parade_gifts(
                art, self.grid, self.gifts, t, gift_gain * 0.9,
                zoom=0.0)["letters"]
        if t > 6.2:
            tele["letters"] += gifts.candy_row(art, self.grid, t, 0.95)
        if t > 12.0:
            tele["letters"] += bells.orbit_trails(
                art, self.grid, t, 0.55 + 0.35 * zoom,
                center=(540.0, tree_cy - 120.0),
                rx=300.0 + 40.0 * zoom, ry=90.0)

        # 6. the finale's own fireworks, pillars and sparks
        if key == "finale":
            tele["letters"] += bells.grand_finale(art, self.grid, t, 1.0)

        # 7. the lyrics on the record's own clock, and the title that
        # holds the break between the chorus and the last couplet
        tele["letters"] += self._draw_lyrics(art, t)
        title = (smoothstep(22.9, 24.1, t)
                 * (1.0 - smoothstep(30.8, 31.9, t)))
        if title > 0.0:
            res = act5_lyrics.draw_title(
                art, self.fine_grid, self.raster,
                ["MUST HAVE", "LOVE"], t, gain=title,
                center_y=1000, top_size=128, effect="sparkle")
            tele["letters"] += res["letters"]

        # light: background, characters, halo, tone map
        bg = self.sky.background(t, aurora=aurora, gold=gold_bg,
                                 wheel_pos=wheel, bokeh=bokeh)
        tele["letters"] += art.resolve_shapes()
        sky_glyphs, sky_count = glyph_field(
            bg, self.grid, SKY_ASCII, ceiling=0.12, threshold=0.006,
            opacity=0.63, edge_weight=0.0, sparse=True,
        )
        tele["letters"] += sky_count
        light = art.buf + sky_glyphs
        glow = multi_bloom(light) * (0.52 * self.bloom_scale)
        hdr = np.asarray(palette.SKY_TOP, dtype=np.float32) * 0.70 + light + glow
        hdr *= self.sky.vignette
        tone = np.clip(1.0 - np.exp(-hdr * self.exposure), 0.0,
                       1.0) ** 1.02
        art_img = Image.fromarray((tone * 255.0 + 0.5).astype(np.uint8),
                                  "RGB")

        canvas = Image.new("RGB", (self.width, self.height), (9, 10, 13))
        canvas.paste(art_img, (0, 0))

        stage = stage_at(t)
        tele["stage"] = f"{stage.index}/{stage.total} {stage.label}"
        tele["solve"] = (tele["rotation"] * 1.7) % 360.0
        tele["built"] = 100.0 * clamp01(t / max(0.1, self.duration))
        cue = cue_at(t)
        self.panel.draw(canvas, cue, t, tele)

        if self.show_ui:
            fade = min(1.0, t / 0.34) * min(
                1.0, max(0.0, (self.duration - t) / 1.10))
            ui.draw_telemetry(
                canvas, t,
                stage=(stage.index, stage.total, stage.label),
                signature=self.handle,
                rotation=tele["rotation"],
                letters=tele["letters"],
                lights=tele["lights"],
                fps=self.fps,
                gain=0.9 * fade,
                clock=song_clock(t),
            )
            credit_gain = (smoothstep(0.8, 2.0, t)
                           * (1.0 - smoothstep(self.duration - 1.2,
                                               self.duration - 0.4, t)))
            if credit_gain > 0:
                ui.draw_credit(
                    canvas,
                    "SG 워너비 × 브라운아이드걸스 · Must Have Love",
                    y=1188, gain=credit_gain, size=16,
                    font_face=self.credit_face)
            if fade < 1.0:
                canvas = Image.blend(
                    Image.new("RGB", canvas.size, (0, 0, 0)), canvas,
                    fade)
        return canvas

    # ------------------------------------------------------------------
    def _draw_lyrics(self, art: FloatFrame, t: float) -> int:
        """One card at a time, cut to the record's own timestamps."""
        if not self.sheet.blocks:
            return 0
        idx, t_local, dur = self.sheet.at(t)
        if idx < 0:
            return 0
        block = self.sheet.blocks[idx]
        line_step = min(1.9, 0.42 * dur)
        r = act5_lyrics.draw_block(
            art, self.fine_grid, self.raster, block, t,
            t_local=t_local, dur=dur, top=990, gain=1.0,
            fade_in=0.22, fade_out=min(0.35, 0.22 * dur),
            line_step=line_step, line_gap=10,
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
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(out)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.PIPE)
        t0 = time.time()
        try:
            for i in range(n_frames):
                t = start + i / self.fps
                img = self.frame(t)
                proc.stdin.write(img.tobytes())  # type: ignore
                if progress and (i % 30 == 0 or i == n_frames - 1):
                    done = (i + 1) / n_frames
                    elapsed = time.time() - t0
                    eta = elapsed / max(done, 1e-6) - elapsed
                    print(
                        f"\r  rendering {done*100:5.1f}%  "
                        f"frame {i+1}/{n_frames}  t={t:5.2f}s  "
                        f"elapsed {elapsed:5.0f}s  eta {eta:5.0f}s",
                        end="", flush=True,
                    )
            if progress:
                print()
        finally:
            if proc.stdin:
                proc.stdin.close()
            err = (proc.stderr.read().decode("utf-8", "replace")
                   if proc.stderr else "")
            code = proc.wait()
            if code != 0:
                raise RuntimeError(
                    f"ffmpeg failed ({code}):\n{err[-2000:]}")
        return out
