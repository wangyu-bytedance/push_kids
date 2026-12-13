# AI-REFERENCE-SPEC-01 只读设计证据

R0 链接修正，2026-12-12。独立设计核对后仅把 Spec 中 FEAT-017 的相对路径改为从五层子目录返回仓库根。原设计清单 SHA-256 `acee675a4a6bccf2430fa7bd9a3b4d4861f86794a846b2a7e52a5563c9ecabec` 及两份修改前文字保全在 reviewed-r1，另两项 JSON 和基线不变。新旧 Spec 去掉这一级路径差后应逐字相同。无语义、ER 或批准状态变化。

日期 2026-12-12，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`，未实施。路径见[24 项清单](baseline-ai-reference.sha256)。

- `rg -n 'result_json|expected|explanation' apps/api/src/push_kids/mistakes` 和 `rg -n 'ai_reference|FieldRole|verified_reference' apps/api/src/push_kids/{material_analysis,mistakes}` exit 0。原材料与独立核验、按次结果与批次容器差异见[Spec §1](AI-REFERENCE-SPEC-01.md)。原 assisted._persist 阈值 65536 与 MySQL TEXT 上限 65535 存在一字节差异，不能作为新载体预算。原 queries._decision_metadata 按 attempt_id 读 entries，sources.detach 依赖其 pages、number 与 question_id。旧写守卫不自动隔离旧读。
- 逐段核对 05 主路径和权限、08 既有角色读、10 现行迁移及 platform/database.py。0036 已有表，0037 为当前单头。仅证实脚本结构，未运行迁移。第一次清单核验 exit 0，随后仅 05 活动 Spec 从 a37e7a8f 漂移，exit 1。复读 §9 与结果语义后登记 20bfcbf2。实施前须重核各 owner 版本。
- 下列合成演算 exit 0。2 正、10 反，双字段与冻结 FieldValue 形状相容。ASCII、中文、四字节字符各 500 时单行紧凑 JSON 为 1032 / 3032 / 4032 B，字段封套为 1144 / 3144 / 4144 B。加 item_id 和 attempt_id 两个满长键后，20 / 21 / 100 条中文分别 62693 / 65827 / 313413 B，四字节字符分别 82693 / 86827 / 413413 B。实际输入另含其他冻结数据。旧详情整包须实测。反例中的 JSON null 指列内文本 null，SQL NULL 单独允许。
- 语义、数据库、权限、事务、原生、真实核验、独立实现 Review 与交付均 NOT_RUN。未修改其他 owner 或用户界面。

```bash
uv run --offline --no-project --with 'jsonschema==4.25.1' python - <<'PY'
from pathlib import Path
import json
from jsonschema import Draft202012Validator as V
d=Path('specs/evidence/education-20261212/EDU-00/ai-reference-01')
data=json.loads((d/'ai-reference-01.delta.json').read_bytes())
a=json.loads((d.parent/'EDU-CONTRACTS-02.openapi.json').read_bytes())
field=V({'components':a['components'],'$ref':'#/components/schemas/FieldValue'})
pair=V(data['non_null_schema'])
def size(x):
    return len(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())
assert all(pair.is_valid(x) for x in data['pass'])
assert not any(pair.is_valid(x) for x in data['fail'])
assert field.is_valid(data['field_value'])
print('pass/fail',len(data['pass']),len(data['fail']))
for char in ('A','甲','𠀀'):
    v=dict(expected=char*500,explanation=char*500)
    f=dict(data['field_value'],value=dict(status='present',text=v['expected']+'\n'+v['explanation']))
    assert pair.is_valid(v) and field.is_valid(f)
    print('pair/response',size(v),size(dict(schema_version='edu.2',data=f)))
    print('entries 20,21,100',*[size(dict(entries=[dict(v,item_id=str(i).zfill(36),attempt_id=str(i).zfill(36)) for i in range(n)])) for n in (20,21,100)])
PY
```
