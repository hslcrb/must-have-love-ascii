import hashlib
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from must_have_love_ascii import cli, fonts


class BundledFontTests(unittest.TestCase):
    def test_original_bytes_and_default_face(self):
        self.assertEqual(fonts.BUNDLED_CHOSUNGU.parent.name, "fonts")
        self.assertEqual(
            hashlib.sha256(fonts.BUNDLED_CHOSUNGU.read_bytes()).hexdigest(),
            "d6fab61a754bc7bfd0e5e4259b3ab4156f0386a0ada0679329a31d130f38da81",
        )
        with patch.dict(os.environ, {"CHOSUNGU_PATH": ""}):
            self.assertEqual(fonts.display_font_path(), fonts.BUNDLED_CHOSUNGU)
            self.assertTrue(fonts.display_font(40).getmask("겨울").getbbox())

    def test_user_face_by_filename_and_cli_overrides_environment(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp).resolve()
            first = directory / "other.ttf"
            second = directory / "another.otf"
            first.touch()
            second.touch()
            with patch.object(fonts, "FONT_DIR", directory):
                with patch.dict(os.environ, {"CHOSUNGU_PATH": str(second)}):
                    self.assertEqual(fonts.available_fonts(), (second, first))
                    self.assertEqual(fonts.display_font_path(), second)
                    self.assertEqual(fonts.display_font_path("other.ttf"), first)

    def test_rejects_missing_and_outside_fonts(self):
        with self.assertRaises(FileNotFoundError):
            fonts.display_font_path("missing-font.ttf")
        with self.assertRaises(ValueError):
            fonts.display_font_path("../other.ttf")
        with TemporaryDirectory() as tmp:
            directory = Path(tmp).resolve()
            outside = directory / "outside.ttf"
            outside.touch()
            local = directory / "fonts"
            local.mkdir()
            shortcut = local / "linked.ttf"
            try:
                shortcut.symlink_to(outside)
            except OSError:
                shortcut = None
            with patch.object(fonts, "FONT_DIR", local):
                with self.assertRaises(ValueError):
                    fonts.display_font_path(outside)
                self.assertEqual(fonts.available_fonts(), ())
                if shortcut is not None:
                    with self.assertRaises(FileNotFoundError):
                        fonts.display_font_path(shortcut.name)

    def test_legacy_fetch_never_opens_network(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError("network used")):
            self.assertEqual(cli.run(["--fetch-fonts"]), 0)
            self.assertEqual(fonts._main(["--fetch"]), 0)
