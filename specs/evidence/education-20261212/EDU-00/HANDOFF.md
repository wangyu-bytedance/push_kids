# EDU-00 首轮交接 · EVD-EDU-00-02

2026-12-12 · R3 · 仅设计与既有行为 Baseline。接收方为 EDU-10 和主协调。**BLOCKED_CONTRACT_DETAIL_APPROVAL**。未冻结、未实施、未交付。

## 审查对象

- [EDU-00-SPEC-02](../../../active/EDU-00-CONTRACTS-AND-DATA.md) 及 [EDU-CONTRACTS-02 / ADR-EDU-00-02](../../../education/EDU-CONTRACTS-01.md) 均为 DRAFT。公共文件沿用 01 文件名。原 01 授权和未冻结的合同分别保存于 [Spec 原稿](EDU-00-SPEC-01.txt) 和 [合同原稿](EDU-CONTRACTS-01.txt)。原审批不传递给 02。
- [OpenAPI 3.1 / JSON Schema](EDU-CONTRACTS-02.openapi.json) 与[合成样例](examples-02.json) 是审议用数据。以合同 §8 路由表查操作和响应 DTO，§9 查字段级 ER。样例的 pass、fail 是结构期望，semantic 是待实施的业务反例。非真实金标，不抵扣 10 的合成集。
- 分支 codex/feat-001-kebiao-mcp，HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b。原 Spec 与合同已为未跟踪文件。首次观察原 Spec 424298b814625b6df8fa584c5b1d5e7a1f50f939dc3b33ad30aac33db0af8dcc，主范围状态说明被并行更新后，编辑前原文为 0744a0cc262b07d85376fb0c783b41eb89ddb5490a6b67a1eb383387cc049e14；保留后一版。动态工作区不能只用 HEAD 代表。第二轮基线核对 [47 个输入](baseline-02.sha256)。[交付文件及 SHA-256](SHA256SUMS) 按仓库根路径核对，不覆盖其他会话的当前状态。
- 注册模型 gpt-6.3-astra / high，速度未显式设置。未派子代理，未提交、推送、迁移、部署、上传或发布。token 明细不可见，收益 NOT_MEASURED。

## 01 → 02 及消费意见

| 交接方 | 本次具体决定、后续责任 |
|---|---|
| [01](../EDU-01/handoff-01.md) | 以 submission_media.id 与 sort_order、created_at、id 冻结实际提交画布。首次 locate 不让模型造宿主题键。100 节点含父题，作答另计，20 节点/片、20 小问、400 聚合前目标，超量续取或明确拆分。临时 checkpoint 留小引用。 |
| [02](../EDU-02/CONTENT-DESIGN-01.md) | 接纳六类语义、同题证据组、作品/内容/身份分版、中文词格、显式空格、未知原文待核及字词首录分组。按内容字节分片，旧题库超过 12 条等限制时不截断伪装。 |
| [03](../EDU-03/STAGES-AND-CASES-01.md) | D1–D9 按合同 §6、7、10。knowledge 拥有目录 port，禁止 agent_processing 反向引用进度包。仅实际书目行证实册次。宿主选择唯一父项，两次模型验证沿用既有 ADR。新发现工具与全册来源仍无实际准入，不可凭单课开通补录，03/10 补准入、隐私、工具和真实链证据。 |
| [04](../EDU-04/EVD-01.md) | 材料/提案/编辑三版本，各考点逐源绑定。首定义、确认已学分开，100 选择最多 5 个 20 项事务，逐项 ID 和跨操作同事件唯一键。逆序考点及描述式 6、7 分合加入反例。学习侧覆盖、commit_backfill、compensate_backfill 均由 04 持有，06 只写本域，旧 review.id 强制要求须在获批后改。 |
| [05](../EDU-05/EVD-05-BASELINE-01.md) | 同号不合并，逐题 subject，旧输入非空列在停旧写后兼容放宽，正式题科目仍必填。保留原答、标记、订正、参考和首错独立角色。答案对但过程错只待核。不得扩大 assisted 权限，不改 3B。 |
| [06](../EDU-06/EVD-06-BASELINE-01.md) | 只对可靠目录且严格早于已确认进度的原子条目去重。覆盖版本和选择摘要，操作重放先于自身写入导致的过期。101 项前 100 提交后只签剩 1 项。单次凭据同键重建，不并存两份。无排期回执和撤销保护分开。 |
| [07 / 08](../EDU-07/SHARED-UI-01.md) | 以授权后的字段、题源、内容片和真实收据分页，不将整批结果注入页面。两端各自 DREV 必须获批，本轮不动界面。 |
| [10](../EDU-10/EVD-10-BASELINE-01.md) | 0035 精确 readiness 兼容、旧 writer 与 worker 停写、影子回放、共享媒体和清理验证。键二进制比较、旧 source_item_key 取 64 位摘要，重放选择按原 key_version 和不可变选择行重建。10-TP-04 规模保持，预算不得降级。 |

## 待确认和接线

