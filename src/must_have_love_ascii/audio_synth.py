"""The score: a winter-bell piece synthesised from scratch, no recordings.

Nothing copyrighted is shipped with this repository. What you hear by default is
composed here, FM bells (the 종소리 of the sketch), a warm pad, a soft bass and
sleigh-bell noise over a I-V-vi-IV Christmas progression, arranged to follow the
five acts. To hear the actual song instead, pass it in:

    python3 main.py --audio ~/Music/MustHaveLove.mp3
"""
from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np

SR = 44100

#: note name → frequency (equal temperament, A4 = 440)
_NOTES = {
    "C2": 65.41, "D2": 73.42, "E2": 82.41, "F2": 87.31, "G2": 98.00, "A2": 110.00, "B2": 123.47,
    "C3": 130.81, "D3": 146.83, "E3": 164.81, "F3": 174.61, "G3": 196.00, "A3": 220.00, "B3": 246.94,
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00, "A4": 440.00, "B4": 493.88,
    "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99, "A5": 880.00, "B5": 987.77,
    "C6": 1046.50, "D6": 1174.66, "E6": 1318.51, "G6": 1567.98, "A6": 1760.00,
}


def n(name: str) -> float:
    return _NOTES[name]


#: bar-by-bar: (bass, [chord tones]) , I - V/V - vi - IV, the carol loop
PROGRESSION = (
    ("C2", ["C4", "E4", "G4"]),
    ("B2", ["B3", "D4", "G4"]),
    ("A2", ["A3", "C4", "E4"]),
    ("F2", ["F3", "A3", "C4"]),
)


def _adsr(n_samples: int, attack: float, decay: float, sustain: float = 0.0, sr: int = SR) -> np.ndarray:
    a = max(1, int(attack * sr))
    d = max(1, int(decay * sr))
    env = np.zeros(n_samples, dtype=np.float32)
    a = min(a, n_samples)
    env[:a] = np.linspace(0.0, 1.0, a, dtype=np.float32) ** 0.6
    if a < n_samples:
        tail = min(d, n_samples - a)
        env[a:a + tail] = sustain + (1.0 - sustain) * np.exp(-np.linspace(0, 6.0, tail, dtype=np.float32))
    return env


def fm_bell(freq: float, dur: float, sr: int = SR, *, index: float = 2.4, decay: float = 1.0) -> np.ndarray:
    """A struck bell: sine carrier with a decaying modulator a fifth above."""
    count = int(dur * sr)
    t = np.arange(count, dtype=np.float32) / sr
    mod_env = np.exp(-t * (3.2 / decay))
    mod = np.sin(2 * math.pi * freq * 2.01 * t) * index * mod_env
    body = np.sin(2 * math.pi * freq * t + mod)
    body += 0.28 * np.sin(2 * math.pi * freq * 3.0 * t) * np.exp(-t * (7.0 / decay))
    env = np.exp(-t * (2.4 / decay)).astype(np.float32)
    return (body * env).astype(np.float32)


def pad_chord(freqs: list[float], dur: float, sr: int = SR) -> np.ndarray:
    count = int(dur * sr)
    t = np.arange(count, dtype=np.float32) / sr
    out = np.zeros(count, dtype=np.float32)
    for f in freqs:
        for det in (0.998, 1.0, 1.003):
            out += np.sin(2 * math.pi * f * det * t + np.random.default_rng(int(f)).random() * 6.28).astype(np.float32)
    out /= max(1, len(freqs) * 3)
    env = _adsr(count, attack=0.55, decay=dur * 0.9, sustain=0.0)
    # a gentle low-pass keeps the pad behind the bells
    kernel = np.ones(64, dtype=np.float32) / 64.0
    out = np.convolve(out, kernel, mode="same")
    return (out * env).astype(np.float32)


def bass_note(freq: float, dur: float, sr: int = SR) -> np.ndarray:
    count = int(dur * sr)
    t = np.arange(count, dtype=np.float32) / sr
    body = np.sin(2 * math.pi * freq * t) + 0.25 * np.sin(2 * math.pi * freq * 2 * t)
    env = _adsr(count, attack=0.02, decay=dur * 0.75, sustain=0.15)
    return (body * env).astype(np.float32)


