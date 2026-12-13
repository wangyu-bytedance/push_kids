# EDU-02 · R2 语义反证探针

2026-12-12，EDU-02-SPEC-02，依据开发协议 §8。只在独立 Python 进程内采用已核哈希的 04 原始 DTO、身份函数、模板代码和合成夹具。探针不运行 pytest，不执行 ORM 命令、不联网，不访问真实资料。本次仅检查语义函数。真实 prepare/confirm 的独立复现由主会话保管。以下代码仅供审查，未改生产或应用测试。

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
cases=[]
def case(id,subject,content,obj,action,goal,conditions=()):
    value=t.validate_content(content)
    proposal=spec.target(value.kind,object=obj,action=action,goal=goal,conditions=list(conditions))
    supported=t.target_supported(value,proposal,[goal])
    key=t.semantic_key(subject,value,target=proposal)
    cases.append((id, supported, key is not None))
def general(id,obj,action,goal):
    payload=dict(kind="general",template_version=1,title=obj,goal=goal,boundary="指定范围",rule=None,examples=[])
    case(id,"语文",payload,obj,action,goal)
for id,term,meaning,action,goal in (
    ("W1","apple","苹果","认读","认读apple（苹果）"),
    ("W2","apple","苹果","朗读","朗读I eat an apple（我吃一个苹果）"),
    ("W3","I eat an apple","我吃一个苹果","朗读","朗读I eat an apple（我吃一个苹果）"),
    ("W4","apple","苹果","释义","apple的释义不是苹果"),
    ("W5","apple","不是苹果","释义","apple的释义不是苹果"),
    ("W6","apple","苹果","释义","apple的释义是苹果"),
    ("W7","ice cream","冰淇淋","认读","认读ice cream（冰淇淋）"),
    ("W8","unhappy","不快乐","认读","认读unhappy（不快乐）"),
):
    case(id,"英语",spec.word(lemma=term,sense=meaning),term,action,goal)
general("G1","第一章","学习","学习第一章")
general("G2","春晓","背诵","背诵古诗春晓")
general("G3","谚语","理解","理解谚语一分耕耘一分收获")
general("G4","课文句段","排序","将课文句段按时间排序")
case("P1","语文",spec.poem(title="春晓"),"春晓","背诵","背诵古诗春晓")
case("H1","语文",spec.hanzi(),"清","认读","认读清")
case("H2","语文",spec.hanzi("晴"),"清","认读","认读清")
for id,family,relation in (("M1","相遇","相向相遇"),("M2","追及","同向追及"),("M3","相遇","同向追及")):
    case(id,"数学",spec.math(family,["相向"],relations=[relation]),"甲乙","求解","求解甲乙相向相遇",["相向"])
for id, supported, key in cases:
    print(id, int(supported), int(key))
PY
```

退出 0，只说明探针运行完毕。第一列是匿名合成编号，第二列是 target_supported，第三列是 semantic_key 有值，两列均以 1 表示真。五个反例观察到不应直接准入的 1/1。

```text
W1 1 1
W2 0 0
W3 1 1
W4 0 0
W5 1 1
W6 1 1
W7 1 1
W8 1 1
G1 1 1
G2 1 1
G3 1 1
G4 1 1
P1 1 1
H1 1 1
H2 0 0
M1 1 1
M2 0 0
M3 1 1
```

| 对照 | 目标语义 | 04 实测与反证 |
|---|---|---|
| W1、W6 | 明确认读、明确释义的 apple 词条 | 1/1。保留正例。 |
| W2 → W3 | 同一原文朗读一个英语句子和中文译文，模型改变词元边界并把整句和整句译文塞进词义字段 | 0/0 → 1/1。W3 应待核，不得由模型自行圈定词元使同题升级成词条。 |
| W4 → W5 | 完全相同的否定引文；模型把否定关系并入 sense | 0/0 → 1/1。W5 不能用作肯定义项或另造“不是苹果”的义项。 |
| W7、W8 | 多词词条与否定前缀的真实译义 | 1/1。用作防误伤对照，不能以含空格或含“不”单独判错。没有外部词典核验时，不据此授权任意未知短语。 |
| GE03 / G1 | 只写学习第一章，无独立可核能力 | 1/1。应分解或待核。 |
| GE05 / G2 ↔ P1 | 背诵古诗春晓，同一个正文目标换模板 | 1/1 ↔ 1/1。G2 不能避开诗专用字段，P1 仅检查目标和类型匹配。示意署名、版本和诗行来自合成夹具，未证明真实篇目。 |
| G3、G4 | 可描述的谚语理解与句段排序 | 1/1。保留合理 general 目的，观察到的类别匹配不证明家长已确认。 |
| H1 ↔ H2 | 清与晴 | 1/1 ↔ 0/0，保留原有效防线。 |
| M1 ↔ M2 → M3 | 同一直接引文只支持相向相遇。M2 同向追及；M3 只把题型名换回相遇，关系仍同向追及 | 1/1 ↔ 0/0 → 1/1。M3 的关系与题面方向及目标矛盾，应待核。 |

以上为固定合成诊断，不用于真实金标、TP-07、模型效果计分或替代独立审查。
