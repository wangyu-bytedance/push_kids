# EDU-00-SPEC-04-R2 · 取材收据完整性增量

Status: DRAFT · 2026-12-12 · R3 · SAMPLE-04-R1-01 · 待独立设计复核与具名批准

继承[第一稿与 ADR-EDU-00-04](../sample-review-04/EDU-00-SPEC-04.md)、[合同](../sample-review-04/EDU-CONTRACTS-04.md)。R1 六个原文件及清单保持不动，原清单 SHA-256 `2b47084d5a6868908e456f4355c87fbfd3aeddf82c63333fc3324a4dc343e64b`。审批对象为原稿加本增量 EDU-CONTRACTS-04-R2 与 ADR-EDU-00-04-R2。[完整增量字典](sample-04-r2.delta.json)和[样例](examples-04-r2.json)替代 R1 同名用途文件。其余规范不变。无实施、冻结或批准。原取材基线于独立复核已出现漂移，实施前按实际版本重绑。

## 变更与决定

单项摘要只能验证仍保留的内容，删去尾项或改成空数组仍可能形状合法。只存数量无法识别同长度调换、改锚点或移植。仅在 StoredReviewSample 内增加必填非空 sample_digest，复用 Digest 约束。存储仍为原 JSON 分片。无需数量列、表、索引、公开字段或通用登记能力。摘要用于检测损坏和误拼，不防有权同时重写内容和摘要的攻击者，不代替授权。

定义 H 为对键排序、无额外空格、ensure_ascii=false、拒绝非有限数字的 JSON 按 UTF-8 取 SHA-256 小写十六进制。数组顺序不变。下列顺序固定，外层是数组，items 是全部有序 ReviewSampleBinding 对象数组，包含每个 entry_digest。

```text
request_digest = H(规范 ReviewSampleRequest)
command_digest = H(["edu.2","POST",实际路径,actor_id,规范 ReviewSampleRequest])
sample_digest = H(["edu.sample.1",family_id,child_id,actor_id,"sampleReviewList",
                   operation_id,row_id,resource_id,command_digest,request_digest,
                   list_id,snapshot,upper,anchor,items])
```

- 02 只从 10 已有受限 claim 得到 Receipt 身份、row_id 与 digest（即 command_digest）。resource_id 须等于 list_id。02 从相同规范请求计算 request_digest，本命令没有敏感字段替换。重放时使用同一实例既有 request_payload(db,receipt) 验原请求片及根 request_digest，与当前已绑定请求逐字段相等。02 的窄协议据此明确使用既有 claim、request_payload、advance，10 不扩展通用函数或 Receipt。
- 新键在事务中统一构造全部绑定，计算 sample_digest 后写入并校验。真实空数组、无可抽上界的 null 锚点也须签入。重放顺序为当前鉴权与资源范围 → 同键同摘要 → 原请求完整性与内部结构 → 用当前可信收据身份重算整份摘要并常量时间比较 → 检查跨字段约束 → 批量核实当前成员与原内容。禁止从样本自身取操作身份。摘要缺失、不符或原片异常一律匿名 500 internal_error，不返回空结果、不回显历史、不重抽或修复覆盖。当前正式关联失效仍按原 409/404。
- 增补 04-03 和 04-04。真实空样本在后加成员后仍精确返回空。原两项删除尾项、全部清空、换成仍合法的锚点、移植到另一合法同参数收据、调换顺序、替换单项、改请求片须拒绝。断言错误时不执行后续成员查询和二次随机数，不写操作或业务记录。旧四条跨字段反例即使具备一致摘要也须拒绝。重放额外一次原请求分片读取计入登记查询，业务查询上限不变。
- 仅设计演算。`shasum -a 256 -c` 原 R1 六项均匹配。下方轻量结构及摘要演算 exit 0，47/49/127 不变，形状 8 正 17 反、5 个合法形状的损坏样例摘要均不符，4 个另需运行时语义拒绝。合成 20 项 HTTP 12832 B、内部 5780 B。实际事务、故障、双库和实现复评均 NOT_RUN。

```bash
uv run --no-project --offline --with 'openapi-spec-validator==0.7.2' --with 'jsonschema==4.25.1' python - <<'PY'
from pathlib import Path
import runpy,json,hashlib
D=Path('specs/evidence/education-20261212/EDU-00/sample-review-04-r2')
ctx=runpy.run_path(str(D.parent/'verify_delta_03.py'))
doc,valid=ctx['doc'],ctx['valid']
delta=json.loads((D/'sample-04-r2.delta.json').read_bytes())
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
data=json.loads((D/'examples-04-r2.json').read_bytes())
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
private=dict(**g,sample_digest='f'*64,upper=2147483647,anchor=2147483628,items=[dict(**v,member_id=str(i).zfill(36),entry_digest='b'*64) for i,v in enumerate(refs)])
assert valid('ReviewSample',pub) and valid('StoredReviewSample',private)
for v in [dict(schema_version='edu.2',data=pub),private]:
    print('bytes',len(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()))
def H(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
f=data['digest_fixture']
def seal(s,who):
    return H(['edu.sample.1',*who,f['command_digest'],f['request_digest'],s['list_id'],s['snapshot'],s['upper'],s['anchor'],s['items']])
assert H(f['request'])==f['request_digest']
assert H(['edu.2','POST','/api/v1/children/child/education/lists/L/review-samples','actor',f['request']])==f['command_digest']
for schema,s in data['pass']:
    if schema=='StoredReviewSample':
        assert seal(s,f['scope'])==s['sample_digest']
for label,who,s in f['digest_reject']:
    assert valid('StoredReviewSample',s)
    assert seal(s,who)!=s['sample_digest'],label
print('digest mismatch:',len(f['digest_reject']))
PY
```