def sleigh(dur: float, sr: int = SR, rng: np.random.Generator | None = None) -> np.ndarray:
    rng = rng or np.random.default_rng(0)
    count = int(dur * sr)
    noise = rng.normal(0, 1, count).astype(np.float32)
    # cheap high-pass: difference of neighbours
    noise[1:] = noise[1:] - 0.92 * noise[:-1]
    env = np.exp(-np.linspace(0, 9.0, count, dtype=np.float32))
    return (noise * env * 0.35).astype(np.float32)


def kick(dur: float = 0.28, sr: int = SR) -> np.ndarray:
    count = int(dur * sr)
    t = np.arange(count, dtype=np.float32) / sr
    f = 55.0 * np.exp(-t * 22.0) + 38.0
    body = np.sin(2 * math.pi * np.cumsum(f) / sr)
    return (body * np.exp(-t * 14.0)).astype(np.float32)


class Score:
    """Additive mixdown buffer with placement helpers."""

    def __init__(self, duration: float, sr: int = SR):
        self.sr = sr
        self.n = int(duration * sr)
        self.buf = np.zeros((self.n, 2), dtype=np.float32)

    def add(self, mono: np.ndarray, at: float, gain: float = 1.0, pan: float = 0.0) -> None:
        i = int(at * self.sr)
        if i >= self.n:
            return
        seg = mono[: max(0, self.n - i)]
        l = math.sqrt(0.5 * (1.0 - pan))
        r = math.sqrt(0.5 * (1.0 + pan))
        self.buf[i:i + len(seg), 0] += seg * gain * l
        self.buf[i:i + len(seg), 1] += seg * gain * r

    def finish(self, fade_in: float = 0.8, fade_out: float = 2.2, peak: float = 0.86) -> np.ndarray:
        out = self.buf.copy()
        # soft saturation then normalise
        out = np.tanh(out * 1.15) * 0.92
        fi = int(fade_in * self.sr)
        fo = int(fade_out * self.sr)
        if fi > 0:
            out[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None] ** 0.7
        if fo > 0 and fo < len(out):
            out[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None] ** 1.3
        m = float(np.max(np.abs(out))) or 1.0
        out *= peak / m
        return out.astype(np.float32)


