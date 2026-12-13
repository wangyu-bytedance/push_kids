---
created: "2026-12-12"
updated: "2026-12-12"
type: evidence
status: draft
owner: EDU-01
---

# EDU-01 首轮发现、既有行为 Baseline 和合成场景

- Evidence ID: EVD-20261212-EDU-01-BASELINE-01
- Requirement / acceptance: [EDU-01](../../../active/EDU-01-QUESTION-SEGMENTATION.md) §9、01-TP-01..07；[执行记录](../../../education/EDU-SESSION-EXECUTION-20261212.md)；[测试附件](../../../education/EDU-CORE-SKILL-TEST-PLAN-01.md)。
- spec_revision: EDU-01-SPEC-02，EDU-MP-PLAN-02，EDU-MP-ARCH-01，EDU-CORE-TEST-01，EDU-CORE-CASESET-01。EDU-CONTRACTS-01 DRAFT，DREV 不适用本会话。
- subject_revision: 分支 `codex/feat-001-kebiao-mcp`，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`，工作区选定路径见 [100 项 SHA-256](baseline-01.sha256)，清单 SHA-256 `95c076441125390621574fd4c880338da0eed572b9bfbd68f7d081d61ea8bd62`。含未跟踪的批准稿、并行依赖及本次夹具和交接。发现快照不作为独立 Review 或发布版本。
- 方法/命令: 下列 Bash 命令在仓库根目录运行。2026-12-12 上海约 22:12 开始测试。uv 0.9.18，Python 3.12.11，pytest 8.4.2，SQLite 3.50.4，SQLAlchemy 2.0.52，Node v22.22.0。tests/conftest.py 使用内存 SQLite、临时媒体目录、测试 provider 和进程内 TestClient。云媒体用 FakeWeChatCloudMediaStore。未连接生产数据、真实模型或云媒体。
- result: failed（前端组合首跑 4 项失败，复跑同样失败）。后端两组 passed，真实资产文件核对和合成向量校验 passed。EDU 新行为 not_run。
- 会话: [注册表](../../../education/EDU-SESSION-REGISTRY-01.json) EDU-01 为 gpt-6.3-astra / high，速度未显式指定。未派子代理。缓存/非缓存输入和输出用量未提供，收益 NOT_MEASURED。

## Scope and output

[接线与合同输入](handoff-01.md) · [匿名场景](synthetic-01.json)。本次只写本证据目录。当前批准 Spec 保留 active / APPROVED / BLOCKED_CONTRACT。Spec §16 NOT_RUN 是写稿时状态，以下补充其后的本地旧行为 Baseline。没有修改产品、测试文件、已批准门槛、金标或其他会话文件。

### A · 既有后端行为

```bash
uv run --no-sync pytest -p no:cacheprovider -q tests/unit/test_{staged_analysis,assisted_mistake_check,provider_evidence}.py tests/integration/test_{job_lifecycle,analysis_checkpoints,worker_resilience,automatic_intake,intake_guards,mistake_assisted,mistake_notebook,assisted_worker,learning_flow,ai_analysis_reliability}.py
uv run --no-sync pytest -p no:cacheprovider -q tests/integration/test_cloud_runtime.py::test_cloud_photo_ticket_upload_claim_and_finalize tests/integration/test_cloud_runtime.py::test_cloud_claim_rejects_metadata_owned_by_another_user tests/integration/test_mistake_cloud.py tests/integration/test_multi_child_profiles.py::test_archived_profile_finishes_work_that_started_before_archiving
```

- 首条 exit 0，239 passed，56.38 秒。覆盖旧材料并发/跨页补充、重复来源、无效引用、容量与过期、租约接管和迟到、手动接管、自动录入守卫、指定/辅助错题和反馈。
- 第二条 exit 0，4 passed，1.24 秒。补充预签上传/领取/结束、错误所有者拒绝、错题私有图片和归档前在途操作。两条各 1 个 Starlette TestClient httpx 弃用警告。没有后端重跑。

### B · 前端旧入口与共享工作区差异

```bash
set -o pipefail
node --test tests/frontend/{learning-photo-crop,submission-materials,manual-analysis,mistake-notebook,ai-mistake-check,automatic-intake,media-preview}.test.js | grep -E '^(not ok|# (tests|pass|fail|cancelled|skipped|todo|duration)|  (error|location|failureType))'
node --test tests/frontend/{ai-mistake-check,automatic-intake}.test.js | grep -E '^not ok|^    [+-] |^  (expected|actual):|^# (tests|pass|fail|skipped)'
node --test tests/frontend/{learning-photo-crop,submission-materials,manual-analysis,mistake-notebook,media-preview}.test.js | grep -E '^not ok|^# (tests|pass|fail|skipped)'
```

首跑 exit 1，45/49 通过、4 失败、0 跳过。两文件定向复跑 exit 1，10/14 通过，相同四项失败。其余五文件独立复跑 exit 0，35/35 通过。复跑不增加独立用例数。失败在本轮前已有的未提交 UI04 断言，`git diff --stat -- tests/frontend/ai-mistake-check.test.js tests/frontend/automatic-intake.test.js` 显示共 95 新增、3 删除。启动时 records 对应实现未跟进，留 UI04 owner 复验。

| 首败位置 | 预期与实测（时间均为测试固定 UTC） |
|---|---|
| ai-mistake-check.test.js:55 | 预期页内读取指定作答，实际 records/mistakes.js:207 导航至详情页 |
| ai-mistake-check.test.js:88 | 首次提交预期 15:59:27，实际 15:59:00。records/mistakes.js:274 使用 mTime |
| automatic-intake.test.js:80 | 跨午夜提交预期 16:01:23，实际 15:58:00。records/index.js:377 从表单日期时间生成 |
| automatic-intake.test.js:94 | 首次提交预期 15:59:12，实际 15:59:00。首断言失败，不能推断后续重试键断言结果 |

### C · 受控库外文件核对

```bash
python3 - <<'PY'
from pathlib import Path
import hashlib,json
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
r=json.loads(Path('specs/references/education-20261212/CORE-CASE-ASSETS.json').read_bytes())
assert digest(r['local_manifest_path'])==r['local_manifest_sha256']
m=json.loads(Path(r['local_manifest_path']).read_bytes())
a={x['asset_id']:x['sha256'] for x in r['assets']}
assert len(a)==len(m['assets'])==len(set(a.values()))==66
assert set(a)=={x['asset_id'] for x in m['assets']}
for x in m['assets']:
 assert digest(x['path'])==x['sha256']==a[x['asset_id']], x['asset_id']
