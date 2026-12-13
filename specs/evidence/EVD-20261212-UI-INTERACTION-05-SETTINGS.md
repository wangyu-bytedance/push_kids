# UI-INTERACTION-SPEC-05 — 设置实施证据

- Date: 2026-12-12；implementation owner: `/root/curriculum_backend`，本轮仅设置前端切片。
- Approved scope: [Spec05](../active/UI-20261212-INTERACTION-SIMPLIFICATION.md) §3.6–3.8、§7.1、S15–18 / TP-020；Architecture02保持。用户明确「批准 Spec05 和设计05，继续落地」，绑定设计05源SHA `bdb266651b5b613d6bb461546b51a08edc35c09a6c4dd545aa5392c780d72056`及其明确继承的04设置设计。
- Design / engineering: [DREV05合同](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05/FRONTEND-SPEC.md)及其[04继承区域](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-04/FRONTEND-SPEC.md)；FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03。
- State: 本报告保存设置worker交接时点的切片事实（当时IMPLEMENTING、原生/全量待整合），不是当前全任务状态。后续root已完成560项前端、1954项后端/194SKIP、六主题双视口708组原生呈现PASS，见[主EVD](EVD-20261212-UI-INTERACTION-05.md)及[最终源码清单](ui-interaction-05-code-paths.json)。独立评审结果以版本化报告为准；Spec在active、APPROVED，无云交付，不设DONE。

## 修改清单与合同

生产修改仅六路径：

- `apps/miniprogram/pages/settings/curriculum.js`
- `apps/miniprogram/pages/settings/curriculum.wxml`
- `apps/miniprogram/pages/settings/curriculum.wxss`
- `apps/miniprogram/pages/settings/index.js`
- `apps/miniprogram/pages/settings/index.wxml`
- `apps/miniprogram/pages/settings/index.wxss`

测试修改：`tests/frontend/curriculum-preferences.test.js`、必要的设置请求数回归 `tests/frontend/activity-weekday-order.test.js`。已有新增 `curriculum-catalog.test.js`四用例直接复用，本切片未改其断言。当前EVD为本切片新增文档；不修改backend、records、today、共享theme/API或主Spec/current-state文档。

逐科系统picker替换旧六字段表单。打开当前active科目先GET options、后GET preferences，固定两次读取，目录只在家长请求该科选项时加载；第二次读取可消费服务端刚取得的可靠册次依据。不为设置每行请求源目录。普通settings加载仅新增一次有界preferences读取，其失败有局部重试，不使其余设置加载失败。未配置保持未选择，不代选第一项；版本、修订、起点按服务端option身份分开。

保存仅发送`subject_id / expected_revision / catalog_option_id / catalog_revision`和原幂等键。失败保留草稿和重试键；编辑草稿产生新键，409必须先读取最新，再核对保存；失效option保留草稿标签而取消可保存选择。源失败、空、不支持、年级待确认、旧自由值未匹配均不制造新版本或册次。已存自由字段完整展示，未读到配置不冒称「未设置」。viewer、取消、身份/家庭/孩子切换、迟到成功及保存中重复提交均不造成新的跨scope写入。

摘要仅用服务器`academic_context`与`effective_items`，不使用客户端月份推政策，也不把`default_volume`当已核验本册。前台及上海午夜重新读取，复用现有`watchMidnight`。仅保留当前scope一份≤20项的内存preferences快照，用于刷新/目录与偏好失败时保留已存显示；不存储、不参与PUT的来源/凭据校验、不作为事实权威。目录选项≤100项、输入枚举/数组上界检查保留。旧请求代际与当前family/child/member作用域复核保护回调，新摘要读取也防同scope旧结果覆盖。

教材/管理sheet移出背景`aria-hidden`容器；settings对现有Tab可见性位统一同步三个相关modal，关闭一个仍有另一个时不会误露Tab。两种close均局部固定44×44且不伸缩，标准primary保存/加入、danger移出、secondary取消。历史记录保留确认沿原动作。关闭恢复来源行滚动位置；这不证明读屏焦点已恢复。

必要性核对已删除重复的`curriculumLatest`镜像及第二份相同当前配置正文，复用已存配置与草稿对照；删旧FIELDS、自由输入绑定及无消费者样式，未新增通用框架或压缩代码。已存显示、未提交草稿、失效草稿标签、目录凭据和scope分别承担不同合同；内存快照只为失败保留，不另设远端政策。

## Baseline / Red / Green

