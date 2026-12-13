---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: baseline
owner: EDU-02
---

# EDU-02 首轮基线与接线交接

- Evidence ID: EVD-02-BASELINE-01
- Requirement / acceptance: [EDU-02-SPEC-02](../../../active/EDU-02-TYPED-KNOWLEDGE-CONTENT.md) §9、§11–12、§16。仅记录已有行为与准备工作。新能力 02-TP-01..07 均未运行。
- spec_revision: EDU-02-SPEC-02 · EDU-MP-ARCH-01 · EDU-CONTRACTS-01 DRAFT · EDU-CORE-TEST-01 / EDU-CORE-CASESET-01 · DREV N/A。
- subject_revision: `codex/feat-001-kebiao-mcp` @ `25412ff2605562e52ea65b0aff6e299669c12f8b` 加本地改动。[70 个相关文件与 SHA-256](BASELINE-01.sha256) 清单摘要 `34e7add2cdc565b3b14c032e6ada26c38f14eb6bd007c6266cc9defc7394c178`。Spec 记录更新前 SHA-256 `3d771a8141a44b9ac194f7e16cdd4a9f5544e050b77239a0acb4e18a93b85b01`，仅补就绪与证据记录，更新后摘要在清单。清单不含本 EVD 自身。
- result: passed（仅两组旧行为 Baseline 的已执行项及文件摘要比对，两项条件跳过）。新增功能、模型效果、业务验收均无通过结论。
- 运行环境为本地 Python 3.12.11、uv 0.9.18、pytest 8.4.2、SQLite 3.50.4、SQLAlchemy 2.0.52、Pydantic 2.13.5。内存或临时 SQLite，迁移只在临时目录旧库回放。未访问生产库或调用真实模型。
- [注册表](../../../education/EDU-SESSION-REGISTRY-01.json)记录 EDU-02 为 gpt-6.3-astra / high，速度未指定。未派子代理，token 明细不可用，收益 NOT_MEASURED。

## 交付物与依赖

| 产物 | 用法 |
|---|---|
| [六类规则及合同需求](CONTENT-DESIGN-01.md) | 00 核对字段、签名、版本、来源、旧读、有序表和容量。含在编 OpenAPI 的单点观察，不能当冻结版本。 |
| [52 组合成输入对](SYNTHETIC-PAIRS-01.tsv) | 45 组六类内容、7 组有序表。供后续可失败测试及 10 选材，不属于已执行的合成材料或真实金标。 |
| [待独立复核的标注规范](ANNOTATION-GUIDE-01.md) | K-01..10、P-01..04、H-01..04、B-06 共 19 组核对要求，含跨域相邻例。 |

本轮只在本目录和自己的 Spec 记录准备结果，无生产实现、测试修改、持久化边界或共享文档改动。并行 UI04 后端改动按实测内容绑定到清单，FEAT-001 已有本地 UI-INTERACTION-04-BACKEND 增量。清单仅标识观察时版本，不表示其他会话的交付状态。

## Baseline 实测

A · 2026-12-12 22:12:10–22:13:37 +0800，旧身份、复习材料、历史回放、题单及错题复习。退出 0，144 passed、2 skipped、1 warning，pytest 用时 57.54s。跳过项为 test_old_two_material_draft_retains_each_parent_edited_source 的 bank-off 下 current-edit、stale-edit 两参数，按既有 fixture 要求需要开启题库。警告为 Starlette TestClient 的 httpx 弃用提示。

```bash
uv run --no-sync pytest -p no:cacheprovider tests/unit/test_knowledge_identity.py tests/unit/test_review_material_provider.py tests/unit/test_review_worksheet_selection.py tests/integration/test_canonical_knowledge_intake.py tests/integration/test_math_decomposition_identity.py tests/integration/test_review_materials.py tests/integration/test_historical_review_materials.py tests/integration/test_review_worksheets.py tests/integration/test_mistake_review.py -q
```

B · 22:13:45–22:14:18 +0800，REG-20261212-INTAKE-IDENTITY 指定五文件与私有教材定义。退出 0，97 passed、54 warnings，pytest 用时 21.79s。1 项同类 TestClient 警告，12 项 date、41 项 datetime 适配器弃用提示。与 A 的 test_knowledge_identity 和 test_canonical_knowledge_intake 重叠，不相加。两次首跑均无失败，无重试。

