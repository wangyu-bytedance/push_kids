# EDU-07 · 两个共享组件的独立实现与交接

2026-12-12 · EDU-07-SPEC-02 · R2 · 本地 PARTIAL · 包体 FAIL · 宿主未挂载 · 未交付

## 版本及批准

- 主会话记录的产品负责人明确批准见[执行记录](../../../education/EDU-SESSION-EXECUTION-20261212.md)及[集中包 01](../EDU-10/REVIEW-PACKAGE-01.md)，包 SHA-256 b9f93dedaa4edfd54c4bfeb315a14b0c30b0728ee5abc834e51c776361c63f15。已回填[Spec](../../../active/EDU-07-LEARNING-MINIPROGRAM-UI.md)、[共享展示分工](SHARED-UI-01.md)及[设计批准](../../../../docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/APPROVAL.md)。送审清单 a20e177f，批准后 0408f162。源 af0288ef 和 199 张 PNG 保持不变。
- [首轮设计证据](EVD-07-DESIGN-01.md)记录当时的 PENDING 和旧基线。原 11 项摘要保存在 [reviewed-01](reviewed-01/SHA256SUMS)，其中 Spec、APPROVAL、SHARED 分别按同目录 spec.txt、approval.txt、shared.txt 复核。其余 8 项仍用原路径。
- subject_revision 为 codex/feat-001-kebiao-mcp / 25412ff2605562e52ea65b0aff6e299669c12f8b 及[本切片新增文件摘要](SHA256SUMS)。[最终组件与测试摘要](green-components-03.sha256)的 SHA-256 为 4ffd35605adbe580a7623442c95004f80eb60419d5e680e6396babab4ad0fd70。[合并快照](bytes-02.json)逐文件列出小程序的字节和 SHA，包含其他人在途修改，不代表其交接。未操作 Git 暂存区。
- 使用 [EDU-CONTRACTS-02 冻结摘要](../EDU-00/FROZEN-02.sha256)及 00 的 examples-02.json、OpenAPI 和新增合成边界样例。Node v22.22.0，uv Python 3.12.11，系统 python3 3.9.6。会话配置 gpt-6.3-astra / high，未派子代理。速度、输入输出用量、对照耗时未提供，收益 NOT_MEASURED。

## 本地实现

[组件消费说明](COMPONENTS-01.md)列出 07、08、10 的挂载、事件、接口和失效分工。knowledge-content 只渲染一个已验证的内容片，question-source 只定位一处来源，图像使用宿主授权的当前画布。两者仅发出 stamp 与允许的 action。采用原主题适配、全局样式和角色，未添加依赖、页面、图像资源、网络、持久化、授权写入或遥测。宿主仍须校验来源、题键和版本，销毁失效的预览和临时文件。组件不承担服务端访问控制。

## Red、Green 和实际结果

从仓库根目录执行 `node --test tests/frontend/education-learning.test.js`，每次先对测试和两个目录的 index.* 取 SHA-256。表中每行的 .tap 与同名 .sha256 绑定当次工作树文件，旧摘要仅用于历史比较。测试通过 Node VM 执行真实组件观察器和事件方法，模拟 setData 与 triggerEvent。未编译 WXML。

| 证据 | 退出 | 观察 |
| --- | --- | --- |
| [red-components-01](red-components-01.tap) | 1 | 9 项中 8 失败。7 个断言失败及 1 个缺少 segments 的 TypeError。异常不作为有效行为 Red。 |
| [red-components-02](red-components-02.tap) | 1 | 补足空视图接口后 8 个断言失败。六类、诗行、句段、未知回退、事件、跨页、文字、状态均缺行为。空视图已拒绝坏坐标的 1 项不算 Red。 |
| [green-components-01](green-components-01.tap) | 0 | 同版 9/9。首次定向 ESLint 发现两处未使用绑定，已清理。 |
| [red-geometry-01](red-geometry-01.tap) | 1 | 11/12。页码越界仍有图框。 |
| [green-components-02](green-components-02.tap) | 0 | 12/12。页码 1..9、矩形四项、清空与迟到事件、长条件、诗行续片和中文角色。 |
| [red-source-01](red-source-01.tap) | 1 | 12/14。parent_text 被当作材料不可用，词条缺专名。 |
| [green-components-03](green-components-03.tap) | 0 | 14/14。家长文字保留出处，失权隐藏，专名与节选保留真、假、未知、未要求的差异。 |