def compose(duration: float = 40.0, bpm: float = 100.0,
            seed: int = 5) -> np.ndarray:
    """Build the whole score for ``duration`` seconds, cut to the same bars.

    The picture cuts on 2.4 s bars (a 6/8 measure of the song at 150
    eighth notes a minute), so the score uses 4/4 at 100 bpm: identical
    bar length, and every lyric line gets a bell when it lands.
    """
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    bar = beat * 4
    sc = Score(duration)

    n_bars = int(math.ceil(duration / bar)) + 1
    for b in range(n_bars):
        t_bar = b * bar
        bass_name, chord_names = PROGRESSION[b % len(PROGRESSION)]
        chord = [n(x) for x in chord_names]

        intro = t_bar < 6.6
        build = 6.6 <= t_bar < 13.1
        full = 13.1 <= t_bar < 32.8
        outro = t_bar >= 32.8

        # --- pad -------------------------------------------------------
        pad_gain = 0.0
        if build:
            pad_gain = 0.10 + 0.20 * ((t_bar - 6.0) / 5.0)
        elif full:
            pad_gain = 0.30
        elif outro:
            pad_gain = 0.26
        if pad_gain:
            sc.add(pad_chord(chord + [chord[0] * 2], bar * 1.05), t_bar, gain=pad_gain)

        # --- bass ------------------------------------------------------
        if full or outro:
            sc.add(bass_note(n(bass_name), beat * 1.6), t_bar, gain=0.5)
            sc.add(bass_note(n(bass_name), beat * 1.2), t_bar + beat * 2, gain=0.38)

        # --- bell arpeggio --------------------------------------------
        ring = [chord[0] * 2, chord[1] * 2, chord[2] * 2, chord[0] * 4]
        if intro:
            pattern = [(0, 0), (2, 2)]  # sparse, slow
            step = beat * 2
            for k, (slot, idx) in enumerate(pattern):
                sc.add(fm_bell(ring[idx], 2.4, decay=1.5), t_bar + slot * beat, gain=0.24, pan=-0.15)
        elif build:
            step = beat * 0.5
            order = [0, 1, 2, 3, 2, 1, 0, 1]
            for k, idx in enumerate(order):
                g = 0.16 + 0.16 * ((t_bar - 6.0) / 5.0)
                sc.add(fm_bell(ring[idx], 1.6, decay=0.9), t_bar + k * step, gain=g, pan=(-0.3 if k % 2 else 0.3))
        elif full:
            order = [0, 1, 2, 3, 2, 1, 3, 2]
            for k, idx in enumerate(order):
                accent = 1.0 if k % 4 == 0 else 0.72
                sc.add(fm_bell(ring[idx], 1.5, decay=0.85), t_bar + k * beat * 0.5, gain=0.20 * accent,
                       pan=(-0.35 if k % 2 else 0.35))
            # a simple upper counter-line over the loop
            line = [("E5", 0, 2), ("G5", 2, 1), ("C6", 3, 1)]
            for name, slot, length in line:
                sc.add(fm_bell(n(name), 1.8, decay=1.0), t_bar + slot * beat, gain=0.10, pan=0.1)

        if outro:
            pass  # the tail is handled below

        # --- sleigh bells & pulse -------------------------------------
        if full:
            for k in range(8):
                sc.add(sleigh(0.16, rng=rng), t_bar + k * beat * 0.5, gain=0.12 if k % 2 else 0.18, pan=0.4)
        if 13.1 <= t_bar < 36.0 and b % 2 == 0:
            sc.add(kick(), t_bar, gain=0.42)
            sc.add(kick(), t_bar + beat * 2, gain=0.32)

    # --- lyric accents: a bell on every line the lyric file places ----
    from .scenes.act5_lyrics import LyricSheet
    path = Path(__file__).resolve().parents[2] / "lyrics"
    sheet = (LyricSheet.load(path / "must_have_love.txt")
             if (path / "must_have_love.txt").exists() else None)
    for block in (sheet.blocks if sheet else []):
        start = max(0.05, block.start)
        step = min(1.9, 0.42 * block.hold)
        for j in range(len(block.lines)):
            at = start + j * step
            if at >= duration:
                continue
            first = j == 0
            name = "G5" if first else "C6"
            sc.add(fm_bell(n(name), 1.4, decay=0.8), at,
                   gain=0.22 if first else 0.12,
                   pan=-0.15 if first else 0.2)
            sc.add(sleigh(0.14, rng=rng), at, gain=0.10, pan=0.35)

    # --- outro flourish: a last bell chord and a rising arpeggio ------
    t_end = max(0.0, duration - 2.6)
    for i, name in enumerate(("C5", "E5", "G5", "C6")):
        sc.add(fm_bell(n(name), 2.6, decay=1.6), t_end + i * 0.16, gain=0.18, pan=-0.2 + 0.13 * i)
    sc.add(pad_chord([n("C3"), n("G3"), n("C4"), n("E4")], 3.0), t_end, gain=0.22)

    return sc.finish()


def write_wav(path: str | Path, samples: np.ndarray, sr: int = SR) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.clip(samples, -1.0, 1.0)
    pcm = (pcm * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(pcm.shape[1] if pcm.ndim > 1 else 1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return path


def write_score(path: str | Path, duration: float = 40.0) -> Path:
    return write_wav(path, compose(duration), SR)


if __name__ == "__main__":  # pragma: no cover
    import sys

    out = sys.argv[1] if len(sys.argv) > 1 else "output/score.wav"
    dur = float(sys.argv[2]) if len(sys.argv) > 2 else 40.0
    print(write_score(out, dur))
