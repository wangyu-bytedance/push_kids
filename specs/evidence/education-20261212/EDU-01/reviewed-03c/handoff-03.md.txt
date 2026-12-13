# EDU-01 本地实现交接

范围为 [EDU-01-SPEC-02](../../../active/EDU-01-QUESTION-SEGMENTATION.md) 与获批 02、03。主会话统一合并文档与审查，EDU-10 管理迁移、装配、worker、pipeline 和回滚。下列调用均以服务端构造的 ActorScope 为准。除编辑与取消用例外，领域参与方与调用者共用 Session，不独立提交。

## 装配与处理

- 10 按迁移版本装配 material_analysis.router.build_router。01 持有 readQuestions、readQuestion、readField、readSources、previewSource、editQuestion、cancelPending。使用 education-2，取消同时需要 education-2.1。10 负责全局错误封套、Idempotency-Key 单头、可读可写与就绪门禁。未注入编辑失效回调时禁止编辑。旧学习 content 下载仅适用学习，错题本机下载缺同范围受控通道，本地 fail closed。云预览只用既有私有存储 60 秒授权，不在证据中保留链接。
- 04/05 启动图片批时先 flush 旧提交，写正确 intake_actor、kind，调用 service.begin_upload。学习冻结实际 auto/manual_confirm，错题在选择前无授权。结束上传由实收校验和授权 owner 调 freeze_input，重验计划摘要、数量、顺序、媒体引用和绑定，再排队。同一输入从 uploading 到 queued 推进 cancel_revision。0 图仅非空学习文字直接冻结。10 仅在扩展版就绪时给旧 worker 和自动媒体清理加 NOT has_education_input，覆盖失效及已取消记录。真正合规清理由 10 依共享关系单独演练。
- 10 在事务外按实际上传摘要与解码方向取 snapshot_page，按两种 skill 的 LocateBinding 限定别名、版本和选区。QuestionLocator.locate 只消费获准的原文、区域、角色和在先父题，实际身份由宿主分配。确认空白须有相应图像位置并显式提供 confirmed_blank_roles；不可见和未观察分开。question_shards 返回分片与 Continuation，target_shards 在第 401 个原子目标报 needs_split，调用者保留已处理范围并传对应 Continuation。question_key、rejected_keys 供后续核对。真实模型调用、版本清单、选区授权、令牌估算和指标计算由 10 负责，本轮没有实际模型结果。
- 10 先 reserve_shard 预留本次上界并提交，外部 I/O 不持事务。处理片后 publish_shard 或 fail_shard，携原 job_id / attempt / lease / shard / fingerprint。租约须使用数据库实值。已成功同片返回 False；成功题源不重复追加。finish_analysis 在发布事务内复核版本、租约、剩余片和取消时钟，写提案版、阶段和理由，随后作业 owner 完成旧 job/sub。只有服务临时故障在预算内可恢复；队列与退避由 10 实施。queue_retry 接下游已确认的可恢复未决集合，重验媒体、剩余预算和领取上限后切回 queued。复用已存题源的重试在领取后先调用 resume_analysis 校验输入、作业、版本、原图及预算余额，实际付费前仍须预留。真实消费仍关闭。
- 04/05 按 current_batch / batch_snapshot 取 02 / 03，学习调用者注入 counts(db,input_id)，由 04 提供聚合前目标数及未决数。source_owners 最多 400 个实际来源。get_evidence 最多 20 题，写前使用 lock=True。05 核有效历史作答关系后调用 historical_evidence，额外复核物理题、版本与逻辑题。04 核有效 occurrence 链后用 learning_history_sources 按页查最多 50 对来源和物理题，仅返回逻辑键、版本和来源顺序。
- 单事务单次时钟负责人为以下用例之一。发布由 finish_analysis，错题决定由 advance_decision，已学保存由 mark_learning_progress，其他活动草稿和收据变化由 04 调用 bump_cancel，均不应重复推进。取消由 cancellation.cancel_pending 在授权和幂等重放之后核对原客户端四版本，才调用 04 cancel_drafts 或 05 cancel_pending，再由 10 stop_education_job 停旧租约，01 关闭分片并记收据。编辑用新的 revision 撤销旧自动学习授权，先调用 04 cancel_drafts 或由 10 分流调用 05 invalidate，随后由 10 重排未决，须保护已确认和已保存历史。缺依赖不启用新写。

## 公共正文核对建议

FEAT-001 旧直接候选与 FEAT-017 旧单科/转录上限仍是旧路径事实。新增本地材料题层只在新协议上验证，不能替换已交付描述。FEAT-016 的上传图、裁剪坐标及限制不变。Behavior Catalog 增补原图证据归属、旧取消版本拒写和已存历史保护。Architecture 记录 01 的七张受限表、两分流共享题源，以及外域通过服务而非 ORM 访问。API 以 00 冻结协议为准。UI、前端设计与发布文档未改。实际默认启用范围、MySQL 全链迁移和真实评测由协调方按其版本确认。

## 后续协同补充

- 03/04 传入 00 的 BookSnapshot 类型调用 freeze_book 和 read_book。按已授权的当前输入与科目核对，只接受同版同摘要的重放，缺失返回 None。教材身份、单元或主题和目录完整性须另外核证。01 不调用目录或猜测来源。
- 04 已存根收据用 batch_receipt_scope(db,scope,batch_id,revision)，按当前版返回 input_id 和 cancel_revision。已取消批仍可核该范围，发起人和收据关系继续由 04 逐项核对。该端口不给草稿和原图读取权限。
- 10 在原 DeletionRequest 已冻结授权事务中调用 service.purge_education(db,family_id,child_id)，仅 0037 就绪时启用，先移除上下游引用。本域复核冻结状态，先清字段、来源和分片，后删子题、父题、教材、页和输入，不删其他域与媒体，不提交。没有新删除入口。
