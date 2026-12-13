# DREV-20261212-UI-INTERACTION-05 — 每日任务折叠与删除独立建议卡

- Status: APPROVED
- Approved by / at: 项目用户 / 2026-12-12
- Approval evidence: 本会话用户「批准 Spec05 和设计05，继续落地」，绑定05固定index SHA `bdb266651b5b613d6bb461546b51a08edc35c09a6c4dd545aa5392c780d72056`及今日新导出+04其他未变区域的05显式继承组合包。04文件及其历史未批准状态保持。
- Verification status: 今日682张新导出/SHA校验PASS；继承1431旧图SHA及756次未变区域DOM比较PASS，精确像素比较PARTIAL（390全通过，430间歇差异根因未证明），真实结果见EVD。
- Date: 2026-12-12
- Task Spec: [UI-INTERACTION-SPEC-05](../../../../../specs/active/UI-20261212-INTERACTION-SIMPLIFICATION.md)
- Architecture: UI-INTERACTION-ARCH-02，原批准保持，不新增架构边界。
- Baseline / engineering: FDB-20261107-05 / FEC-20261107-AGENT-DEVICE-MATRIX-03。
- Affected UI/Features: UI-001、UI-019组合包；本次视觉增量为今日FEAT-001/004/010。
- User annotations: S02-review「每日任务」标题“这里也需要支持折叠”；底部学习建议面板“删除”。已合入并随上述Spec05 + DREV05具名批准。
- [完整交互源](index.html) · [可编辑模板](source.html) · [错题集中预览](mistake-review.html)
- [今日新导出manifest](../../snapshots/UI-001/DREV-20261212-UI-INTERACTION-05/APPROVAL.md)
- [UI-019继承声明](../../snapshots/UI-019/DREV-20261212-UI-INTERACTION-05/INHERITANCE.md)

本修订沿用设计04的Operate模式、现有六主题、同式行内折叠、字体/圆角/素材及按钮角色，只合并两条实际批注。没有生产前端变更。

## 1. 明确的批准组合包

批准目标为 **UI-INTERACTION-SPEC-05 + DREV-20261212-UI-INTERACTION-05**：包含本目录完整可交互源、今日新导出，以及下述从04明确继承的记录/设置/错题区域。设计04本身仍未批准，不因引用其资产追认为已批准。新增批注不能默默吞掉04已有的待审范围。

| 区域 | 05证据与批准范围 |
| --- | --- |
| 今日所有场景 | 在05源内更新每日任务折叠、删除未确认独立学习建议卡；重新导出每个today宿主场景×六主题×两视口，必要时有continuation。 |
| 学习录入/失败人工接管/当前批时间与授权 | 视觉不变，明确继承04完整范围和[04合同](../DREV-20261212-UI-INTERACTION-04/FRONTEND-SPEC.md)，04的原型限制及未验项同样继承。 |
| 设置/逐科教材/弹层 | 视觉不变，继承04；语义版本下拉、来源/日期/范围合同不改。 |
| UI-019错题录入/本批结果/同页详情/原图/3B另行确认 | 视觉不变，继承04的312张真实导出和固定源；不复制PNG，不把04称为approved。 |
| 更晚3B错题集列表/详情 | 集中预览继续链接[已有3B待批准目标稿](../DREV-20261212-MISTAKE-REVIEW-01/index.html)，本次没有改变或批准其独立范围。 |
| 已批准待学StudyTask | 原任务内容、记录/删除和既有自动提示/API合同保持；本稿没有待学Task场景，不声称已覆盖其原生/视觉验收，继承其历史批准和实际证据。删除建议卡不能隐藏该Task或销毁其组件。 |

04固定源SHA-256：`dd2dacb9f7aea7c287c86c1e0bf9947943b0b328c613cc663d9a671a4eb777e8`；模板SHA-256：`f4eb780f4df8ee88aba893ae33e040042ec9419f2977a98af1cd0da1e9b7592c`。引用原[UI-001 manifest](../../snapshots/UI-001/DREV-20261212-UI-INTERACTION-04/APPROVAL.md)和[UI-019 manifest](../../snapshots/UI-019/DREV-20261212-UI-INTERACTION-04/APPROVAL.md)的真实SHA与PNG；这些文件只读，不修改。

