"""The clock: where each act sits, which badge is up, and what the panel shows.

The lyric cards are cut to the music. The song is a 6/8 winter pop number at
about 150 eighth notes a minute, so one bar is 2.4 s; the reel covers the
recommended 40 s of the record (1:46 to 2:26), and the picture starts on a
downbeat. Every card therefore starts on a bar line, every line of a card
starts on the next bar line, and the tree peaks in the bar before the first
card so the chorus lands on a cut instead of a fade.

Both the picture and the editor panel read from this one table, so the line
highlighted under the tree is always the code of the act on screen.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

from .code_panel import CodeCue

SRC = "src/must_have_love_ascii"

#: the pulse the whole piece is cut to: 4/4 at 100 bpm is one bar of 2.4 s,
#: the same bar a 6/8 measure at 150 eighth notes a minute takes
BPM = 100.0
BEAT = 60.0 / BPM            # 0.60 s
BAR = BEAT * 4.0             # 2.40 s

#: the lyrics: eight lines, two to a card, one line per bar
LYRIC_START = BAR * 7.0      # 16.8 s
LINES_PER_CARD = 2
LYRIC_CARDS = 4
CARD = BAR * LINES_PER_CARD  # 4.80 s
LYRIC_END = LYRIC_START + CARD * LYRIC_CARDS   # 36.0 s
OUTRO_START = LYRIC_END
LYRIC_LINES = tuple(LYRIC_START + i * BAR
                    for i in range(LYRIC_CARDS * LINES_PER_CARD))


class Act(NamedTuple):
    key: str
    name: str
    start: float
    end: float


ACTS: tuple[Act, ...] = (
    Act("stars", "Act 1 · 별 반짝임", 0.0, 3.0),
    Act("streaks", "Act 2 · 빛줄기 하강", 3.0, 6.0),
    Act("scurve", "Act 3 · easeInOut S-커브", 6.0, 11.0),
    Act("tree", "Act 4 · 아스키 트리 · 로얄 골드라이트", 11.0, LYRIC_START),
    Act("lyrics", "Act 5 · 조선굴림체 가사 아스키아트", LYRIC_START,
        LYRIC_END),
    Act("outro", "Outro · 형형색색", OUTRO_START, 40.0),
)

DURATION = ACTS[-1].end


class Stage(NamedTuple):
    index: int
    total: int
    label: str


#: the four stage badges of the reference (1/4 STARS ... 4/4 MUST HAVE LOVE)
STAGES: tuple[tuple[float, float, Stage], ...] = (
    (0.0, 6.0, Stage(1, 4, "STARS")),
    (6.0, 11.0, Stage(2, 4, "EASE-IN-OUT")),
    (11.0, LYRIC_START, Stage(3, 4, "ROYAL GOLD")),
    (LYRIC_START, 40.0, Stage(4, 4, "MUST HAVE LOVE")),
)


def stage_at(t: float) -> Stage:
    for start, end, stage in STAGES:
        if start <= t < end:
            return stage
    return STAGES[-1][2]


#: Which (file, symbol) the bottom panel shows. `symbol` is resolved with
#: ast; `call` is the invocation printed after >>> in the panel header.
CUES: tuple[CodeCue, ...] = (
    CodeCue(f"{SRC}/scenes/act1_stars.py", "draw_act1", 0.0, 3.0,
            call="star_twinkle()"),
    CodeCue(f"{SRC}/scenes/act2_streaks.py", "draw_act2", 3.0, 6.0,
            call="star_fall(gravity=True)"),
    CodeCue(f"{SRC}/scenes/act3_scurve.py", "draw_act3", 6.0, 11.0,
            call="ease_inout_ribbon(ease=easeInOutCubic)"),
    CodeCue(f"{SRC}/scenes/act4_tree.py", "draw_tree", 11.0, LYRIC_START,
            call="royal_gold_bloom(gold=1.0)"),
    CodeCue(f"{SRC}/scenes/act5_lyrics.py", "draw_block", LYRIC_START,
            LYRIC_END, call='render_ascii_lyrics("Must Have Love")'),
    CodeCue("must_have_love.py", "sequence", OUTRO_START, 40.0,
            call='compose("Must Have Love")'),
)


@dataclass
class Moment:
    t: float
    act: Act
    local: float          # seconds into the act
    progress: float       # 0..1 through the act

    @property
    def key(self) -> str:
        return self.act.key


def moment(t: float) -> Moment:
    for act in ACTS:
        if act.start <= t < act.end:
            span = act.end - act.start
            local = t - act.start
            return Moment(t, act, local, local / span if span else 0.0)
    last = ACTS[-1]
    return Moment(t, last, t - last.start, 1.0)


def cue_at(t: float) -> CodeCue:
    for cue in CUES:
        if cue.start <= t < cue.end:
            return cue
    return CUES[-1]


def beat_phase(t: float) -> float:
    """0 on a beat, rising to 1 just before the next one."""
    return (t % BEAT) / BEAT


def bar_phase(t: float) -> float:
    """0 on a bar line, rising to 1 just before the next bar."""
    return (t % BAR) / BAR


def card_at(t: float) -> tuple[int, float]:
    """Index of the lyric card on screen and seconds into that card."""
    local = max(0.0, t - LYRIC_START)
    idx = min(LYRIC_CARDS - 1, int(local / CARD))
    return idx, local - idx * CARD
