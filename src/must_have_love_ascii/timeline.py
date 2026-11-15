"""The clock: where each act sits, which badge is up, what the panel shows.

The picture is cut to the record, not to a grid of its own. The reel
covers 1:46 to 2:26 of Must Have Love, so video time t is song time
1:46 + t, and the lyric cards start on the LRC timestamps of the
lyric file (see lyrics/must_have_love.txt). The acts below are the
scenery: the presents open, the bells arrive, the tree takes over,
the presents turn in the middle break, and the last chorus is a
firework. Both the picture and the editor panel read from this one
table, so the line lit under the tree is the code of the act on
screen.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

from .code_panel import CodeCue

SRC = "src/must_have_love_ascii"

#: the record's 1:46 mark, the start of the 40 s the reel uses
AUDIO_START = 106.0

#: a bar of the song: 4/4 at 100 bpm, the same 2.4 s as 6/8 at 150
BPM = 100.0
BEAT = 60.0 / BPM
BAR = BEAT * 4.0


class Act(NamedTuple):
    key: str
    name: str
    start: float
    end: float


ACTS: tuple[Act, ...] = (
    Act("gifts", "Act 1 · 선물이 열리는 밤", 0.0, 6.6),
    Act("bells", "Act 2 · 황금 종과 별빛 폭죽", 6.6, 13.1),
    Act("lyrics", "Act 3 · 로얄 골드 트리", 13.1, 19.5),
    Act("tree", "Act 4 · 눈 내리는 트리", 19.5, 22.4),
    Act("parade", "Interlude · 선물 행진", 22.4, 32.8),
    Act("finale", "Finale · Ring the bells", 32.8, 40.0),
)

DURATION = ACTS[-1].end


class Stage(NamedTuple):
    index: int
    total: int
    label: str


#: the stage badge in the corner: five scenes, the last one the song
STAGES: tuple[tuple[float, float, Stage], ...] = (
    (0.0, 6.6, Stage(1, 5, "GIFT BOXES")),
    (6.6, 13.1, Stage(2, 5, "GOLDEN BELLS")),
    (13.1, 22.4, Stage(3, 5, "ROYAL GOLD")),
    (22.4, 32.8, Stage(4, 5, "SNOW SHOW")),
    (32.8, 40.0, Stage(5, 5, "MUST HAVE LOVE")),
)


def stage_at(t: float) -> Stage:
    for start, end, stage in STAGES:
        if start <= t < end:
            return stage
    return STAGES[-1][2]


#: Which (file, symbol) the bottom panel shows. `symbol` is resolved
#: with ast; `call` is the invocation printed after >>> in the header.
CUES: tuple[CodeCue, ...] = (
    CodeCue(f"{SRC}/scenes/gifts.py", "open_gifts", 0.0, 6.6,
            call="open_gifts(ribbon=True)"),
    CodeCue(f"{SRC}/scenes/bells.py", "swing_bells", 6.6, 13.1,
            call="swing_bells(swing=1.0)"),
    CodeCue(f"{SRC}/scenes/act5_lyrics.py", "draw_block", 13.1, 19.5,
            call='render_ascii_lyrics("Must Have Love")'),
    CodeCue(f"{SRC}/scenes/act4_tree.py", "draw_tree", 19.5, 22.4,
            call="royal_gold_bloom(gold=1.0)"),
    CodeCue(f"{SRC}/scenes/gifts.py", "parade_gifts", 22.4, 32.8,
            call="parade_gifts(spin=2.2)"),
    CodeCue(f"{SRC}/scenes/bells.py", "grand_finale", 32.8, 40.0,
            call='grand_finale("Ring the bells")'),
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


def song_clock(t: float) -> str:
    """The record position at video time t, written as 1:46.51."""
    total = AUDIO_START + t
    minutes = int(total // 60)
    seconds = total - minutes * 60
    return f"{minutes}:{seconds:05.2f}"