| 实际命令或对象 | 结果 | 范围与限制 |
| --- | --- | --- |
| 实施前 `node --test tests/frontend/curriculum-catalog.test.js tests/frontend/curriculum-preferences.test.js` | 8 tests：5 PASS / 3 FAIL | catalogue新增4例1PASS/3FAIL，原preferences4PASS。失败为未请求options、无chooseCurriculum、源不可用未呈现；不是环境或语法失败。 |
| 初步替换后相同两文件加settings-state | 23 tests：19 PASS / 4 FAIL | 新catalog4例已PASS；旧preferences4例仍引用已批准删除的自由字段，随后迁移到picker合同。此失配不算行为Red。 |
| 新增状态回归首跑 | 34 tests：32 PASS / 2 FAIL | 跨VM Promise夹具未等待到目标请求/continuation，修正为显式flush；不计产品行为Red。 |
| 最终 `node --test tests/frontend/activity-weekday-order.test.js tests/frontend/curriculum-catalog.test.js tests/frontend/curriculum-preferences.test.js tests/frontend/settings-state.test.js` | PASS：43 / 43，0 skip | 6 activity-order、4 catalogue、18 preferences、15 settings-state；覆盖版本身份、零写、原值保留、目录无效、重试/冲突/失效、scope/权限/迟到、单摘要请求、可靠册次、同scope先后读、前台/午夜和modal Tab状态。 |
| `npx eslint apps/miniprogram/pages/settings/curriculum.js apps/miniprogram/pages/settings/index.js tests/frontend/curriculum-catalog.test.js tests/frontend/curriculum-preferences.test.js tests/frontend/settings-state.test.js tests/frontend/activity-weekday-order.test.js` | PASS，exit0 | 最终owned JS及关联测试。 |
| `git diff --check -- apps/miniprogram/pages/settings tests/frontend/curriculum-preferences.test.js` | PASS，exit0 | 当次已运行；最终快照由主会话统一重验。 |
| 开发中 `npm test` | FAIL：542 tests / 540 PASS / 2 FAIL | 当时activity-order仍预期6次GET，现已更新并定向PASS；另一个是records的config-and-copy旧文案断言，已回传对应owner。其他agent仍实施中，此次不是最终集成快照；不重复并行运行全量，由主会话收口。 |
| 开发中 `uv run python tools/validate_miniprogram.py` | FAIL：源码1,507,332 > 1,500,000 bytes | 当次共享工作区尚在并行变化；不得据此声称最终包预算通过。预算由主会话在冻结全切片后协调/重验，不提高预算或压缩规避。 |

没有新增Python生产修改，因此本前端切片不重跑后端全套/mypy；既有后端证据独立保持，不冒用其结果证明前端。

## 资源与待验项

按真实UTF-8文件字节，相对HEAD（这些六路径的本轮基线）共从102,614到110,136，净增7,522 bytes：

| 路径 | before | after | delta | 必要性 |
| --- | ---: | ---: | ---: | --- |
| settings/curriculum.js | 5904 | 11049 | +5145 | 有界目录/凭据、草稿与旧值、scope/冲突、失败保留及服务端日期摘要读取 |
| settings/curriculum.wxml | 2928 | 3468 | +540 | 单picker与必要未知/错误/只读态，删六个输入 |
| settings/curriculum.wxss | 1610 | 1792 | +182 | picker与44px圆close几何，删输入样式 |
| settings/index.js | 46471 | 47179 | +708 | 单摘要读取、前台/午夜清理、modal可见性与管理权限回调隔离 |
| settings/index.wxml | 35649 | 36244 | +595 | 逐科摘要、独立入口、dialog背景隔离与标准按钮 |
| settings/index.wxss | 10052 | 10404 | +352 | 长名换行、固定close、全宽主/次/危险动作 |

新增运行时图片/字体/依赖/存储均0；设计评审HTML和图片不进入小程序。最终全包资源/源码预算与主题偏好恢复由主会话集成检查记录。

六主题均消费原语义token和同一业务/几何控制器，无逐主题分支或新增颜色。worker交接时本切片原生为NOT_RUN；随后root的六主题双视口矩阵已覆盖16态设置、长文案/禁用/弹层实际节点与PNG，主题切换/偏好/草稿保留动作通过。实际系统picker选择、物理触控不冒泡、键盘/读屏/实际焦点及真实服务端端到端仍NOT_RUN。滚动恢复不等于辅助技术焦点恢复；HTML设计或Node控制器测试不作为原生证据。

主会话已合并FEAT-005/001、Behavior、Architecture、UI-001及Spec/index当前事实，替换六字段自由填写等旧正文。最终独立review另见主EVD；全量自动化、UI05独立包预算1498959B及原生呈现已通过，含Education增量的共享包、物理/系统验收及云端交付另行验证，不据本报告标DONE或宣称已上传。

## 后续纯验收夹具

主会话追加指派的 `tools/interaction_settings_fixtures.js` 只在仓库工具层新增，不进入小程序包。导出`scenes`名称数组与`fixture(name)`；每次返回深拷贝的`{name,route:'pages/settings/index',category:'interaction',data,expected}`，其中`expected`为最少必要selector对应节点数，0用于明确无picker。未知名称抛RangeError。合成数据遵循当前settings字段，≤20科、≤100选项；不发业务网络、不读存储、不生成或新增图片。

16态清单：`settings-configured`、`settings-unconfigured`、`settings-long-version`、`settings-book-ready`、`settings-book-loading`、`settings-book-empty`、`settings-book-legacy`、`settings-book-error`、`settings-book-conflict`、`settings-book-viewer`、`settings-book-saving`、`settings-manager-ready`、`settings-manager-long`、`settings-manager-error`、`settings-manager-confirming`、`settings-manager-add`。

`node --check tools/interaction_settings_fixtures.js` PASS；Node断言自检16个唯一场景、route/category、列表上界、expected整数、每次返回对象互不污染、未知名拒绝，输出`SETTINGS_FIXTURES_PASS 16`。重新计算生产六路径SHA，全部与冻结值相同；未改runner/prepare、原生端口或设备。没有重复运行全量npm或触发原生验收。主会话runner注入后须调用现有`syncSettingsOverlay()`同步Tab可见性；`manager-confirming`仅表达等待系统确认时的底层禁用态，不能把它冒称真实`wx.showModal`确认截图/取消操作已验。

夹具定向lint `npx eslint --no-ignore --rule 'no-unused-vars:error' --rule 'eqeqeq:error' --rule 'semi:[error,always]' tools/interaction_settings_fixtures.js` PASS、exit0；EVD的`git diff --check` PASS。工具文件7,148 bytes，运行时包增量0。
