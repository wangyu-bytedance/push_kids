# EDU-07 HOST-05 · R2 修正及交接

2026-12-13 · [EDU-07-SPEC-02](../../../../active/EDU-07-LEARNING-MINIPROGRAM-UI.md) · SHARED-UI-01、DREV-20261212-EDU-LEARNING-01、EDU-CONTRACTS-02/03。[独立复评 R2](../../REVIEW-EDU-07-IMPLEMENTATION-R2.md) 结论 REQUEST_CHANGES。01、05、08 的原反例经 R2 确认修复。以下只记录开发侧修正及合成回归，保留[问题记录](../../../../../docs/quality/issues/ISS-20261213-EDUCATION-LEARNING-HOST.md)，未启动终审。

## 给主会话与 10

- 基线 `25412ff2605562e52ea65b0aff6e299669c12f8b`，变更前固定 [HOST-04 原件](host-04.tar.gz) bfc3a305，265 个不同文件，归档回读核对 18/18、28/28、234/234。先核对[共同前提与责任](PREMISES.md)，沿原批准在确认页修正，不改记录页、共享组件、08、传输、注册、资源或设计源。
- 本版 [07 主体](final.sha256) 18 项 `4577879a03dc18e2761b8cb0353a13afccc44e7bf00879f2adf75fb47f914c3e`，[依赖与测试](inputs.sha256) 30 项 `2c3c0b2b819ed1d703d254a214a9cdbf056a66173864e49d8656ab1314838466`，[共享小程序](app.sha256) 234 项 `ca331ad3351d4ec31ce8be97f304962fea9c13e0d803453f2cffe00a7d813df2`。清单含未跟踪文件，复验前须逐份 `shasum -a 256 -c`。共享依赖变化后需重新绑定。
- [与 HOST-04 全量比较](bytes.txt) 仅 `apps/miniprogram/pages/submission/intake.education.js` +3,255 B 与同名 WXML +537 B，净增 3,792 B，1,539,174 → 1,542,966 B，超过 1,500,000 B 上限 42,966 B。另改包外 `tests/frontend/education-learning.test.js`。没有退出旧上传、手填或草稿分支，没有删除其他消费者或压缩源码。10 协调资源与同版重验。
- 06、07 缺真实端口。保留旧版题源不可用保护。未改汇总 writable 逻辑，仍可能在仅开错题时误显学习动作、在归档时挡住已有草稿，需 00/10 给出分动作权限与归档语义，历史窄读待 00/01/04。默认能力关闭，未新增开关或向生产请求。新上传识别、真实执行和未批接口未启用。

## 逐项改动

| 原问题 | 本地修正及限制 |
|---|---|
| EDU07-R1-02 | 仅在同家庭、操作者、孩子和角色下保留页面内私有编辑。按批次、输入版本及知识卡定位，草稿、提案和内容版本一致才恢复输入，异版只在重新授权的本卡下对照目标与定义理由。跨页、再次编辑隐藏、成功清除、明确放弃有对照。能力降为只读先清暂存，再读批次。成员 404、过期游标 422、失权或切换主体清理缓存并释放预览。未持久化。 |
| EDU07-R1-03 | 超时重开先按原确认键查收据。已存 100、余 23 未给凭据时可主动按原键核对。确认响应仍缺凭据时保留历史，结束原请求重试，主动重读进度及差集并重新选择。无自动续写。取消结果未知时只允许原取消路径、原体和原键重放，核对取消与版本。无跨进程恢复。 |
| EDU07-R1-04 | 已读同操作保留最多 100 行的私有副本，核摘要、修订方向、行数、次序和已决状态、原因、提交、记录、知识、发生、复习引用。普通续存允许待处理状态前进，补录仅允许既有前缀后追加，原 100 与新操作 23 独立。未见的全选范围仍由服务端证明。仅验证客户端对异常响应的处理，无后端实际生成错行结论。 |

## 可复核命令

Node v22.22.0，仓库根目录，串行、合成数据。单文件命令为 `TZ=Asia/Shanghai node --test --test-concurrency=1 tests/frontend/education-learning.test.js`。

1. [Red 输入](red.sha256) 对应旧 HOST-04 和 [red.txt](red.txt)。[74/96](red.tap) exit 1，22 项失败。编辑隔离后 [81/96](edit.tap) exit 1，恢复及收据校验后 [94/96](receipt.tap) exit 1。原合成部分 20 与已存 100 同修订，不符合真实服务递增修订，修正正例版本。另修正重开历史时错误套用学习待处理计数。[96/96](green.tap) exit 0。
2. [第二组输入](red2.sha256) 再加 5 组对照。[99/101](red2.tap) exit 1，同卡再次隐藏丢对照、重复读取同一收据漏验摘要。修正后 [101/101](green2.tap) exit 0。
3. 固定本版后上述命令分别指定 [Asia/Shanghai](shanghai.tap)、[UTC](utc.tap)、[America/Los_Angeles](la.tap)，各 101/101，exit 0。另 `TZ=Asia/Shanghai node --test --test-concurrency=1 tests/frontend/{education-api,education-learning,education-mistakes,automatic-intake,intake-detail,mistake-notebook,ai-mistake-check,draft-subjects,learning-history,learning-photo-crop,p2-records,record-types,submission-materials}.test.js` [260/260](host.tap) exit 0，包含学习单文件，不累加。
4. [检查记录](checks.log)。`./node_modules/.bin/eslint apps/miniprogram/pages/{records/{index,intake},submission/{confirm,draft,detail,intake.education}}.js apps/miniprogram/components/{knowledge-content,question-source} tests/frontend/education-learning.test.js` exit 0。归属跟踪文件 git diff --check 及三个未跟踪文件逐行尾空白与文件尾换行检查均 exit 0。三份清单检查前后均 exit 0。
5. `uv run python tools/validate_miniprogram.py` [exit 1](static.log)。`node tools/check_themes.js --output=specs/evidence/education-20261212/EDU-07/host-05/themes.json` [exit 1](themes.log)，同因总源码超限，未产出六主题结果。07-TP-01 至 04 及 06 PARTIAL，05 静态 FAIL。07-TP-07 NOT_RUN。未占用原生单槽，原始风格 390×844、430×932 及其余五主题、真机、无障碍、性能、真实材料、全量测试、后端集成、数据库、供应商与云交付均未执行。无外发、付费、提交或上传。

## 文档核对

已更新本域 Spec 实施状态、测试和证据链接，APPROVED，active，未云交付。共享正文按 §9 交协调方合并。UI-001-EDU-LOCAL-05、FEAT-001-EDU-20261213-02、BHV-EDU-20261213-03 已写明确认页挂载，但仍写 HOST-04 待复评，需更新为 R2 REQUEST_CHANGES、上述 HOST-05 本地修正及未决 06/07。UI-001 旧超限数仅属原版。FEAT-014、016、017、架构、发布流程与设计本轮没有新的边界变化。主会话安排独立复验，未自行派发。用量未提供，收益 NOT_MEASURED。