## 2. 每日任务的真实现有语义

每日任务使用与review/schedule相同的`fold()`：行内标题、`已完成数 / 总数 已完成`、独立箭头和aria-expanded、细分隔线。默认按现有`daily_tasks.remaining_count > 0`，不是按total_count：有未完成展开，零任务和全完成收起；全完成仍可手动展开和撤销。viewer看得到事实和折叠，不显示完成/撤销或空态写入入口。

手动展开/收起只改变本浏览范围的临时呈现，覆盖后续业务重载，独立于复习和日程，不改变任务完成事实，不产生网络请求或持久化偏好。完成/撤销沿原动作：无手动覆盖时按更新后的remaining_count派生；已有手动覆盖时保留该展开状态。原刷新/重进/孩子、家庭及上海学习日范围重置合同保持。截图不能证明生产scope/迟到响应，原生和状态测试仍由实施阶段执行。

原92场景保留，其中所有today宿主场景呈现新折叠；新增S03-daily-empty（零项默认收起）、S03-daily-complete（全完成默认收起，可展开撤销）、S03-daily-manual（手动收起）、S03-daily-long（长名称与完成触区）。完整源共96场景，未变化的其他宿主通过继承校验，不重导大批素材。

## 3. 建议卡删除的边界

删除的是原04稿底部独立的「学习建议」卡和「查看建议」动作；不留wrapper/补偿空白或替代大卡。它是未确认建议的独立呈现，不等同于已有待学Task。正式学习确认、建议生成服务/API、历史数据、已有Task/自动提示/记录/删除、学习录入与失败人工接管保持。仅从该稿删除可见卡，不能扩展成删除领域能力或历史数据。

## 4. 新导出与无复制继承

`render.py`只读取现役registry/glyphs/viewport policy/本地素材，生成05自包含index并重新导出所有today场景的六主题双视口PNG。正文超出一屏时增加同尺寸`-continuation`，保留完整控制和底部事实。场景切换回正文/浏览器原点，不用overflow隐藏替代检查。

现有validator明确要求Export行的PNG留在manifest自己的目录，不能把`../04/`文件列成Export并谎称通过。因此05的UI-001 APPROVAL只列真实新今日导出，另设Inherited unchanged evidence节；UI-019提供INHERITANCE.md而不制造没有新PNG的APPROVAL。继承来源的两个04manifest用allow-pending复验；`verify_inheritance.py`独立核对04固定源及原1431张PNG全部真实SHA，再在同版本Chrome逐一比较05/04所有非today场景、六主题、双视口和适用continuation的RGB像素，结果留在[inheritance-results.json](inheritance-results.json)。没有copy、hardlink、symlink或修改旧PNG。

像素比较把两浏览器页的焦点归一为blur，避免隐藏/活动页焦点框差异；它证明该归一状态下的呈现相等，不代替键盘、读屏或焦点验收。modal交互/焦点规则继续由设计04合同与05交互检查表达，不因像素相等宣称设备通过。

## 5. 实际验证与待验项

运行命令：

```bash
python3 docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05/render.py
python3 docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05/verify_inheritance.py
uv run ruff check docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05
uv run ruff format --check docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05
uv run python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-001/DREV-20261212-UI-INTERACTION-05/APPROVAL.md --allow-pending
uv run python tools/validate_design_evidence.py --check-current-policy
```

HTML检查覆盖：44px控件/关闭、14px字阶、水平越界与viewport原点、modal底层、图片解码、运行错误和外部请求；交互验证三折叠独立、daily零/全完成/手动覆盖、完成/撤销、viewer、独立添加及04原录入/教材关键流程。没有真实源请求、儿童内容、存储、生产依赖或发布。

微信原生节点/截图、真实相机/键盘/读屏/大字/真机、实际scope/权限/并发、真实模型内容、生产包体/性能和云端交付均NOT_RUN。设计资产不进入小程序，生产源码/资源增量0。已批准待学Task不在本稿场景中，不能用本稿替代其回归。设计及Spec生命周期由主会话收口，未云端交付不能记DONE。
