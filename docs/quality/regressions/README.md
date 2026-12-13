# Regression and Reviewer Evaluation Cases

[学习目标复核纠正](REG-20261213-IDENTIFY-TARGETS.md)验证错分技能、作品和句式修订及无关项保护。

[学习照片三科校准](REG-20261213-IDENTIFY-CALIBRATION.md)覆盖算式存疑、教材隔离和出站图预算。

[知识点 ID 直达与历史回退](REG-20261213-IDENTIFY-ID-FIRST.md)核对题号、具体考点、跨路径去重及草稿确认。

[学习照片逐题归组](REG-20261213-QUESTION-FIRST.md)核对独立考点、课标证据和跨页服务失败时的草稿保护。

[Education 核心边界回放](REG-20261212-EDUCATION-CORE-BOUNDARIES.md)为 DRAFT，跟踪题源、目标完整性、正式确认、错题与补录的复评用例。独立金标及最终验收待核。

[TK-R1-01 复数练习误归水果词义](REG-20261212-TEXTBOOK-GRAMMAR.md)、[KD-R3-01 部分确认后复用旧草稿版本](REG-20261212-EDITED-DRAFT-VERSION.md)、[TK-BATCH-01 单科上传未使用本批教材覆盖](REG-20261212-TEXTBOOK-BATCH-EDITION.md)。

[NAV-R1](REG-20261212-NAV-LEARNING-ENTRY.md) 学习入口与草稿保护、[AI-R3-01](REG-20261212-MISTAKE-RETRY-DECISIONS.md) 重试失败后的家长决定、[AI-R3-02](REG-20261212-MISTAKE-HISTORY-BASIS.md) 历次作答的判错来源。

[单题删除与剩余页](REG-20261212-MISTAKE-PARTIAL-DELETE.md)核对同批未决题的可操作性。

[错题依据回放](REG-20261212-MISTAKE-EVIDENCE.md)核对单页、跨页和家长手动摘录的来源。

[规范身份和学习保存回放](REG-20261212-INTAKE-IDENTITY.md)覆盖新旧客户端、歧义、分段保存及事务中断。

Owner：项目维护者。用[REG模板](REGRESSION-TEMPLATE.md)关联[ISS](../issues/README.md)，
记录重放契约/版本/证据索引。实际测试和夹具仍在既有 `tests/`，新EVD在
`specs/evidence/`；历史证据保留原路径，不新建第二套测试/事故/发布事实源。

## Verification targets

[独立旅行页系统返回](REG-20261212-DIARY-SYSTEM-BACK.md)覆盖普通面板、编辑与待上传、忙时重复返回和档案切换后的迟到确认。

[MCP HTTP 日志](REG-20261212-MCP-HTTP-LOGS.md)用模拟 HTTP 和 TCP 验证动态状态、会话头与连接错误详情不会写入日志。

[限定目录清理失败与并发](REG-20261207-CATALOG-RESET.md)关联独立Review实际复现及隔离行为测试；坏版本可执行归档尚不完整，REG记draft，不冒称审查器评测通过。

[照片生成与数学分合复习](REG-20261130-KG-MATH.md) 覆盖局部纠正、实际历史检索、确认范围和复习身份。

| kind | 证明目标 | active所需证据 |
|---|---|---|
| behavior | 原缺陷不再发生 | test_path、精确命令、bad/fixed revision、真实Red与Green EVD |
| reviewer | 审查器识别问题/避免有害误报 | 不可变reviewer_fixture、bad_revision、已确认标签/标准及reviewer_evidence |
| both | 两者 | 以上两组分别满足 |

审查器夹具是脱敏快照或固定base/target的清单，不能仅指向变化中的工作树。
标注期望根因/位置/严重性、禁止误报、模型/提示/规则/工具版本、预算及评估者。
产品在坏版本失败与审查器在坏版本识别成功是不同结果，不能互相替代。
预期标签需人工核实，不能让被测模型自行生成并批准自己的答案。

## Run and lifecycle

1. 安全隔离坏版本复现诚实Red；环境故障不算复现，不在生产故意破坏。
2. 修复版本运行Green及相邻行为；不同版本/阶段分别留EVD，不覆盖首败。
3. Discovery/Review选择相关案例进入Spec测试点；模型/提示/REVIEW/工具变化时
   重放适用reviewer正负例，记录漏报、误报、有害修复、轮数、时间/费用和窗口。
4. CI/定时回放只有实际配置才算接入；本轮未新增CI/定时配置，缺口与
   命令/Owner/预算以[测试策略](../TEST-STRATEGY.md)为准。

状态：draft尚缺执行证据；active满足契约并纳入相关验证；quarantined注明原因、
Owner和期限且不计通过；retired注明不再适用的契约/替代案例及决定依据。
不能因失败退役，不无限续期隔离；机器校验只查结构，不证明实际执行或标签正确。

## Current cases

[家庭写入与通知状态回放](REG-20261124-CORE-TRANSACTION-REPAIR.md)绑定真实 Red/Green，覆盖撤权和本人与跨家庭档案边界、租约竞争、旧规划快照及授权额度竞争。

[今日题单回归 REG](REG-20261114-DAILY-REVIEW-WORKSHEET.md)绑定 FEAT-014 独立评审反例及最终测试。覆盖拟题输入、两数据库竞争、状态撤回、24 KiB 回复预算及两视口原生导航。真机与上线证据分开。

[System One辅助验收REG](REG-20261105-SYSTEM-ONE-ACCEPTANCE.md)为当前可执行消费者，绑定Spec06事实保持、降级/阈值/资源、事务与迟到写回及原Pro路由。旧[判定与确认REG](REG-20261105-SYSTEM-ONE-DECISIONS.md)已retired，仅保留Spec05历史；其固定40/关系召回FAIL不重标，旧覆盖/迁移兼容和match缓存仍有当前回归。

[单份来源核验与空结果终态REG](REG-20261105-SINGLE-SOURCE-AUDIT.md)为active behavior，绑定冻结12/15的5个预期Red和13/16源码/Green。覆盖文字/图像、有候选/空候选、不可读及隔离Worker retry/cancel；不以机制通过代替模型内容或家长验收。

[终态缓存与明确重试REG](REG-20261101-FINAL-REFUSAL-CACHE-RETRY.md)为active behavior，实际预期Red/最终Green及坏/好源码清单由缓存Spec02 EVD绑定；首轮测试源未单独快照的限制诚实保留。SQLite与独占MySQL并发/事务证据，不作为模型内容或发布验收。

[知识生成机制REG](REG-20261031-KNOWLEDGE-GENERATION-MECHANISMS.md)为active behavior案例，有版本绑定的真实Red/Green并已纳入BUG-036 required点。安全源码/测试快照和独立审查来源由EVD关联；真实素材内容通过率独立记录。

内容Spec03的12/15增量在同一机制REG补充正式来源局部纠正和实际SDK运输字节回归，
关联两项新增ISS与独立11/12快照。166专项/896全量PASS不能代替固定30+3语义验收。
