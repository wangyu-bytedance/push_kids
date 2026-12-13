# EVD-EDU-08-CANCEL-03 · 原视图取消保护

2026-12-12 · [EDU-08-SPEC-02](../../../active/EDU-08-MISTAKE-MINIPROGRAM-UI.md) §9、08-TP-05 / AC-05 增量 · R2 · 本地独立逻辑通过，整包 FAIL，宿主与服务端联验 NOT_RUN。前轮[独立逻辑](EVD-LOGIC-02.md)提到的 C01–03 实施暂停已解除。

## 版本和权限

- spec_revision 为 EDU-08-SPEC-02、EDU-MP-ARCH-01、EDU-CONTRACTS-03 / ADR-EDU-00-03。产品负责人在主会话于 2026-12-12 明确答复“批准上述03修订及对应接线，继续实施”。[执行记录](../../../education/EDU-SESSION-EXECUTION-20261212.md)与[冻结记录](../EDU-00/FROZEN-03.md)绑定原文 `31ac3539` 和清单 `77059282`。08 消费 C01。C02 排除集合和 C03 按学习批次找根收据不归错题端。未变更 02 形状、DREV 或产品交互。
- subject_revision 见 [green-stamp-03.sha256](green-stamp-03.sha256) 和 [inputs-cancel-03.sha256](inputs-cancel-03.sha256)。基线 `25412ff2605562e52ea65b0aff6e299669c12f8b`，共享分支 codex/feat-001-kebiao-mcp。前轮 [SHA256SUMS](logic-02/SHA256SUMS) `81f43c09` 及变化前的 Spec、消费文件和测试原文保存在 logic-02。未变化的旧项留原路径。当前版本、实际新增未跟踪路径和 EVD 见 [SHA256SUMS](SHA256SUMS)。未操作 Git index。
- 只对 [detail.observation.js](../../../../apps/miniprogram/pages/mistakes/detail.observation.js) 与[独立测试](../../../../tests/frontend/education-mistakes.test.js)做本轮代码增量。前者 2,745 → 3,819 B，增加 1,074 B。未触碰 records、原页面、宿主、样式、全局 API 或在途测试。原生工具未占用。
- Node v22.22.0、uv Python 3.12.11、macOS，会话注册 gpt-6.3-astra / high。未派代理，未另设速度，token 及可比收益 NOT_MEASURED。

## 运行与结论

1. 修改前 `shasum -a 256 -c specs/evidence/education-20261212/EDU-08/SHA256SUMS` 32/32，`shasum -a 256 -c specs/evidence/education-20261212/EDU-00/DRAFT-03.sha256` 4/4，`shasum -a 256 -c specs/evidence/education-20261212/EDU-00/FROZEN-03.sha256` 7/7，均退出 0。
2. `node --test tests/frontend/education-mistakes.test.js`。先写用例和能传原四版本的最小映射。[Red](red-cancel-03.tap) 15/18 退出 1，未拒绝时钟变化、批次切换和普通命令 Batch。[Green](green-cancel-03.tap) 18/18 退出 0。再加入异常视图标识，[Red](red-stamp-03.tap) 17/18 退出 1，布尔值被接受。[最终 Green](green-stamp-03.tap) 18/18 退出 0。测试包括时钟为 0、旧能力、失权、失效阶段、原对象原地变化、不可变 body 和显式更新视图。对应 SHA 为与 TAP 同名的 .sha256，TAP 仅去行尾空格及本地仓库前缀。
3. `./node_modules/.bin/eslint apps/miniprogram/pages/mistakes/{detail.observation,index.groups}.js tests/frontend/education-mistakes.test.js`，`uv run python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-019/DREV-20261212-EDU-MISTAKES-01/APPROVAL.md` 和 `uv run python tools/validate_design_evidence.py --check-current-policy` 各退出 0。原批准源与导出未动。
4. `uv run python tools/validate_miniprogram.py` 改前 1,507,447 B，中途 1,509,503 B，[本轮快照](package-cancel-03.sha256) 239 项复核一致，1,509,745 B，三次均退出 1。超出 1,500,000 B 上限 9,745 B。共享树并行增量不能由单域前后差推定，10 协调替换被接管的旧实现后重验。
5. 直接将合成能力、可见批次及前端构造的取消命令交实际 00 模型，退出 0。03 三项接受，02 三项按额外字段严格拒绝。CancelPending.matches 原视图为真，单独推进任一版本后均为假。未调用服务、数据库、供应商或真实资料。

