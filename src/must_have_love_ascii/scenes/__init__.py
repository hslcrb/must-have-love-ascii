"""The five scenes of the short.

1. act1_stars   0-3 s     four sparkling stars
2. act2_streaks 3-6 s     they fall as light streaks
3. act3_scurve  6-11 s    an S-curve of brightening light
4. act4_tree    11-19 s   the light blooms into a 3D ASCII tree, then royal gold on an iridescent sky
5. act5_lyrics  19-37 s   the lyrics as ChosunGu-rasterised ASCII art, closing title
"""
from . import act1_stars, act2_streaks, act3_scurve, act4_tree, act5_lyrics
from .sky import Sky, StarField

__all__ = ["act1_stars", "act2_streaks", "act3_scurve", "act4_tree", "act5_lyrics", "Sky", "StarField"]
