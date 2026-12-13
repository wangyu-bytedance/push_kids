# EDU-10 首轮交叉复核命令

2026-12-12 · 仓库根目录运行。输入版本见 [协调交接](HANDOFF.md)，最初旧链命令与失败另见 [REPLAY-01](REPLAY-01.md)、[EVD](EVD-10-BASELINE-01.md)。以下只验证草案结构和文档，未批准或实施产品。

## 版本核验

原始发现 96 项。第一次比对时 UI 的交互 Spec 已变化，随后主会话增加执行说明，最终 92 项与历史摘要一致。四个变化均在文档，即 EDU-10 的阶段说明、UI05 在途修订、主会话的执行授权、00 新合同。原始清单不重写。OpenAPI 核对命令 exit 0，45 路径、47 个唯一操作、118 个结构，内部引用可解析。另执行下列三个 owner 的清单核对，分别 8、11、10 项，exit 0。

```bash
.venv/bin/python -B - <<'PY'
from pathlib import Path
import json,hashlib
from collections import Counter
root=Path("specs/evidence/education-20261212")
base=root/"EDU-10"/"BASELINE-01.sha256"
diff=[]
for line in base.read_text().splitlines():
    sha,path=line.split(maxsplit=1)
    if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=sha: diff.append(path)
print('discovery',len(base.read_text().splitlines()),'deltas',diff)
doc=json.loads((root/'EDU-00/EDU-CONTRACTS-02.openapi.json').read_text())
ops=[o for item in doc['paths'].values() for k,o in item.items() if k in {'get','post','patch','put','delete','options','head'}]
ids=[o['operationId'] for o in ops]
assert len(set(ids))==len(ids)
def verify(value):
    if isinstance(value,dict):
        if '$ref' in value:
            ref=value['$ref']
            assert ref.startswith('#/')
            target=doc
            for key in ref[2:].split('/'): target=target[key.replace('~1','/').replace('~0','~')]
        for v in value.values(): verify(v)
    if isinstance(value,list):
        for v in value: verify(v)
verify(doc)
print('paths,operations,schemas',len(doc['paths']),len(ids),len(doc['components']['schemas']))
PY
for domain in 00 07 08; do shasum -a 256 -c specs/evidence/education-20261212/EDU-$domain/SHA256SUMS; echo "exit=$?"; done
```

## 设计核验

首次读取并行导出期间 07 旧版 188 图通过，08 中间版本的源和 15 张导出不匹配，检查失败。08 第一版完整交接 4a22f2ea 与 07 af0288ef 校验通过后，入口分段外观仍不一致。07/08 按同一宿主改稿。最终版本 07 af0288ef / a20e177f、08 2e69ecba / 9ba16af2，前者为源后者为清单。下列两个验证器均 exit 0，独立哈希、解码、尺寸、去重和双档配对 exit 0。07 为 89 场景和 199 图，08 为 129 场景和 297 图。两档头部、底部和分段侧边导出像素比对 exit 0。不同选中项的分段内部另见 [08 同态对照](../EDU-08/host.json)。allow-pending 允许检查待审稿，无批准或原生验收含义。

```bash
for m in docs/design/frontend/snapshots/{UI-001/DREV-20261212-EDU-LEARNING-01,UI-019/DREV-20261212-EDU-MISTAKES-01}/APPROVAL.md; do .venv/bin/python -B tools/validate_design_evidence.py --manifest "$m" --allow-pending --check-current-policy; echo "exit=$?"; done
.venv/bin/python -B - <<'PY'
import re, hashlib
from pathlib import Path
from PIL import Image
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
for ui, name in [('UI-001','LEARNING'),('UI-019','MISTAKES')]:
    rev=f'DREV-20261212-EDU-{name}-01'
    root=Path('docs/design/frontend')
    folder=root/'snapshots'/ui/rev
    manifest=folder/'APPROVAL.md'
    source=root/'prototypes'/rev/'index.html'
    data=manifest.read_text()
    assert digest(source) in data
    seen=set()
    states={390:set(),430:set()}
    for row in data.splitlines():
        if '.png |' not in row: continue
        file, label, viewport, scale, sha = [x.strip() for x in row.strip('|').split('|')]
        w,h = map(int,viewport.replace('×','x').split('x'))
        assert (w,h) in [(390,844),(430,932)] and scale=='1x'
        assert file not in seen and digest(folder/file)==sha
        seen.add(file)
        with Image.open(folder/file) as img:
            assert img.size==(w,h)
            img.verify()
        states[w].add(re.split(f'-{w}(?:x{h})?(?:-|[.])',file)[0])
    assert seen=={p.name for p in folder.glob('*.png')} and states[390]==states[430]
    print(rev, len(seen),len(states[390]),digest(source),digest(manifest))
PY
.venv/bin/python -B - <<'PY'
from PIL import Image, ImageChops
from pathlib import Path
root=Path("docs/design/frontend/snapshots")
for w,h in ((390,844),(430,932)):
    a=Image.open(root/f'UI-001/DREV-20261212-EDU-LEARNING-01/original-entry-{w}x{h}.png').convert('RGB')
    b=Image.open(root/f'UI-019/DREV-20261212-EDU-MISTAKES-01/input-{w}.png').convert('RGB')
    for region in [(0,0,w,132),(0,h-82,w,h),(0,132,18,182),(w-18,132,w,182)]:
        diff=ImageChops.difference(a.crop(region),b.crop(region)).getbbox()
        print(w,region,diff)
        assert diff is None
PY
```

## 文档路径与输出摘要

首次脚本把自身代码块里的围栏字符串计入总数，产生断言失败（exit 1）。改为只匹配行首围栏后重跑，13 份文档、153 处本地引用与 git diff --check 均 exit 0。检查整份计划、10 的 active 文件与本目录 Markdown，以及两个共享索引的 Education 行。只查相对路径存在性、围栏成对、行尾空白及 tracked 索引差异。SHA256SUMS 以仓库为根，未将此清单自身计入。其他会话之后更新共享文档时应单独核对版本，不能把旧摘要写成新验收。

```bash
git diff --check -- specs/README.md specs/STATUS.md && .venv/bin/python -B - <<'PY'
import re
from pathlib import Path
d=Path("specs/evidence/education-20261212/EDU-10")
files=[*d.glob("*.md"),*Path("specs/active").glob("EDU-10-*.md"),Path("specs/EDUCATION-MINIPROGRAM-20261212.md"),Path("specs/STATUS.md"),Path("specs/README.md")]
n=0
for p in files:
    s=p.read_text()
    if p.parent==Path("specs") and p.name in ("README.md","STATUS.md"):
        s='\n'.join(x for x in s.splitlines() if 'Education' in x)
    assert len(re.findall(r'^\x60{3}',s,flags=re.M))%2==0,p
    assert all(x==x.rstrip() for x in s.splitlines()),p
    for link in re.findall(r'\]\(([^)]+)\)',re.sub(r'\x60{3}.*?\x60{3}','',s,flags=re.S)):
        if link.startswith(('https:','http:','#')): continue
        assert (p.parent/link.split('#')[0]).exists(),(p,link)
        n+=1
print(len(files),'documents',n,'local paths')
PY
shasum -a 256 -c specs/evidence/education-20261212/EDU-10/SHA256SUMS
```
