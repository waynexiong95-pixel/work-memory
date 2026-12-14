"""Build both ZIPs from explicitly listed code and fresh synthetic fixtures only."""
import hashlib
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
SKILL = ROOT/'skills/work-memory'
sys.path.insert(0,str(SKILL/'scripts'))
from workspace import initialize, VERSION

FILES = ('SKILL.md README.md references/start.md references/review.md references/history.md '
         'references/workspace.md scripts/check_links.py scripts/history.py scripts/workspace.py '
         'assets/layout.json assets/demo.json').split()


def build(output):
    output.mkdir(parents=True)
    checks=[]
    for mode in ('skill','starter'):
        path=output/f'work-memory-{mode}-v{VERSION}.zip'
        prefix='04_Agent技能/' if mode=='starter' else ''
        with ZipFile(path,'x',ZIP_DEFLATED) as z:
            for f in FILES:
                z.writestr(prefix+'work-memory/'+f,(SKILL/f).read_bytes())
            z.writestr(prefix+'work-memory/LICENSE',(ROOT/'LICENSE').read_bytes())
            if mode=='starter':
                z.writestr('00_请先读我.md','# 从这里开始\n\n只打开 01_演示工作区，新开会话问：“接着上次的手册，帮我给小林说两句。周五一定能印吗？” 未自动加载就指定其中的工作区导航。演示是虚构资料。\n\n正式使用请单独复制空白标准版或轻量版到私人位置。不要混合多个工作区或把真实档案放进公开仓库。需要自动建区时使用 04 中完整技能文件夹；可选的本地历史保护默认关闭，见其中 references/history.md。不要直接对唯一业务副本试验恢复。\n')
                z.writestr('05_安装及使用说明.md',(ROOT/'docs/guide.md').read_text(encoding='utf8'))
                with TemporaryDirectory() as tmp:
                    for folder,profile,demo in [('01_演示工作区','standard',True),('02_空白标准工作区','standard',False),('03_空白轻量工作区','lite',False)]:
                        project=Path(tmp)/folder
                        if initialize(project,profile,'我的项目',demo=demo,apply=True):
                            raise RuntimeError('Generated project failed validation')
                        for f in sorted(project.rglob('*')):
                            z.write(f,f.relative_to(tmp).as_posix())
        checks.append(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name)
    (output/'SHA256SUMS.txt').write_text('\n'.join(checks)+'\n',encoding='ascii')


if __name__=='__main__':
    build(Path(sys.argv[1]))