```bash
set -o pipefail
(cd tests/frontend && { cat education-mistakes.test.js; printf '\n%s\n' 'console.log(JSON.stringify([caps,snapshot,cancelForView(snapshot,"v1",caps)(snapshot,"v1",caps)]));'; } | node) | PYTHONPATH=apps/api/src uv run python -c '
import json,sys
from pydantic import ValidationError
from push_kids.material_analysis.contracts import Capabilities03, BatchSnapshot, CancelPending, Capabilities, Batch, Version
payloads=json.loads(sys.stdin.readline())
for old,new,value in zip([Capabilities,Batch,Version],[Capabilities03,BatchSnapshot,CancelPending],payloads,strict=True):
    wire=json.dumps(value)
    new.model_validate_json(wire)
    try:
        old.model_validate_json(wire)
    except ValidationError as exc:
        assert all(e["type"]=="extra_forbidden" for e in exc.errors())
        print(new.__name__,"accepted;",old.__name__,"rejected")
    else:
        raise AssertionError(old.__name__)
snapshot=BatchSnapshot.model_validate_json(json.dumps(payloads[1]))
cancel=CancelPending.model_validate_json(json.dumps(payloads[2]))
assert cancel.matches(snapshot)
for key in ("revision", "proposal_revision", "decision_revision", "cancel_revision"):
    changed=BatchSnapshot.model_validate_json(json.dumps({**payloads[1],key:payloads[1][key]+1}))
    assert not cancel.matches(changed),key
    print("change rejected", key)
assert "# pass 18" in sys.stdin.read()
'
```

## 交接

- 10 协商 `X-Client-Capabilities` 同时含 education-2 与 education-2.1，沿用 edu.2，先取 Capabilities03 验证 contract_revision、mistake 和 writable。01 提供 `GET /api/v1/children/{child_id}/education/batches/{batch_id}` 的 BatchSnapshot。其他命令回复 Batch 不含取消时钟，不作取消依据。
- 08 待 10 确认 UI05 交接后在错题子控制器挂载。渲染时调用 `cancelForView(snapshot, stamp, caps)`，未就绪返回 null。视图标识由宿主生成并随家庭、成员、孩子、批次、材料或视图代次变化失效。确认时只调用原闭包 `confirm(active, currentStamp, currentCaps)`，传当前可见状态。返回 null 即阻止提交，刷新并重新核对。禁止以后台新 GET 静默替代家长看到的版本。返回的不可变命令只含 expected_revision、expected_proposal_revision、expected_decision_revision 和 expected_cancel_revision。
- 10 发起 `POST /api/v1/children/{child_id}/education/batches/{batch_id}/cancel`，路由目标、主体和幂等键由宿主及 10 保护。同一操作只重放同键同内容，409 不自动换键或降级。05/10 核验发起人、事务 CAS、重放、迟到首次取消和历史/媒体/租约前后像。此次仅测前端和 00 比较函数，未证明服务端并发安全或关闭 C01。
- 复查 FEAT-001/016/017、BHV-048、UI-001/019、Architecture 与发布边界，现有页面未挂载新逻辑，未发现应由 08 修订当前运行事实的冲突。沿用上轮 NOT_RUN 项，包括完整测试、宿主与真实服务、原生两档/真机、六主题、真实样本和独立 Review。无外发、付费、迁库、发布或上传。Spec 仍 active / APPROVED，后续接线与验收完成后由主会话协调事实合并和独立评审。
