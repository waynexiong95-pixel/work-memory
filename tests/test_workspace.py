from contextlib import redirect_stdout
from pathlib import Path
import io
import json
import runpy
import tempfile
import unittest

M = runpy.run_path(str(Path(__file__).resolve().parents[1]/'skills/work-memory/scripts/workspace.py'))
init, check = M['initialize'], M['inspect']


def snapshot(p):
    return {f.relative_to(p): (f.read_bytes(), f.stat().st_mtime_ns) for f in p.rglob('*') if f.is_file()}


class Trial(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)/'试 验'
        mute = redirect_stdout(io.StringIO())
        mute.__enter__()
        self.addCleanup(mute.__exit__, None, None, None)

    def test_preview(self):
        self.assertEqual(init(self.root, 'standard', '展览'),0)
        self.assertFalse(self.root.exists())

    def test_reinit(self):
        for mode in ('standard', 'lite'):
            r = self.root/mode
            self.assertEqual(init(r, mode, '展览', apply=True),0)
            f = r/'95_工作上下文/关于我.md'
            f.write_text('人工修改', encoding='utf8')
            before = snapshot(r)
            self.assertEqual(init(r, mode, '展览', apply=True),0)
            self.assertEqual(snapshot(r), before)
            with self.assertRaises(ValueError):
                init(r, mode, '不同项目', apply=True)
            self.assertEqual(snapshot(r), before)

    def test_adopt(self):
        old = self.root/'旧目录'
        old.mkdir(parents=True)
        (old/'原稿.txt').write_bytes(b'base')
        before = snapshot(old)
        self.assertEqual(init(self.root,'adopt','展览',existing='旧目录',apply=True),0)
        self.assertEqual(before,snapshot(old))

    def test_conflict(self):
        (self.root/'旧目录').mkdir(parents=True)
        (self.root/'CLAUDE.md').write_bytes(b'custom')
        before = snapshot(self.root)
        for mode,item in [('adopt','旧目录'),('standard',None),('adopt','..')]:
            with self.assertRaises(ValueError):
                init(self.root,mode,'展览',existing=item,apply=True)
        self.assertEqual(snapshot(self.root),before)

    def test_move_and_break(self):
        self.assertEqual(init(self.root,'standard','展览',demo=True,apply=True),0)
        moved = self.root.with_name('新位置')
        self.root.rename(moved)
        self.assertEqual(check(moved),0)
        f = moved/'01_纸艺展/04_工作成果/手册_v01.md'
        f.rename(f.with_name('错位.md'))
        self.assertEqual(check(moved),1)

    def test_version_and_escape(self):
        init(self.root,'lite','展览',apply=True)
        f = self.root/M['CONFIG']
        config = json.loads(f.read_text(encoding='utf8'))
        config['schema_version']=99
        f.write_text(json.dumps(config),encoding='utf8')
        with self.assertRaises(ValueError): check(self.root)
        with self.assertRaises(ValueError): M['child'](self.root,'../other')
        with self.assertRaises(ValueError): M['root_at'](M['HOME']/'data')


if __name__=='__main__':
    unittest.main()