`e=specs/evidence/education-20261212/EDU-07`。实际静态检查如下。

| 命令 | 退出及范围 |
| --- | --- |
| `shasum -a 256 -c "$e/../EDU-00/FROZEN-02.sha256"` | 0，取用时 6 项一致。 |
| `uv run python tools/validate_design_evidence.py --check-current-policy --manifest docs/design/frontend/snapshots/UI-001/DREV-20261212-EDU-LEARNING-01/APPROVAL.md` | 0，DESIGN_EVIDENCE_VALID。 |
| `./node_modules/.bin/eslint apps/miniprogram/components/{knowledge-content,question-source} tests/frontend/education-learning.test.js` | 首次 1，修复后 0，最终版 0。 |
| `uv run python tools/check_architecture.py` | 两次均为 0，5 policies，先后 279、281 modules，仓库运行时和延迟导入 DAG。 |
| `uv run ruff check "$e/measure-components.py" && uv run ruff format --check "$e/measure-components.py"` | 0，仅证据脚本。 |
| `uv run python tools/validate_miniprogram.py` | 最终 1，[实际合并结果](combined-02.log)。 |
| `node tools/check_themes.js --output="$e/themes-combined-02.json"` | 1，同一预算断言处终止，未产完整主题报告。 |

## 资源和阻断

- 初始读数 1,494,412 B。首版 9 项通过时 1,499,718 B。随后并行变更期间曾读到 1,503,532 B。均为不同版本。
- 历史 12 项版运行 `python3 "$e/measure-components.py"` 退出 0，生成[快照 01](bytes-01.json)。临时副本仅移除两份在途错题子文件，未改共享工作树。其余 1,494,443 B 加当时的 07 共 5,465 B，合计 1,499,908 B，临时目录校验和[六主题静态检查](themes-isolated-01.json)通过。实际工作树另有 4,174 B，[两项校验均退出 1](combined-01.log)，共 1,504,082 B。临时结果只用于核算。该脚本写 01 历史文件，复测应另存版本。
- 14 项版按应用目录逐文件计数并绑定 SHA，见[快照 02](bytes-02.json)。两组件 5,522 B，全量 1,507,447 B，超出 1,500,000 B 上限 7,447 B。相对快照 01 本切片 +57 B，其他并行路径 +3,308 B。按清单扣除组件仍超 1,925 B。10 待 UI05 最终版本交接后统筹同用途旧实现替换和全包复验，保留兼容草稿及既有阈值。

## TP、文档和恢复条件

- 07-TP-03、04 PARTIAL。仅上述 JS 及合成夹具，真实题源媒体、布局、原生交互与完整状态尚未验。07-TP-05 包体 FAIL。六主题实际宿主、深色对比、触区、读屏、焦点、长文案、性能、主题切换和偏好恢复、390×844 / 430×932 原生节点及截图、设备均 NOT_RUN。HTML 仅设计。
- 07-TP-01、02、06、07 本轮 NOT_RUN。UI05 持有宿主、在途测试和原生工具，未重跑旧入口、npm test 或真实链。首轮 43/45 的跨日问题须按交接版本回归。未调用真实接口、模型、数据库、MCP 或外部服务。66 图、金标和三次效果评测随 10 真实验收。无真实儿童资料。
- 待 10 锁定 UI05 版本，07 再接 records 主宿主与 submission，保留普通录入今天、同页错题回看及统一草稿保护。08 只消费，10 负责全局传输。C01–03 未决部分暂停，C04 由 04 和 10 处理。只允许已批合同 02 内的展示工作。
- 已核对 Spec、FEAT-001/014/016 和关联 FEAT-017、Behavior Catalog、架构、UI-001/019、测试策略与发布文档。两个新增组件没有页面调用者，本切片未改变已述现行用户流程、服务、数据、导航或发布状态，未发现需要改写现行行为的冲突。已更新本域 Spec、批准和接线说明。10 在宿主实际接入后按版本更新共享现状正文，核对普通录入、原始作答、查源、保护草稿和首次家长确认语义。
- 需主会话固定集成快照再派 R2 新上下文只读独立 Review。该项、云交付、上传、体验、提审、正式发布均 NOT_RUN。Spec 保持 APPROVED / active。
