# 诗题与诗行的证据对照

EDU-02-SPEC-02，02-TP-01/03。2026-12-12。纯合成，引文、作者和版本均为构造值。使用与[上一组对照](R2-COUNTEREXAMPLES-05.md)相同的[送审字节](REVIEW-04-ARCHIVE.sha256)。只在隔离进程调用纯函数。脚本中 stored 只表示内存分片与重组，未连接数据库。

```bash
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
import hashlib, sys, types
from pathlib import Path
root=Path("specs/evidence/education-20261212/EDU-02")
def digest(data):
    return hashlib.sha256(data).hexdigest()
manifest=(root/"REVIEW-04-ARCHIVE.sha256").read_bytes()
assert digest(manifest)=="56d7ff42bfc78807c663bb3c7b425982772ec4e4b44f961a7b332e26c0fe1a37"
for row in manifest.decode().splitlines():
    expected, name=row.split("  ",1)
    assert digest(Path(name).read_bytes())==expected
def load(name, src):
    data=(root / "reviewed-04" / (src+".py.txt")).read_bytes()
    m=types.ModuleType(name)
    sys.modules[name]=m
    exec(compile(data,src+".py.txt","exec"),vars(m))
    return m
for src in ("content_contracts","identity","content_templates"):
    load("push_kids.knowledge."+src,src)
spec=load("synthetic","test_knowledge_content_templates")
t=sys.modules["push_kids.knowledge.content_templates"]
goal="背诵《合成诗》"
title={"s":goal}
lines={"s":goal,"a":"晨风吹过山岗","b":"晚霞映红河面"}
def probe(label, quotes, rows):
    value=t.validate_content(spec.poem(title="合成诗", excerpt=None,
        lines=[dict(line_no=i, text=line, source_ids=[sid])
               for i,(sid,line) in enumerate(rows,1)]))
    target=spec.target("poem",object="合成诗",action="背诵",goal=goal,source_ids=list(quotes))
    supported=t.target_supported(value,target,list(quotes.values()))
    key=t.semantic_key("语文",value,target=target)
    try:
        parts=t.content_parts(value,content_id="c",revision=1,source_ids=target.source_ids)
        stored=(t.reassemble_content(parts)==value)
    except ValueError:
        stored=False
    print(label,int(supported),int(key is not None and key==base),int(stored))
base=t.semantic_key("语文",t.validate_content(spec.poem(title="合成诗",excerpt=None,lines=[])),
                    target=spec.target("poem",object="合成诗",action="背诵",goal=goal))
probe("P20",title,[])
probe("P21",title,[("s","此行从未在引文出现")])
probe("P22",lines,[("a",lines["a"]),("b",lines["b"])])
probe("P23",lines,[("b",lines["a"]),("a",lines["b"])])
probe("P24",lines,[("a",lines["a"]),("c",lines["b"])])
probe("P25",lines,[("a",lines["a"]),("b","此行从未在引文出现")])
PY
```

退出 0，结果如下。三列依次表示目标守卫返回真、身份键与无正文对照相同且非空、内存重组与原候选完全一致。

```text
P20 1 1 1
P21 1 1 1
P22 1 1 1
P23 1 1 1
P24 1 1 0
P25 1 1 1
```

| 编号 | 改变量 | 如何解释 |
|---|---|---|
| P20 | 唯一引文只有题名和动作，正文为空 | 能证明背诵任务，不证明作者或版本。无据不补正文。 |
| P21 | 同一引文，新增一行完全不可见的正文，宣称来自题名 | 误准入。比 P20 多出的文字没有独立来源。 |
| P22 | 另给两个独立行源，逐行正确引用 | 正文对应的正例，仍不以它证明作者或版本。 |
| P23 | 与 P22 的引文、顺序、目标、诗行文字、来源总集合完全相同，仅将两行的来源指派互换 | 误准入。即使把所有引文连接后找到两个字符串，也无法发现这次交换。 |
| P24 | 第二行引用不存在的 c | 分片拒绝，说明已有来源集合检查有效。目标守卫本身未执行此项检查。 |
| P25 | 与 P22 相同，仅最后一行改为未出现的文字 | 误准入。首行或首片成立不能支持余下行。 |

**判定范围**　同键是既定身份设计的正常结果。表中误准入指现有目标守卫和来源集合检查一起仍未排除不实正文。不能据此推断分片器有权验证素材、已发生数据库写入，或仅凭题名即可确认为正式知识。物理来源权限、作者、版本、家长确认与正式记录各自另核。
