from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
check = runpy.run_path(str(ROOT/'skills/work-memory/scripts/check_links.py'))['main']


class LinkTest(unittest.TestCase):
    def test_map(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as d:
            root = Path(d)
            (root/'files').mkdir()
            item = root/'files/样稿 1.txt'
            item.write_bytes(b'test')
            for link, flags in [('files/样稿 1.txt', []), ('files/moved.txt', ['MISSING', 'UNLISTED']), ('../outside', ['SKIP', 'UNLISTED'])]:
                with self.subTest(link=link):
                    (root/'map.md').write_text(f'[item](<{link}>)', encoding='utf8')
                    buf = StringIO()
                    with patch('sys.argv', ['check', d, 'map.md', 'files']), redirect_stdout(buf):
                        self.assertEqual(check(), int(bool(flags)))
                    for flag in flags:
                        self.assertIn(flag, buf.getvalue())
                    self.assertEqual(item.read_bytes(), b'test')


if __name__ == '__main__':
    unittest.main()
