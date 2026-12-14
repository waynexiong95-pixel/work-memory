"""Local WorkMemory trial. Plan by default, create exclusively, never move files."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
import uuid

HOME = Path(__file__).resolve().parents[1]
CONFIG = '.workmemory/workspace.json'
ENTRIES = ('AGENTS.md', 'CLAUDE.md', 'GEMINI.md')
VERSION = '1.1.0-local.1'


def asset(name):
    return json.loads((HOME / 'assets' / name).read_text(encoding='utf8'))


def guard(path):
    for p in (*reversed(path.parents), path):
        if p.parent == p:
            continue
        try:
            st = p.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f'拒绝链接或重解析点: {p}')
    return path


def root_at(value):
    if str(value).startswith(('//', '\\\\')):
        raise ValueError('仅支持本机路径')
    p = guard(Path(os.path.abspath(value)))
    if p == p.parent or p.is_relative_to(HOME) or HOME.is_relative_to(p):
        raise ValueError('请选择独立于技能的普通工作目录')
    return p


def child(root, name, base=None):
    if not isinstance(name, str) or not name or ':' in name or name.startswith(('/', '\\')):
        raise ValueError(f'非相对路径: {name}')
    p = Path(os.path.abspath((base or root) / name.replace('\\', '/')))
    if not p.is_relative_to(root):
        raise ValueError('越界: ' + name)
    return guard(p)


def link(title, target):
    return f'[{title}](<{target}>)'


def design(profile, name, demo, existing):
    layout = asset('layout.json')
    sample = asset('demo.json') if demo else {}
    name = sample.get('name', name)
    if not re.fullmatch(r'[\w\- ]{1,60}', name) or name != name.strip():
        raise ValueError('项目名仅用文字、数字、短横、下划线和内部空格')
    if demo and profile != 'standard':
        raise ValueError('演示仅用于全新标准工作区')
    folder = ('项目记录/' if profile == 'adopt' else '01_') + name
    overview = folder + '/00_项目总览.md'
    files = dict(layout['shared'])
    dirs = []
    if demo:
        files['95_工作上下文/人物与组织.md'] += '\n' + sample['people'] + '\n'
    if profile == 'standard':
        dirs.extend(layout['standard_dirs'])
        dirs.extend(folder + '/' + m for m in layout['modules'])
    if profile == 'lite':
        dirs.append(folder + '/项目资料')
    nav = '# ' + ('虚构练习｜' if demo else '') + '工作区导航\n\n'
    nav += '先读接手协议；只按当前任务查资料，不整库加载。\n\n'
    for f in files:
        nav += '- ' + link(Path(f).stem, f) + '\n'
    nav += '\n## 当前项目\n\n- ' + link('PRJ-001 · ' + name, overview) + '\n'
    if existing:
        nav += '- ' + link('原项目目录（仅定位，不默认扫描）', existing) + '\n'
    if dirs:
        nav += '\n## 业务位置\n\n' + '\n'.join('- '+link(Path(d).name, d+'/') for d in dirs) + '\n'
    files['工作区导航.md'] = nav
    card = f'# PRJ-001｜{name}\n\n' + sample.get('handoff','资料截止：未核实。上次停点：待首次真实任务。下一步：确认工作范围及来源。') + '\n\n'
    for key, fields in layout['sections'].items():
        text = f'# {key[3:]}\n\n{fields}\n\n' + sample.get('records',{}).get(key,'尚无记录。') + '\n'
        if profile == 'lite':
            card += '\n#' + text
        else:
            relative = '00_项目管理/' + key + '.md'
            files[folder + '/' + relative] = text
            card += '- ' + link(key[3:], relative) + '\n'
    files[overview] = card
    for f, content in sample.get('files',{}).items():
        files[folder+'/'+f] = content
    for e in ENTRIES:
        files[e] = layout['entry']
    info = dict(schema_version=1, workspace_version=1, skill_version=VERSION,
                workspace_id=str(uuid.uuid4()), profile=profile, demo=demo,
                projects=[dict(id='PRJ-001', name=name, overview=overview, existing=existing)],
                navigation='工作区导航.md', records=list(files), directories=dirs)
    return info, files


def inspect(root):
    config = child(root, CONFIG)
    data = json.loads(config.read_text(encoding='utf-8-sig'))
    if not isinstance(data,dict) or data.get('schema_version') != 1 or data.get('workspace_version') != 1:
        raise ValueError('版本不兼容，停止，不自动迁移')
    uuid.UUID(str(data['workspace_id']))
    records = data['records']
    if not isinstance(records,list) or not data['projects'] or not all(x in records for x in (*ENTRIES, data['navigation'])):
        raise ValueError('入口配置不完整')
    errors = []
    nodes = {child(root,x) for x in records}
    edges = {}
    for d in data['directories']:
        if not child(root,d).is_dir():
            errors.append('缺目录 '+d)
    for project in data['projects']:
        if project['overview'] not in records:
            errors.append('未登记项目总览 '+project['id'])
        if project['existing'] and not child(root,project['existing']).is_dir():
            errors.append('原项目位置失效 '+project['id'])
    for f in nodes:
        if f.suffix.lower() != '.md' or not f.is_file() or f.stat().st_size > 2000000:
            errors.append('不可核验 '+str(f.relative_to(root)))
            continue
        links = set()
        for raw in re.findall(r'\]\(([^)\n]+)\)', f.read_text(encoding='utf-8-sig')):
            path = raw.strip('<>').split('#')[0]
            if not path or path.startswith(('https://','http://')):
                continue
            target = child(root,path,f.parent)
            if not target.exists():
                errors.append(f'断链 {f.name} → {path}')
            links.add(target)
        edges[f] = links
    nav = child(root,data['navigation'])
    for e in ENTRIES:
        if nav not in edges.get(root/e, set()):
            errors.append('未指向导航 '+e)
    seen = set()
    queue = [nav]
    while queue:
        p = queue.pop()
        if p not in seen:
            seen.add(p)
            queue.extend(edges.get(p,set()))
    for f in nodes-seen-{root/e for e in ENTRIES}:
        errors.append('导航不可达 '+str(f.relative_to(root)))
    for issue in errors:
        print(issue)
    print(data['profile'], data['workspace_id'], f'{len(nodes)} records, {len(errors)} issues')
    return int(bool(errors))


def initialize(root, profile, name, demo=False, existing=None, apply=False):
    if profile == 'adopt':
        if not existing or demo or not root.is_dir():
            raise ValueError('接入模式需现有目录和 --existing 相对项目目录')
        target = child(root,existing)
        if not target.is_dir() or target == root or any(v.startswith('.') for v in target.relative_to(root).parts) or re.search(r'[<>#()\r\n]',existing):
            raise ValueError('请指定普通子目录，特殊路径需手工映射')
        existing = target.relative_to(root).as_posix()
    elif existing is not None:
        raise ValueError('--existing 仅适用于 adopt')
    meta, files = design(profile,name,demo,existing)
    config = child(root,CONFIG)
    if config.exists():
        old = json.loads(config.read_text(encoding='utf-8-sig'))
        if not isinstance(old,dict) or any(old.get(k) != meta[k] for k in ('profile','demo','projects')):
            raise ValueError('已识别其他工作区配置，不覆盖或重新初始化')
        print('已存在，仅体检，零写入')
        return inspect(root)
    if root.exists() and (not root.is_dir() or (profile != 'adopt' and any(root.iterdir()))):
        raise ValueError('新建模式必须使用空目录；有资料请先评估 adopt')
    if profile == 'adopt':
        if (root/'.git').exists():
            raise ValueError('不直接接入版本库，防止私人记录进入提交')
        for f in list(files) + [CONFIG]:
            if child(root,f.split('/')[0]).exists():
                raise ValueError('入口或公共目录冲突，保留原状，先人工合并: '+f.split('/')[0])
    for f in [*files,*meta['directories'],CONFIG]:
        if child(root,f).exists():
            raise ValueError('目标冲突 '+f)
    print('CREATE' if apply else 'PREVIEW', root, profile)
    print('\n'.join([*meta['directories'],*files,CONFIG]))
    if not apply:
        return 0
    root.mkdir(parents=True,exist_ok=True)
    for d in meta['directories']:
        child(root,d).mkdir(parents=True,exist_ok=True)
    files[CONFIG]=json.dumps(meta,ensure_ascii=False,indent=2)+'\n'
    for f,text in files.items():
        p=child(root,f)
        p.parent.mkdir(exist_ok=True,parents=True)
        with p.open('x',encoding='utf8',newline='\n') as out:
            out.write(text)
    return inspect(root)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('check').add_argument('root')
    cmd=sub.add_parser('init')
    cmd.add_argument('root')
    cmd.add_argument('--profile',choices=['standard','lite','adopt'],default='standard')
    cmd.add_argument('--project',default='我的项目')
    cmd.add_argument('--demo',action='store_true')
    cmd.add_argument('--existing')
    cmd.add_argument('--apply',action='store_true')
    args=parser.parse_args()
    root=root_at(args.root)
    if args.action=='check':
        return inspect(root)
    return initialize(root,args.profile,args.project,args.demo,args.existing,args.apply)


if __name__=='__main__':
    try:
        sys.exit(main())
    except (OSError,ValueError,TypeError,KeyError) as exc:
        print('STOP:',exc,file=sys.stderr)
        sys.exit(2)
