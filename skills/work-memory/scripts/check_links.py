"""Read-only spot check of one local Markdown map and one flat directory."""
import argparse
import os
from pathlib import Path
import re
import stat
from urllib.parse import unquote


def accessible(p):
    try:
        s = p.lstat()
    except FileNotFoundError:
        return True
    attrs = getattr(s, 'st_file_attributes', 0)
    return not (stat.S_ISLNK(s.st_mode) or attrs & (stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_HIDDEN))


def local(root, base, raw):
    if not raw or raw.startswith(('/', '\\')) or ':' in raw or '\x00' in raw:
        return None
    p = base
    for part in raw.replace('\\', '/').split('/'):
        if part in ('', '.'):
            continue
        if part == '..':
            if p == root:
                return None
            p = p.parent
        else:
            if part.startswith('.'):
                return None
            p = p / part
            if not accessible(p):
                return None
    return p


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root')
    parser.add_argument('map')
    parser.add_argument('folder', nargs='?')
    args = parser.parse_args()
    if args.root.startswith(('\\\\','//')):
        parser.error('local root required')
    root = Path(os.path.abspath(args.root))
    if not all(accessible(p) for p in [*reversed(root.parents),root] if p != p.parent) or not root.is_dir():
        parser.error('invalid root')
    doc = local(root,root,args.map)
    if not doc or doc.suffix.lower() != '.md' or not doc.is_file() or doc.stat().st_size > 2_000_000:
        parser.error('expected local Markdown map up to 2 MB')
    folder = local(root,root,args.folder) if args.folder else None
    if args.folder and (not folder or not folder.is_dir()):
        parser.error('invalid folder')
    known = set()
    alerts = count = 0
    fence = None
    for num,line in enumerate(doc.read_text(encoding='utf-8-sig').splitlines(),1):
        mark = line.lstrip()[:3]
        if mark in ('```','~~~'):
            if fence is None or fence == mark:
                fence = None if fence else mark
            continue
        if fence:
            continue
        for m in re.finditer(r'\]\((?:<([^>]+)>|([^()]+))\)',line):
            value = (m[1] or m[2]).split('#')[0].strip()
            if not value or value.lower().startswith(('https:', 'http:', 'mailto:')):
                continue
            count += 1
            target = local(root,doc.parent,unquote(value))
            if target is None:
                print('SKIP line',num); alerts += 1
            elif not target.exists():
                print('MISSING line',num,repr(str(target.relative_to(root)))); alerts += 1
            else:
                known.add(target)
    if folder:
        for item in sorted(folder.iterdir()):
            if item.name.startswith(('.', '~$')) or item == doc:
                continue
            if not accessible(item):
                print('SKIP entry',repr(item.name)); alerts += 1
            elif item.is_file() and item not in known:
                print('UNLISTED',repr(item.name)); alerts += 1
    print('links:', count, 'review:', alerts)
    return int(bool(alerts))


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, UnicodeError) as e:
        print('Input error:', type(e).__name__)
        raise SystemExit(2)