```bash
uv run --no-sync pytest -p no:cacheprovider -q -rs tests/integration/test_intake_guards.py tests/integration/test_canonical_knowledge_intake.py tests/integration/test_knowledge_catalog.py tests/integration/test_canonical_knowledge_migration.py tests/unit/test_knowledge_identity.py tests/integration/test_textbook_definitions.py
```

两组运行前后各自摘要一致。A 共 267 个文件，摘要 `529e3324514e943b1f707aa1c48a0f21e44ad8905bcd4b4cb02fec23321a50b0`。B 共 264 个，摘要 `a3250cf2084c2dbc41bd2f4db042ef60946eabac7768329e0ffc32b68c1cd168`。按下列脚本复算 A，B 将其测试路径换成 B 命令中六个文件。该范围绑定后端 Python、所选测试和依赖文件，未绑定整座工作区。

```bash
python3 - <<'PY'
import hashlib,json,pathlib
p=pathlib.Path
paths=set(p('apps/api/src/push_kids').rglob('*.py'))
paths.update(p(s) for s in 'tests/conftest.py tests/unit/test_knowledge_identity.py tests/unit/test_review_material_provider.py tests/unit/test_review_worksheet_selection.py tests/integration/test_canonical_knowledge_intake.py tests/integration/test_math_decomposition_identity.py tests/integration/test_review_materials.py tests/integration/test_historical_review_materials.py tests/integration/test_review_worksheets.py tests/integration/test_mistake_review.py pyproject.toml uv.lock'.split())
d={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(paths)}
print(len(d), hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':')).encode()).hexdigest())
PY
```

## 只读输入和预算核对

本地资产索引与 66 个图像输入摘要逐项相符，退出 0。分组为新语文 2、PDF 页图 4、历史语文 27、英语讲义 12、英语词句 3、历史数学 16、新数学 2。登记状态全部 PENDING_HUMAN_LABEL。未读取图像内容作金标，未把非独立别名、PDF 原件加入分母。仅输出计数。

```bash
python3 - <<'PY'
import collections,hashlib,json,pathlib
p=pathlib.Path
sha=lambda f:hashlib.sha256(p(f).read_bytes()).hexdigest()
r=json.loads(p('specs/references/education-20261212/CORE-CASE-ASSETS.json').read_text())
m=r['local_manifest_path']
assert sha(m)==r['local_manifest_sha256']
a=json.loads(p(m).read_text())
files={x['asset_id']:x for x in a['assets']}
assert len(files)==len(a['assets'])==len(r['assets'])==66
assert len(set(x['asset_id'] for x in r['assets']))==66
assert len(set(x['sha256'] for x in r['assets']))==66
for x in r['assets']:
 f=files[x['asset_id']]
 assert sha(f['path'])==x['sha256']==f['sha256'],x['asset_id']
print('input hashes:',len(files),collections.Counter(i.rsplit('-',1)[0] for i in files))
print('gold:',collections.Counter(x['gold_status'] for x in r['assets']))
PY
```

读取 00 中间稿核算诗行预算，退出 0。观察摘要见设计建议，结果 80、300、72000、96000、0。该计算只反映各字段单独上限，不能证明实际端点会发超限响应。

```bash
python3 - <<'PY'
import json,hashlib,pathlib
raw=pathlib.Path('specs/evidence/education-20261212/EDU-00/EDU-CONTRACTS-02.openapi.json').read_bytes()
print(hashlib.sha256(raw).hexdigest())
s=json.loads(raw)['components']['schemas']
lines=s['Poem']['properties']['lines']
n=lines['maxItems']
width=lines['items']['properties']['text']['maxLength']
print(n,width,n*width*len('甲'.encode()),n*width*len('𠀀'.encode()),s['Point']['properties']['source_ids']['minItems'])
PY
```

文档核对使用下列命令。首次摘要比对退出 0，链接检查退出 1，失败位置为 Spec 指向尚未落盘的本 EVD。补齐文件后复查，摘要和结构检查均退出 0，覆盖 70 个文件、52 组对照、19 组核对要求和 26 条本地链接。此过程不计作行为 Red。

