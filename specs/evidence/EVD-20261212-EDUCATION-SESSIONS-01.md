# Education：独立session创建与并发研发启动

- Evidence ID: EVD-20261212-EDUCATION-SESSIONS-01；2026-12-12。
- Requirement: 用户要求在Codex创建这些Spec的session并发研发，使用“6.3 Astar high”。
- Approval: [执行授权](../education/EDU-SESSION-EXECUTION-20261212.md)绑定00-SPEC-01、01..08/10-SPEC-02、PLAN-02/ARCH-01与CORE-TEST-01；09明确延期保留，具体未来合同修订和新DREV仍须确认。
- Actual threads/configuration: [注册表](../education/EDU-SESSION-REGISTRY-01.json)。

## 实际执行

1. `list_agent_models`与Codex `create_thread`可用模型均确认支持`gpt-6.3-astra`及`high`。
2. `list_projects`确认push_kids本地项目ID `70640292-3571-492f-932d-b835d511fb74`，目录`/Users/bytedance/Documents/push_kids`。
3. 对00..10逐个调用`create_thread`，每次明确`model=gpt-6.3-astra`、`thinking=high`、目标为该项目local环境。11/11均收到实际threadId，无创建错误；未传speed，不修改全局模型配置。
4. 创建后`list_threads(limit=30)`实际找到全部11个ID，逐项model/reasoningEffort/projectId/cwd符合；观察时11个thread均active。09的active是延期建档首轮，不是政策实施授权。
5. 为每个session指定当前具名Spec、依赖/就绪门禁、§9拥有路径、真实66图测试方案、Baseline/Red/Review/隐私/不发布规则、未完成时的具体交接。00先细化合同，07/08先产新DREV；01..06跑各自Baseline/准备输入；10汇总接线/迁移准备，09仅延期记录。
6. `send_message_to_thread`已将实际注册表与CREATED结果交10协调会话；并向已在开发的UI04会话说明共享路径协调和保留其工作，两个调用均成功回执。后续具体合同/设计批复由协调统一回传，不要求十个会话重复申请同一许可。

## 事实边界

- 本主会话只改授权/执行/索引文档，未实现产品。整个本地目录还有其他活跃会话，不能把整工作区差异当本会话修改，也不能声称所有产品文件未变。
- 00具体字段/ER/路由下一修订和07/08新DREV仍未批准；生产实现就绪为BLOCKED。当前具名Spec研发批准与就绪分开记录，不追认未来版本。
- 66图完整人工金标、真实模型各三次效果、DB/原生E2E、独立实现Review、云部署/上传：本主会话NOT_RUN。各session后续Baseline与实现证据由其实际命令单独记录，创建会话不证明任何测试通过。
- 无commit、推送、stash/reset、部署、上传、生产迁库或自动化定时任务。原始风格与现有正常错题复习/补录规则保持。
- 使用实际持久侧边栏session，不冒称collaboration子代理；所有新session模型/档位已实核，当前主会话模型不作切换承诺。速度未指定，具体默认速度NOT_VERIFIED；token/并行收益NOT_MEASURED。

## 文档同步与检查

- 总方案、00..08/10批准块/就绪/生命周期、核心测试授权与阈值、README/STATUS同步；09的DRAFT/延期未改。并行UI04批准/实现保留。
- 新建执行说明、11线程实际配置注册表与本EVD；相关Feature/Behavior/Architecture/UI/发布文档没有本主会话新增产品事实需合并，不把计划写成实现。
- 启动文档本地引用/代码围栏、具名批准/09延期、11项实际注册配置、JSON及空白和SHA检查，结果绑定[执行文档快照与检查](../education/EDU-SESSION-DOC-CHECKS-01.json)。原SPECS-01和CORE-CASES-02只作其当时历史证据，不能作本次授权更新通过依据。
- 初次多文件批准patch因后部hunk回到文件顶部导致匹配失败，未应用任何文件；重排hunk为从上到下后成功。另一处已被先前替换的历史行再次匹配失败，没有产生增量；未据此覆盖文件。校验失败与成功不混写。
- 主范围10份Spec为APPROVED/active（生产前置未齐、未交付），09为DRAFT/active/延期；没有DONE。后续session对自己的Spec形成具体新修订时须保留批准历史，新修订未经确认不能继承旧批准。
