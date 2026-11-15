"""The clock: where each act sits, which stage badge is up, and what the panel shows.

Both the picture and the editor panel read from this one table, so the line
highlighted under the tree is always the code of the act on screen.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

from .code_panel import CodeCue

SRC = "src/must_have_love_ascii"


class Act(NamedTuple):
    key: str
    name: str
    start: float
    end: float


ACTS: tuple[Act, ...] = (
    Act("stars", "Act 1 · 별 반짝임", 0.0, 3.0),
    Act("streaks", "Act 2 · 빛줄기 하강", 3.0, 6.0),
    Act("scurve", "Act 3 · easeInOut S-커브", 6.0, 11.0),
    Act("tree", "Act 4 · 아스키 트리 · 로얄 골드라이트", 11.0, 19.0),
    Act("lyrics", "Act 5 · 조선굴림체 가사 아스키아트", 19.0, 37.0),
    Act("outro", "Outro · 형형색색", 37.0, 40.0),
)

DURATION = ACTS[-1].end


class Stage(NamedTuple):
    index: int
    total: int
    label: str


#: the four stage badges of the fourth reference (1/4 STARS … 4/4 MUST HAVE LOVE)
STAGES: tuple[tuple[float, float, Stage], ...] = (
    (0.0, 6.0, Stage(1, 4, "STARS")),
    (6.0, 11.0, Stage(2, 4, "EASE-IN-OUT")),
    (11.0, 19.0, Stage(3, 4, "ROYAL GOLD")),
    (19.0, 40.0, Stage(4, 4, "MUST HAVE LOVE")),
)


def stage_at(t: float) -> Stage:
    for start, end, stage in STAGES:
        if start <= t < end:
            return stage
    return STAGES[-1][2]


#: Which (file, symbol) the bottom panel shows. `symbol` is resolved with ast;
#: `call` is the invocation printed after >>> in the panel header.
CUES: tuple[CodeCue, ...] = (
    CodeCue(f"{SRC}/scenes/act1_stars.py", "draw_act1", 0.0, 3.0,
            call="star_twinkle()"),
    CodeCue(f"{SRC}/scenes/act2_streaks.py", "draw_act2", 3.0, 6.0,
            call="star_fall(gravity=True)"),
    CodeCue(f"{SRC}/scenes/act3_scurve.py", "draw_act3", 6.0, 11.0,
            call="ease_inout_ribbon(ease=easeInOutCubic)"),
    CodeCue(f"{SRC}/scenes/act4_tree.py", "draw_tree", 11.0, 19.0,
            call="royal_gold_bloom(gold=1.0)"),
    CodeCue(f"{SRC}/scenes/act5_lyrics.py", "draw_block", 19.0, 37.0,
            call='render_ascii_lyrics("Must Have Love")'),
    CodeCue("must_have_love.py", "sequence", 37.0, 40.0,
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
            return Moment(t, act, t - act.start, (t - act.start) / span if span else 0.0)
    last = ACTS[-1]
    return Moment(t, last, t - last.start, 1.0)


def cue_at(t: float) -> CodeCue:
    for cue in CUES:
        if cue.start <= t < cue.end:
            return cue
    return CUES[-1]