print('66 registered inputs match. PDF source hash matches:',digest(m['pdf']['path'])==r['pdf_source']['sha256'])
print('Historical aliases present/hash matched:',sum(Path(x['path']).is_file() and digest(x['path'])==x['sha256'] for x in m['historical_aliases']))
PY
```

exit 0。受控本地清单与登记摘要一致，66 个输入及 PDF 源哈希相符，两份历史别名存在且各自哈希相符。只读字节核验，没有独立重判像素重复、人工题目金标或模型效果。历史别名不计新增输入。

### D · 合成材料结构和算术自检

```bash
uv run --no-sync python - <<'PY'
from pathlib import Path
from fractions import Fraction
import json
d=json.loads(Path('specs/evidence/education-20261212/EDU-01/synthetic-01.json').read_bytes())
p,c,g=d['pages'],d['checks'],d['geometry']
assert len(set(t[0] for t in c))==len(c)==19
assert all(1<=len(seq)<=9 and set(seq)<=p.keys() for _,seq,_,_ in c)
assert {f'{s}-{n:02d}' for s,ns in [('K',[1,7]),('P',range(1,5)),('M',range(3,7)),('B',range(1,5))] for n in ns}<={row[2] for row in c}
assert [len(line.split('｜')) for line in p['C'][1:]]==[5]*4 and p['D'][1].count('(')==5
assert [len(line.split('｜')) for line in [p['E'][1],*p['F'][:2]]]==[4,4,4]
for images,n,parts,extra in d['flat_capacity']:
 assert 1<=images<=9 and sum(parts)==min(n,100) and max(parts)<=20 and min(parts)>0 and sum(parts)+extra==n
