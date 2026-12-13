# EDU-07 HOST-03 开工交接 · 2026-12-13

给主协调与 10，承接 EDU-07-SPEC-02、DREV-20261212-EDU-LEARNING-01、SHARED-UI-01、EDU-CONTRACTS-02/03。原 HOST-02 的 13 个归属文件逐字保存在 prior，路径加 .txt，连同依赖入口及旧总清单见 before.sha256 共 22 项。旧 app.sha256 是当时的 233 个哈希，其他 owner 后来有改动，未用当前版本补作原件。旧 103 项只覆盖当时范围。

1. 07 在 records/intake.js、records/index.wxml 以旧 learning-intake.latest_submission_id 或本次提交 ID 查询能力与同孩子同 ID 的学习批次。原确认页 submission/confirm.* 复用生命周期，以 intake.education.js 消费批次、根收据分页、详情和原四版取消。保留 UI05 普通录入、草稿及专属错误恢复，08 的 sheet 与子文件不动。
2. 07 在同一入口按科展开 aggregates，取 detail、content/{id}?part、members、questions、sources、preview，经 10 的 api.downloadPreview 读取短时材料。挂两个既有原生组件，核对定义后单独确认已学。编辑用 PUT draft，确认用 POST confirm，均保留原键及原请求，检查失效与回执。
3. 教材入口复用确认页，以 progress 能力控制进度、候选、选择与 POST confirm。普通录入保留裁剪、九图、今天、原有明确授权与手动入口。10 的 api.education 已接，不需新页面或全局注册。07 仅改 §9 与自身测试及证据。静态预算最近仅余 2791 B，净增随同版清单回传，10 统筹收敛。
4. bootstrap/education.py 的 EducationAccess.permits 实际只允许分开启用 cancelPending、editAggregate、confirmLearning、continueSaving 和 08 的 actOnAttempt。learning 可读与 writable 并不能证明 startLearning、finalizeLearning、retryPending、editQuestion 或自动识别可用。progress 固定 false，工厂和 books 未装配，教材动作不启用。请 10 与 04、06 明确放行与能力信号后联调。不可试写探测、拼假 API 或失败转旧命令。05 新候选不消费。新增原生、重套、完整独立 Review、云交付均未做。

本轮进展和实测以 EVD.md 为准。

## 给 10 的开工净量与依赖

基于 1,497,209 B，估算新增 17–25 KiB（待同版测量，显著超过 2,791 B）。现有旧组件/旧 intake 仍有确认页、人工录入和 record-detail 消费，不能移除来抵扣。本轮实际页面落点为 records/intake.js、index.wxml、submission/confirm.js、confirm.wxml、intake.education.js 和 intake.education.wxml，不需注册新页面。10 请维持默认关闭和 EducationAccess 既有门禁，无需开真实 worker。若后续开放 startLearning/finalizeLearning/retryPending，需可区分“仅允许已有批次写入”的已批准信号，当前 learning+writable 不区分。进度单独等待 progress=true、06 books 与 factory 实际装配。针对现有批次可由 10 独占在合成环境分别开 readable/allow_confirmation/allow_cancel，原生照旧单槽，不启生产。

## 首次完整挂载体积（修正前，非验收）

从 1,497,209 B 到 1,527,046 B，净增 29,837 B，超 27,046 B。records/intake.js +1507，index.wxml +155，submission/confirm.js +323，confirm.wxml +113，intake.education.js +18338，intake.education.wxml +9401。组件净增 0 B，10 现有 api.education 和 downloadPreview/removePreview 即可，维持启动与识别关闭。当前宿主仅在已有能力时可用。后续修正后另冻。

## 10 所需的旧实现清单

可安全整路径删除量确认为 0 B。record-detail/index.js 第 3–5 行及 index.wxml 第 2–5、19、35、108 行仍消费 submission/detail、draft、intake；三组 JS 与 WXML 合计 76,273 B，确认页亦保留旧链接、手动输入及成绩之外的旧记录详情。旧 POST /submissions、photo-drafts 与 append/finalize 是默认录入唯一可用上传链。07 共用确认页和上述 intake 模板样式，仅在明确 education 参数进入 EDU 路径，复用 api.education、downloadPreview、removePreview。07 不要求 10 修改任何现有门禁或注册项。1,527,046 B 为首挂实测，修复收据版本、编辑保护、预览生命周期还有增量，目前没有可在 07 独立清退约 16 KiB 的无消费者旧逻辑。

## 第三轮修正后暂停扩写

请先看 [最小替代方案、权限和逐项字节](BUDGET.md)。当前 1,532,387 B，07 净增 34,418 B，49/49 合成局部通过，未称全量验收。正式来源仅页内折叠 7 字段完全相同的投影，Member 保留目标，下一页遵循服务端游标；无全量扫描或新字段需求。
