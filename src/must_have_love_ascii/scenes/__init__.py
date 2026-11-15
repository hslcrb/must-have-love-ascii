"""The scenes of the short.

1. gifts        0-6.6 s   the presents rise and their lids open
2. bells        6.6-13.1  the golden bells, the snow and the fireworks
3. act4_tree    all 40 s  the 3D tree, its bulbs and its topper
4. act5_lyrics  on the LRC timestamps   the lyrics as ASCII art
5. sky          behind everything       night, aurora, bokeh orbs

The presents, the canes and the bells keep turning after Act 1: what
changes between the five stages of the badge is how much of each prop
is up and how bright the sky is (see timeline.py).
"""
from . import act4_tree, act5_lyrics, bells, gifts
from .sky import Sky, StarField

__all__ = ["act4_tree", "act5_lyrics", "bells", "gifts", "Sky",
           "StarField"]