for groups,n,extra in d['target_capacity']:
 assert sum(k*v for k,v in groups)==n and max(n-400,0)==extra
x,y,w,h=g['legacy_xywh']
assert [k*1000 for k in (x,y,x+w,y+h)]==g['submitted_per_mille_ltrb']
W,H=g['submitted_pixels']
expected=g['submitted_pixel_ltrb']
assert [x*W,y*H,(x+w)*W,(y+h)*H]==expected
l,t,r,b=g['provider_crop_pixel_ltrb']
sw,sh=g['crop_scaled_pixels_before_rotation']
assert [sh,sw]==g['after_clockwise_90_pixels']
a,u,z,v=g['after_clockwise_90_pixel_ltrb']
assert [l+u*(r-l)/sw,t+(sh-z)*(b-t)/sh,l+v*(r-l)/sw,t+(sh-a)*(b-t)/sh]==expected
for box in g['reject_per_mille_ltrb']:
 a,b,c1,d1=box
 assert not (all(type(i) is int for i in box) and 0<=a<c1<=1000 and 0<=b<d1<=1000)
def area(box):
 a,b,c1,d1=box
 return {(x,y) for x in range(a,c1) for y in range(b,d1)}
A=area(g['iou_reference'])
for b,val in g['iou_pairs']:
 B=area(b)
 assert Fraction(len(A&B),len(A|B))==Fraction(str(val))
print('19 scenarios, 6 flat batches, 5 target sets, geometry and IoU arithmetic verified')
PY
```

exit 0。19 条场景、6 组无父子层级题量、5 组目标量；坐标逆算、无效向量和 IoU 临界值通过数据自检。未调用产品分题、生成图片或执行原生回看，不能由此推断新功能通过。

## Coding slice

- 01-TP-06 的旧行为基线见 A/B，有前端失败。完整旧兼容与无框 legacy 仍 NOT_RUN。01-TP-01..05 及 07 仅设计了行为观察和反例，均 NOT_RUN。
- Red/Green/Refactor 验证 NOT_RUN。00 尚未冻结并获批题键、坐标、路由、版本、分片及字段级 ER。未创建生产边界或新用例，未运行 `uv run pytest tests/unit/test_question_segmentation.py tests/integration/test_material_analysis.py -q`。不以旧 UI 失败或不存在的测试文件冒充 Red。
- 新结构的 MySQL 5.7、SQLite 查询计划和迁移，实际模型/MCP 各三次、双端原生、真机、成本与效果均 NOT_RUN。依赖 00、10、07/08、独立金标和文档族冻结。全库静态、全量测试、架构与设计门禁未跑，本轮无生产或 UI 实现。未做独立 Review、提交、发布、上传或云迁移。
- 事实核对覆盖 FEAT-001/016/017、Behavior Catalog、Architecture、UI-001/019、测试策略和发布文档。现行直接提取、裁剪后上传、单科错题与目标存在明确差距，见交接。FEAT-001 已含 UI04 后端增量。Spec §1 的 Readings 由 mistake_extraction 引用，实际定义在 mistake_evidence。未发现本轮新增产品与现状正文冲突。共享事实由协调者按实施版本更新。
- 并行变更记录：首跑前总方案 SHA 为 `a9900abc3f1fcd8cb2b7be20b7adf62116f4f4eedc254e0dfaeba8103a967ad0`，测试附件为 `6f9278ce963f445e8f870eeef04baf2d44ad3dd0abacdd6812fe3a04fa1e9963`；运行期间协调者更新文字。清单保留复核后的两份哈希。批准的分题门槛以 EDU-CORE-TEST-01 §9 为准。已比对的相关产品与所跑测试路径在首轮前后哈希一致。
- `git branch --show-current`、`git rev-parse HEAD`、`git diff --check -- apps/api/src/push_kids/agent_processing/{pipeline,worker,checkpoints}.py` 和 `shasum -a 256 -c specs/evidence/education-20261212/EDU-01/baseline-01.sha256` 均 exit 0，清单初验 100/100。发现时未找到 tests/integration/conftest.py，已核实共用 tests/conftest.py。后续实现须重取快照，独立只读 Review，完成交付前保持 active。
