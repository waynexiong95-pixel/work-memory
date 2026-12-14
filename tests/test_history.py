import io
import sys
import unittest
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/work-memory/scripts'))
from history import Store


class History(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base=Path(tmp.name)
        root=base/'my space'
        root.mkdir()
        self.a=root/'项目.md'
        self.a.write_bytes(b'original\r\n')
        self.b=root/'README.md'
        self.b.write_bytes(b'second')
        (root/'private.md').write_bytes(b'not tracked')
        self.store=Store(root,base/'history')
        self.names=[self.a.name,self.b.name]
        self.buf=io.StringIO()
        cm=redirect_stdout(self.buf)
        cm.__enter__()
        self.addCleanup(cm.__exit__,None,None,None)

    def test_scope(self):
        s=self.store
        s.setup(self.names,False)
        self.assertFalse(s.path.exists())
        for name in ('../secret.md','.git/x.md','password.txt','file:stream.md'):
            with self.assertRaises(ValueError): s.setup([name],True)
        with self.assertRaises(ValueError): Store(s.root,s.root/'history')
        self.assertFalse(s.path.exists())

    def test_local(self):
        s=self.store
        s.setup(self.names,True)
        initial=s.head()
        self.assertEqual(s.run('save'),initial)
        self.assertEqual(s.git('remote'),b'')
        self.assertFalse((s.root/'.git').exists())
        with self.assertRaises(ValueError): s.run('diff','private.md',initial)
        with self.assertRaises(ValueError): s.setup(self.names,True)
        self.a.rename(self.a.with_suffix('.lost'))
        with self.assertRaises(FileNotFoundError): s.run('save')
        self.assertEqual(initial,s.head())

    def test_restore(self):
        s=self.store
        s.setup(self.names,True)
        initial=s.head()[:12]
        self.a.write_bytes(b'changed')
        s.run('save')
        self.b.write_bytes(b'other change')
        s.run('diff',self.a.name,initial)
        token=self.buf.getvalue().split()[-1]
        self.a.write_bytes(b'later')
        with self.assertRaises(ValueError): s.run('restore',self.a.name,initial,token)
        self.assertEqual(self.a.read_bytes(),b'later')
        s.run('restore',self.a.name,initial)
        token=self.buf.getvalue().split()[-1]
        s.run('restore',self.a.name,initial,token)
        self.assertEqual(self.a.read_bytes(),b'original\r\n')
        self.assertEqual(self.b.read_bytes(),b'other change')
        self.assertEqual(s.git('rev-list','--count','HEAD').strip(),b'4')
        s.run('log')
        self.assertIn('before-restore',self.buf.getvalue())
        (s.path/'busy').mkdir()
        with self.assertRaises(FileExistsError): s.run('save')