1. 主协调统一提交 02、合同、ADR 和新增 DTO 归属，更新总索引与消费 Spec 前置引用。00 暂不动其他 Spec、索引和注册表。获批前不得生成生产 contracts.py 或迁移。本轮只写自身 Spec、公共合同和本目录。
2. 10 牵头明确各域 router/model 与测试路径、幂等索引和受限登记接口、密钥版本管理、platform/database.py、migrations/env.py、data_management/worker.py、公共 pipeline、stage_provider 和客户端接线。必要时修订 03 的 MCP 适配、04 的覆盖时钟与补偿权限、05/06 的旧读与清理以及受影响的历史/计划/报表读路径。相关 owner 未获得明确修订批准前不实施。真实来源不齐、密钥生命周期不明、覆盖版本未覆盖全部写入或后用保护不完备时分别关闭相应写入。
3. 00/10 尚需确认合同 §7 费用与时延提案、模型单价及计费授权。原教材 15 秒、6 查询、2 模型查证、256 KiB/16 KiB 不放宽。真实 66 图、受控金标、三轮基线及候选、真实供应商和上下文兼容均 NOT_RUN，沿用 EDU-CORE-TEST-01 门槛。
4. 现状核对发现旧批单科、旧 20 槽、旧身份反例、review.id 必填、缺完整目录及既有 0035 严格检查均与新目标有差距。以草案明确区分，未把新目标写成事实。10 后续按已验证实现替换 FEAT-001 的录入/来源/编辑、014 的排期与题单边界、016 的媒体坐标、017 的逐题与作答，核对 FEAT-005/006、Behavior Catalog、Architecture、UI-001/019、API、部署与恢复文档。未触及生产代码或当前事实，无新增代码与当前正文冲突。Spec 留 active。

## 已执行与未执行

| 命令或对象 | 退出与观察 |
|---|---|
| `uv run --no-sync pytest tests/contract/test_api_contract.py tests/unit/test_knowledge_identity.py tests/unit/test_pagination.py tests/unit/test_mistake_policy.py tests/unit/test_assisted_mistake_check.py -q` | 两次退出 0，均 38 passed、1 warning，4.40 / 4.07 秒。FastAPI TestClient 的 httpx 弃用警告。测试应用为内存 SQLite、临时媒体、测试 provider。 |
| `uv run --no-sync python tools/check_architecture.py` | 两次观察 ARCHITECTURE_VALID，第二次连同测试退出 0，5 policies / 255 modules。仅覆盖当前源树。 |
| `shasum -a 256 -c specs/evidence/education-20261212/EDU-00/baseline-02.sha256` | 退出 0，47 个输入匹配第二次运行前快照。 |
| 草案校验，见下方 | 项目及系统 Python 的 jsonschema 导入均退出 1，改用 uv --no-project 临时环境，不改依赖。首次 openapi_spec_validator CLI 退出 2，逐 schema 诊断退出 1，定位 Point、BackfillCandidate、CoverageRequest、BackfillChunk 四处错误字符串引用。改为 $ref 后复验退出 0。45 路径、47 操作、118 个 Schema，27 条合法及 18 条非法符合预期。12 条业务反例未运行。 |
| 新行为、独立 Review、真实链 | 00-TP-01..05 产品均 NOT_RUN。无生产实现，不制造 Red。现有 DAG 和文档校验不能代替跨域测试。新行为、迁移、MySQL、性能、全量 pytest、Ruff、mypy、npm、设计/原生、云端、独立 critical_reviewer 尚未执行，待具体批准、实现与对应环境。 |

## 草案复验命令

```bash
uv run --no-project --with 'openapi-spec-validator==0.7.2' --with 'jsonschema==4.25.1' python - <<'PY'
import json,re
from pathlib import Path
from jsonschema import Draft202012Validator as V, FormatChecker
from openapi_spec_validator import validate
p=Path("specs/evidence/education-20261212/EDU-00")
doc=json.loads((p/"EDU-CONTRACTS-02.openapi.json").read_text())
cases=json.loads((p/"examples-02.json").read_text())
md=Path("specs/education/EDU-CONTRACTS-01.md").read_text()
validate(doc)
schemas=doc["components"]["schemas"]
for name,schema in schemas.items():
    V.check_schema(schema)
    if schema.get("type")=="object":
        assert schema.get("additionalProperties") is False and set(schema["required"])<=set(schema["properties"]),name
operations=set()
for path,methods in doc["paths"].items():
    for method,op in methods.items():
        route=method.upper()+" "+path.split("/education")[1]
        assert route in md and op["operationId"] not in operations,route
        operations.add(op["operationId"])
        assert method=="get" or "Idempotency-Key" in [a["name"] for a in op["parameters"]]
for name in re.findall(r'"\$ref": "#/components/schemas/(.*?)"',json.dumps(doc)):
    assert name in schemas,name
for bucket in ["pass","fail"]:
    for j,x in enumerate(cases[bucket]):
        v=V({"components":doc["components"],"$ref":"#/components/schemas/"+x["schema"]},format_checker=FormatChecker())
        errors=list(v.iter_errors(x["data"]))
        assert bool(errors)==(bucket=="fail"),(bucket,j,x["schema"],[e.message[:100] for e in errors])
        size=len(json.dumps({"schema_version":"edu.2","data":x["data"]},ensure_ascii=False,separators=(",",":")).encode())
        assert size<=65536
print("paths",len(doc["paths"]),"operations",len(operations),"schemas",len(schemas),"allow",len(cases["pass"]),"deny",len(cases["fail"]),"semantic NOT_RUN",len(cases["semantic"]))
PY
```
