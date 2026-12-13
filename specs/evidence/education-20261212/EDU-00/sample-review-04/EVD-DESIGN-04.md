# 连续取材 · 只读设计证据

日期 2026-12-12，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`，DRAFT，未批准或实施。独立于 03 实现复评。

- `rg -n 'sample_entries\(' apps tests` exit 0，仅 knowledge/ordered_collections.py 定义与 tests/integration/test_ordered_knowledge_collections.py 调用。查阅[基线](baseline-04.sha256)中 22 项和 02 EVD 的责任段，确认已有重放函数、旧题单的限制及登记能力，见[设计表](EDU-00-SPEC-04.md)。初次摘要清单生成后 02 活动 Spec 由其他会话更新，复核 exit 1，仅该路径变化，原摘要 88a8010db8431dbc8d62de32b5905ede65d4364f53f04ecb52569cf9aea9cdd7。重读 §1、§9、§16，缺口仍在，候选基线以复核后的文件为准。
- 下方纯结构检查 exit 0。合并冻结 03 所用历史原件后只追加 1 路径、1 操作、3 公开结构，共 47/49/127，通过 OpenAPI 3.1 检查。2 个内部结构仅在验证私有形状时合入。6 个正例、16 个反例符合 JSON Schema 预期。另 4 个跨字段反例仅证实形状可通过，业务拒绝 **NOT_RUN**。20 项、120 个四字节字符名称、最长 ID 的紧凑 UTF-8 合成成功封套 12832 字节，内部绑定 5697 字节。这是序列化演算，不证明持久化或 SQL 性能。
- 以 `shasum -a 256 -c` 核验基线及候选文件。运行时、数据库、迁移、限流、清理、原生、真实材料、实施评审、生产发布均未运行。无 Red，因为本轮无实施。禁止据此开通能力。

```bash
uv run --no-project --offline --with 'openapi-spec-validator==0.7.2' --with 'jsonschema==4.25.1' python - <<'PY'
from pathlib import Path
import runpy,json,hashlib
D=Path('specs/evidence/education-20261212/EDU-00/sample-review-04')
ctx=runpy.run_path(str(D.parent/'verify_delta_03.py'))
doc,valid=ctx['doc'],ctx['valid']
delta=json.loads((D/'sample-04.delta.json').read_bytes())
assert hashlib.sha256((D.parent/'FROZEN-03.sha256').read_bytes()).hexdigest()==delta['base_frozen_sha256']
schemas=doc['components']['schemas']
for target,src in [(schemas,delta['schemas']),(doc['paths'],delta['paths'])]:
    assert target.keys().isdisjoint(src)
    target.update(src)
doc['info']['version']=delta['version']
ctx['validate'](doc)
print('DRAFT 04 paths, operations, public schemas:',len(doc['paths']),sum(map(len,doc['paths'].values())),len(schemas))
assert schemas.keys().isdisjoint(delta['internal'])
schemas.update(delta['internal'])
data=json.loads((D/'examples-04.json').read_bytes())
for label,ok in [('pass',True),('fail',False)]:
    for i,(key,payload) in enumerate(data[label]):
        assert valid(key,payload)==ok,(label,i)
    print(label,len(data[label]))
for reason,obj in data['semantic_reject']:
    assert valid('StoredReviewSample',obj)
print('shape valid, semantic checks NOT_RUN:',len(data['semantic_reject']))
g=dict(list_id='L'*36,snapshot='a'*64)
refs=[dict(canonical_id=str(i).zfill(36),content_id=str(i).zfill(36),first_confirmed_order=2147483628+i) for i in range(20)]
pub=dict(**g,items=[dict(**v,name='𠀀'*120) for v in refs])
private=dict(**g,upper=2147483647,anchor=2147483628,items=[dict(**v,member_id=str(i).zfill(36),entry_digest='b'*64) for i,v in enumerate(refs)])
assert valid('ReviewSample',pub) and valid('StoredReviewSample',private)
for v in [dict(schema_version='edu.2',data=pub),private]:
    print('bytes',len(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()))
PY
```
