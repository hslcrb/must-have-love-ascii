import math
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

from must_have_love_ascii import fonts
from must_have_love_ascii.ascii_lyrics import (
    CHOSUN_OBLIQUE_DEGREES, TextRaster, oblique_line,
)
from must_have_love_ascii.code_panel import (
    BG, CURRENT_LINE, CodeCue, CodePanel, SourceIndex,
)
from must_have_love_ascii.engine.image import (
    SHAPE_ASCII, SKY_ASCII, FloatFrame, GlyphAtlas, Grid, glyph_field,
)


class CharacterRasterTests(unittest.TestCase):
    def setUp(self):
        self.grid = Grid.for_region(GlyphAtlas(fonts.mono_font(12)), 117, 77)

    def test_shapes_only_enter_art_as_glyphs(self):
        art = FloatFrame(117, 77, glyph_grid=self.grid)
        art.line((0, 2), (105, 57), (1, 0.5, 0.2), width=2)
        art.polygon([(16, 3), (75, 6), (55, 26)], (1, 0.5, 0.2))
        art.spot(111, 71, 12, 9, (1, 0.5, 0.2))
        art.disc(50, 49, 9, (1, 0.5, 0.2))
        self.assertFalse(art.buf.any())
        count = art.resolve_shapes()
        self.assertGreater(count, 10)
        self.assertTrue(art.buf[-10:, -10:].any())
        self.assertLess(np.count_nonzero(art.buf[..., 0]), art.width * art.height // 2)
        before = art.buf.copy()
        self.assertEqual(art.resolve_shapes(), 0)
        np.testing.assert_array_equal(art.buf, before)
        for ramp in (SHAPE_ASCII, SKY_ASCII):
            self.assertTrue(all(32 <= ord(c) <= 126 for c in ramp))

    def test_sky_field_is_sparse_repeatable_and_keeps_odd_dimensions(self):
        field = np.full((77, 117, 3), 0.025, np.float32)
        a, ac = glyph_field(field, self.grid, SKY_ASCII, sparse=True)
        b, bc = glyph_field(field, self.grid, SKY_ASCII, sparse=True)
        _, full_count = glyph_field(field, self.grid, SKY_ASCII)
        self.assertEqual(a.shape, field.shape)
        self.assertGreater(ac, 0)
        self.assertLess(ac, full_count)
        self.assertEqual(ac, bc)
        np.testing.assert_array_equal(a, b)

    def test_oblique_uses_a_horizontal_shear_not_a_rotation(self):
        font = fonts.mono_font(144)
        a = np.asarray(oblique_line("H", font, 0))
        b = np.asarray(oblique_line("H", font, CHOSUN_OBLIQUE_DEGREES))
        top, bottom = np.flatnonzero(a.max(axis=1))[[0, -1]]
        x = lambda mask, y: np.average(np.arange(mask.shape[1]), weights=mask[y])
        drift = (x(b, int(top) + 3) - x(a, int(top) + 3)
                 - x(b, int(bottom) - 3) + x(a, int(bottom) - 3))
        expected = (bottom - top - 6) * math.tan(math.radians(5))
        self.assertAlmostEqual(float(drift), expected, delta=0.25)
        self.assertEqual(oblique_line("H", font, 0).getbbox()[1::2],
                         oblique_line("H", font, 5).getbbox()[1::2])

    def test_measured_lyric_width_reserves_shear_and_cell_padding(self):
        path = str(fonts.display_font_path())
        raster = TextRaster(self.grid, path)
        for line in ["겨울에 피는 마음", "MUST HAVE"]:
            size = raster.fit_size(line, 330, 144, 38)
            cells, (cols, rows) = raster.rasterize(line, size, 330)
            self.assertLessEqual(cols * raster.cell_w, 330)
            self.assertGreater(len(cells), 20)
            self.assertLess(max(c.col for c in cells), cols - 1)
            self.assertGreater(rows, 3)

    def test_code_panel_is_neutral_and_only_cursor_row_is_charcoal(self):
        root = Path(__file__).resolve().parents[1]
        path = "src/must_have_love_ascii/scenes/act5_lyrics.py"
        panel = CodePanel(SourceIndex(root), fonts.mono_font(19),
                          width=1080, height=400, top=0)
        canvas = Image.new("RGB", (1080, 400))
        pixels = []
        for t in (0.2, 0.6):
            cursor = panel.draw(canvas, CodeCue(path, "draw_block", 0, 1), t)
            arr = np.asarray(canvas)
            np.testing.assert_array_equal(arr[..., 0], arr[..., 1])
            np.testing.assert_array_equal(arr[..., 1], arr[..., 2])
            rows = list(range(panel.body_top,
                              panel.body_top + panel.visible_lines * panel.line_h))
            marks = [y for y in rows if tuple(arr[y, -1]) == CURRENT_LINE]
            self.assertEqual(len(marks), panel.line_h)
            self.assertEqual(tuple(arr[rows[-1], -1]), BG)
            pixels.append((cursor, marks[0]))
        self.assertNotEqual(pixels[0][0], pixels[1][0])


if __name__ == "__main__":
    unittest.main()
