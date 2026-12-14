"""Opt-in snapshots. Only explicit UTF-8 Markdown files, in a dedicated local bare Git store."""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from workspace import guard, root_at


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_doc(root, name):
    require(isinstance(name, str) and re.fullmatch(r'[\w -]+(?:/[\w -]+)*\.md', name, re.I),
            'Use simple relative Markdown paths with forward slashes')
    path = guard(root / name)
    st = path.stat()
    require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_size <= 2_000_000,
            'Only small, regular, single-link files allowed')
    data = path.read_bytes()
    require('\0' not in data.decode('utf-8-sig'), 'Binary input')
    return data


class Store:
    def __init__(self, root, store):
        self.root = root_at(root)
        self.path = root_at(store)
        require(self.root.is_dir() and not self.path.is_relative_to(self.root)
                and not self.root.is_relative_to(self.path), 'Choose separate directories')
        require(not any((p/'.git').exists() for p in self.path.parents), 'Store outside Git projects')
        self.repo = self.path/'objects.git'
        self.manifest = self.path/'scope.json'
        self.exe = shutil.which('git')
        if not self.exe and os.name=='nt':
            fallback=Path(os.environ['ProgramFiles'])/'Git/cmd/git.exe'
            if fallback.is_file():
                self.exe=str(fallback)
        require(self.exe, 'Install Git or continue without history')

    def git(self, *args, data=None):
        env = {k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_AUTHOR_NAME='WorkMemory', GIT_AUTHOR_EMAIL='local@example.invalid',
                   GIT_COMMITTER_NAME='WorkMemory', GIT_COMMITTER_EMAIL='local@example.invalid',
                   GIT_ALLOW_PROTOCOL='', GIT_TERMINAL_PROMPT='0')
        proc = subprocess.run([self.exe, '--git-dir='+str(self.repo), '-c', 'core.hooksPath='+os.devnull,
                               '--no-replace-objects', *args], cwd=self.path, env=env,
                              input=data or b'', capture_output=True, timeout=30)
        require(proc.returncode == 0, 'Git failed: '+args[0]+' '+proc.stderr.decode(errors='replace')[:200])
        return proc.stdout

    def load(self, names):
        require(isinstance(names, list) and 0 < len(names) <= 100, 'Select 1–100 documents')
        result = {}
        for n in names:
            result[n] = read_doc(self.root,n)
        require(len(set(n.casefold() for n in names)) == len(names), 'Duplicate paths')
        return result

    def setup(self, names, apply):
        require(not self.path.exists(), 'Choose a new store; never reuse an existing directory')
        docs = self.load(names)
        print('Scope:',len(names),'files;',sum(map(len,docs.values())),'bytes')
        if not apply:
            print('Preview only; retained locally in plaintext:', self.path, *names, sep='\n')
            return
        self.path.mkdir(mode=0o700,parents=True)
        self.git('init','--bare','--template=','--initial-branch=history')
        with self.manifest.open('x',encoding='utf8') as f:
            json.dump(dict(root=str(self.root),files=names),f,ensure_ascii=False,indent=2)
        self.snapshot(docs,'baseline',None)

    def scope(self):
        guard(self.repo)
        scope = json.loads(guard(self.manifest).read_text(encoding='utf8'))
        require(scope['root']==str(self.root), 'Wrong workspace')
        require(not self.git('remote').strip(), 'Remove remote before continuing')
        names = scope['files']
        expected = sorted(self.key(n) for n in names)
        actual = self.git('ls-tree','--name-only','HEAD').decode().splitlines()
        require(expected == actual, 'Scope changed; review and initialize a new store')
        return names

    @staticmethod
    def key(name):
        return digest(name.encode('utf8'))

    def head(self):
        return self.git('rev-parse','HEAD').decode().strip()

    def snapshot(self,docs,label,parent):
        blobs = {}
        entries = []
        for n,b in docs.items():
            if b not in blobs:
                blobs[b] = self.git('hash-object','-w','--stdin',data=b).strip().decode()
            entries.append(f'100644 blob {blobs[b]}\t{self.key(n)}\n')
        tree = self.git('mktree',data=''.join(sorted(entries)).encode()).decode().strip()
        if parent and self.git('rev-parse',parent+'^{tree}').decode().strip()==tree:
            print('No changes')
            return parent
        require(self.load(list(docs))==docs,'Source changed; stop concurrent edits')
        args = ['-p',parent] if parent else []
        commit = self.git('commit-tree',tree,*args,'-m',label).decode().strip()
        self.git('update-ref','refs/heads/history',commit,parent or '0'*len(commit))
        print(label,commit[:12],len(docs),'files')
        return commit

    def run(self,op,file=None,rev=None,confirm=None):
        guard(self.path)
        lock = self.path/'busy'
        lock.mkdir()
        try:
            names = self.scope()
            if op=='log':
                print(self.git('log','-15','--format=%h %cs %s').decode().strip())
                return
            head = self.head()
            if op=='save':
                return self.snapshot(self.load(names),'save',head)
            require(file in names and re.fullmatch('[0-9a-f]{7,64}',rev or ''),'Choose tracked file and commit ID')
            target = self.git('rev-parse','--verify',rev+'^{commit}').decode().strip()
            self.git('merge-base','--is-ancestor',target,head)
            prior = self.git('cat-file','blob',target+':'+self.key(file))
            now = read_doc(self.root,file)
            if prior==now:
                print('No changes')
                return
            token = digest((head+target+file).encode()+digest(now).encode())[:16]
            if not confirm:
                diff = difflib.unified_diff(now.decode().splitlines(True),prior.decode().splitlines(True),
                                            fromfile='current',tofile=target[:12],n=2)
                print(''.join(diff), '\nPreview only. Restore token:',token)
                return
            require(op=='restore' and confirm==token,'Stale or invalid preview')
            docs = self.load(names)
            require(docs[file]==now,'Changed after preview')
            parent = self.snapshot(docs,'before-restore',head)
            dest = self.root/file
            with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as tmp:
                tmp.write(prior)
            try:
                require(read_doc(self.root,file)==now and self.head()==parent,'Concurrent change')
                os.chmod(tmp.name,stat.S_IMODE(dest.stat().st_mode))
                os.replace(tmp.name,dest)
            finally:
                Path(tmp.name).unlink(missing_ok=True)
            docs[file] = prior
            return self.snapshot(docs,'restore-'+target[:12],parent)
        finally:
            lock.rmdir()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root')
    p.add_argument('store')
    sub=p.add_subparsers(dest='op',required=True)
    init=sub.add_parser('init')
    init.add_argument('files',nargs='+')
    init.add_argument('--apply',action='store_true')
    for op in ('log','save','diff','restore'):
        cmd=sub.add_parser(op)
        if op in ('diff','restore'):
            cmd.add_argument('file')
            cmd.add_argument('rev')
        if op=='restore':
            cmd.add_argument('--confirm')
    a=p.parse_args()
    store=Store(a.root,a.store)
    if a.op=='init':
        store.setup(a.files,a.apply)
    else:
        store.run(a.op,getattr(a,'file',None),getattr(a,'rev',None),getattr(a,'confirm',None))


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,KeyError,TypeError,subprocess.TimeoutExpired) as e:
        sys.exit('STOP: '+str(e))
