import hashlib
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from must_have_love_ascii import cli, fonts


class BundledFontTests(unittest.TestCase):
    def test_original_bytes_and_default_face(self):
        self.assertEqual(
            hashlib.sha256(fonts.BUNDLED_CHOSUNGU.read_bytes()).hexdigest(),
            "d6fab61a754bc7bfd0e5e4259b3ab4156f0386a0ada0679329a31d130f38da81",
        )
        with patch.dict(os.environ, {"CHOSUNGU_PATH": ""}):
            self.assertEqual(fonts.display_font_path(), fonts.BUNDLED_CHOSUNGU)
            self.assertTrue(fonts.display_font(40).getmask("겨울").getbbox())

    def test_local_override_takes_precedence(self):
        with patch.dict(os.environ, {"CHOSUNGU_PATH": str(Path(__file__))}):
            self.assertEqual(fonts.chosungu_path(), Path(__file__))

    def test_legacy_fetch_never_opens_network(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError("network used")):
            self.assertEqual(cli.run(["--fetch-fonts"]), 0)
            self.assertEqual(fonts._main(["--fetch"]), 0)
