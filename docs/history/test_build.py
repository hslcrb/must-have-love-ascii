import tempfile
import unittest
from pathlib import Path
from build import ROOT, build, generate, parse

RAW = (ROOT / 'integrated.md').read_text(encoding='utf-8')


class DocumentTests(unittest.TestCase):
    def test_parity_and_determinism(self):
        _, sections, evidence = parse(RAW)
        self.assertEqual(list(sections), ['ko', 'en', 'ja'])
        self.assertEqual(len(evidence), 9)
        self.assertEqual(generate(RAW), generate(RAW))

    def test_missing_language_and_unsafe_url(self):
        for bad in [RAW.replace('## ja', '## xx'), RAW.replace('https://github.com/', 'javascript:')]:
            with self.assertRaises(ValueError):
                generate(bad)

    def test_render_edit_and_failure_preservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'input.md'
            output = Path(tmp) / 'dist'
            source.write_text(RAW, encoding='utf-8')
            build(source, output)
            old = (output / 'index.html').read_text(encoding='utf-8')
            edited = RAW.replace('### 출발과 전개', '### <script>unsafe</script>')
            source.write_text(edited, encoding='utf-8')
            build(source, output)
            new = (output / 'index.html').read_text(encoding='utf-8')
            self.assertNotEqual(old, new)
            self.assertIn('&lt;script&gt;unsafe&lt;/script&gt;', new)
            self.assertNotIn('<script>', new)
            self.assertIn('lang="ja"', new)
            self.assertIn('lang="en"', new)
            source.write_text(edited.replace('## en', '## xx'), encoding='utf-8')
            with self.assertRaises(ValueError):
                build(source, output)
            self.assertEqual(new, (output / 'index.html').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