```bash
shasum -a 256 --check --quiet specs/evidence/education-20261212/EDU-02/BASELINE-01.sha256
python3 - <<'PY'
import csv,re,collections
from pathlib import Path
d=Path('specs/evidence/education-20261212/EDU-02')
rows=list(csv.DictReader((d/'SYNTHETIC-PAIRS-01.tsv').open(),delimiter='\t'))
assert all(len(r)==7 and all(r.values()) and None not in r for r in rows)
assert len({r['case'] for r in rows})==len(rows)==52
assert {r['tp'] for r in rows}=={f'{i:02}' for i in range(1,7)}
assert {r['template'] for r in rows}==set('hanzi word poem sentence math general collection'.split())
guide=(d/'ANNOTATION-GUIDE-01.md').read_text()
expected={f'{prefix}-{n:02}' for prefix,size in [('K',10),('P',4),('H',4)] for n in range(1,size+1)}|{'B-06'}
assert collections.Counter(re.findall(r'^\| ([KPHB]-\d{2}) \|',guide,re.M))==collections.Counter(expected)
count=0
for f in [Path('specs/active/EDU-02-TYPED-KNOWLEDGE-CONTENT.md'),*d.glob('*.md')]:
 s=f.read_text()
 assert not any(line.rstrip()!=line for line in s.splitlines()),f
 for href in re.findall(r'\]\(([^)]+)\)',s):
  if '://' not in href and not href.startswith('#'):
   assert (f.parent/href.split('#')[0]).exists(),(f,href)
   count+=1
print(len(rows),len(expected),count)
PY
```

## 未运行、恢复与事实合并

| 测试点或门禁 | 当前状态与恢复条件 |
|---|---|
| 02-TP-01、02、03、04 | NOT_RUN。00 确认并获批六类字段、来源与身份映射后，02 将合成对照转为 tests/unit/test_knowledge_content_templates.py，先观察真实行为差异。 |
| 02-TP-05 | NOT_RUN。00 冻结 ER 和事务约束，02 提供 content_models.py、ordered_collections.py 与 tests/integration/test_ordered_knowledge_collections.py，10 执行唯一迁移与注册，04 持有确认事务。隔离 SQLite、新有序表 MySQL 5.7 并发、执行计划、删除回退和字节预算均待测。 |
| 02-TP-06 | NOT_RUN。旧题库基线不能证明新适配。待确认未知版本安全摘要、能力降级及超限处理，再由 02 在 review_material_contracts.py 适配并交 10 回放。禁止在读路径修改旧材料。 |
| 02-TP-07 | BLOCKED，真实运行 NOT_RUN。缺完整人工标注、独立内容复核、文档族与盲测划分、真实宿主版本和成本预算。10 统筹固定/真实两层及基线和候选各三次。 |
| Red / Green / Refactor | NOT_RUN / NOT_RUN / N/A。没有新增可执行行为，不以缺导入充当失败。全量 pytest、静态、架构、前端与原生检查未运行，本轮范围为准备材料和旧后端定向测试。 |
| R2 独立评审及发布 | NOT_RUN。实施后固定完整快照交新上下文只读评审。未授权云交付、生产迁库、小程序上传、提审及发布，Spec 保持 APPROVED / BLOCKED_CONTRACT，位于 specs/active。 |

10 请汇总交 00 确认跨页联合证据、中文词格与字身份、无完整答案的句诗任务、语义键兼容、题库 12/目录 20 差异和有序成员去重。03/04/05 复用已核内容语义，07/08 单独按权限消费。若输入过期、跨家庭/孩子、来源冲突或重放不一致，须断言无新增正式记录、错误关联、媒体泄露或排期变化。迁移和回退归 10，不删除既有数据。

核对 FEAT-001/014/017、BHV-003/004/005/014/022/032/047 和现有架构责任后，本次无运行时差异需要合入，未发现本切片新增的代码与文档冲突。后续由协调方用验证后的类型、内容和顺序事实替换 FEAT-001 的受控类型范围及 Architecture 对应段落，核对 FEAT-014 题单与反馈保持、FEAT-017 作答与学习分离及有关 Behavior。UI、API、发布正文随实际交付范围核对，本次不更新。
