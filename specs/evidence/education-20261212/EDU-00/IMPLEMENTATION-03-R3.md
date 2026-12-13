# EDU-00 · 03 实现第三轮只读复评候选

2026-12-12，HEAD `25412ff2605562e52ea65b0aff6e299669c12f8b`。[R2](../REVIEW-EDU-00-IMPLEMENTATION-R2.md) REQUEST_CHANGES。I01 仍待第三轮独立复核，I02–04 仅在此前局部边界有独立确认。沿用 [EDU-00-SPEC-03](../../../active/EDU-00-CONTRACTS-AND-DATA.md)、EDU-CONTRACTS-03 §4 和 ADR-EDU-00-03。无 wire、权限或生产激活变动。独立取材、C04、AI 参考稿不属于本复评。

## 协议 §8 · 转向识别标记结构

- 已推翻的前提是把小于号到下一个大于号视作一个词法单元，再用变量、等号或连接词猜测是否为数学。两个符号可以属于不同子句，等号可以属于算式或比较符，且引号内小于号也可以是属性值。旧做法同时错拒正常输入、错放完整标签。仅改词表或继续扩大算式正则无法消除这个前提。
- 标准库 HTMLParser 的只读合成探针 exit 0，带空格的前三个复评式未发出标签事件，图片 alt 引号内 `1<2` 被视为一项完整值。但 HTMLParser 对 `a<b，c>d` 也报告名为 `b，c` 的起始标签，对 `a<b 且 c>d` 报告两个布尔属性，不能直接把浏览器式容错当作本项目的文字判定。此前原生代码检查仅发现普通文本插值，无 rich-text 执行证据。
- 替代规则在原文上识别结构。元素名须紧随小于号并以 ASCII 字母开始，空格分开的比较运算不启动元素解析。扫描器逐个读取属性、引号包裹的完整值和结束标记，遇到明确的属性赋值即保守拒绝，属性引号内允许角括号作为值的一部分参与判定。闭合、声明、注释、自闭、带属性标记与远程资源、C0（LF 除外）、DEL/C1 独立拒绝。检查各候选起点，不删除原串，不重组公式。
- 明确歧义只按纯文本处理。单字母裸起始形状或两个无赋值词且末词为单字符（如 `a<b and c>d`）在左右确有操作数时可作为关系式。单词包裹的起始标记、独立标签、属性赋值、自闭或后续闭合不享有该例外。既不执行 HTML，也不承诺解析任意畸形标记或全部数学语法。仍可能有歧义的输入不得作为富文本使用。仅限合同中的原文数据场景。
- 责任不变。请求家长或模型提供原文，knowledge.content_contracts.validate_plain_text 是无共享可变状态的文字校验入口，02 内容写读复用，03 分别在 curriculum_kebiao.unsafe_public_text 和 textbook_chapter 复用并保留额外工具与提示注入限制。06 仅验证其实际目录消费者。ARC-017/018 无新增写入者、旁路或授权。反例贯通 decode_request(DraftChange) → validate_content → content_parts → read_content_view，逐字核对 relations 与 conditions。真实标签、混合文本和远程资源在 DTO 拒绝。

## 执行与证据

1. [R2 候选清单](implementation-03-math.sha256) SHA-256 `147ed0075834d41ba4a767e5270fd95b459baeb523d0e5f4299472129803d838` 修前 55/55，exit 0。仅三个改前原件转存 reviewed-implementation-math。[保全清单](preserved-math.sha256) SHA-256 `33f981ce5cfff29437279e62a5f79fa25caad6245692b7b56761271cad767eca`，`shasum -a 256 -c` exit 0，55/55。
2. `.venv/bin/python -B -m pytest tests/contract/test_education_contracts.py -q --tb=line --noconftest -p no:cacheprovider -k comparisons` 修前 exit 1，19 failed / 53 passed / 137 deselected。12 个比较式误拒及 7 个属性反例漏拒，包含 R2 全部明确反例。修前 content_contracts.py SHA-256 `87647a699098619f2963f463d89b4b6f3ed68c20b354938e302c9d708443474e`，测试 `86c783bce155dccc58af16d09c6cedfa83f9002b098a8505d9000d80f58a2ddb`，02 content_templates.py `a795e0822a9d5ff99c6ccee6e4e23097702c4b8828c76cb3bbd1ef1d9a02ef60`。替换扫描规则后 72 passed / 137 deselected，exit 0。
3. `.venv/bin/python -B -m pytest --noconftest -p no:cacheprovider -q --tb=line tests/contract/test_education_contracts.py tests/unit/test_knowledge_content_templates.py tests/contract/test_education_curriculum_resolution.py -k 'comparisons or literal_inequalities or unsafe_text or math_public_text or public_text_still or control_characters'`，118 passed / 228 deselected，exit 0。[消费者与实现清单](consumers-final-i01.sha256) SHA-256 `4dfe38fccc16490b7d8684905887bc736eca647d90fa86a57be300b3e1db1a6e`，前后 13/13 同版。含 03→06 合成目录验证。串行 `.venv/bin/ruff check` 和 `.venv/bin/ruff format --check` 对 apps/api/src/push_kids/knowledge/content_contracts.py、tests/contract/test_education_contracts.py 均 exit 0。
4. 按主会话限载，未重跑重套、mypy、架构、双库、真实模型/教材、原生或部署。R2 的四域 310 passed / 12 fixture errors / 1 failed 和中断结果保留原报告，不归作当前通过。未修改其他 owner 的契约、消费者或测试。共享事实仍由主会话和 10 合并。本次校验与现有 Feature、Behavior、架构、UI 和发布状态无新增矛盾。03 APPROVED / active，未云交付。ISS 仍 open。独立实现 3/3 待主会话安排。无新委派或 Git 操作，成本收益 NOT_MEASURED。
