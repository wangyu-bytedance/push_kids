# EDU-04 只读成员与学习编辑副本隔离

2026-12-13 · R3 · [EDU-04-SPEC-02](../../../active/EDU-04-AGGREGATION-AND-CONFIRMATION.md) §9、TP-04/05 · [FEAT-002](../../../../docs/domain/features/FEAT-002-family-collaboration.md) 第 5 行 · [冻结合同](../../../education/EDU-CONTRACTS-01.md) 第 54、66、203–205 行。主会话已核本域拒绝只读成员访问家长编辑副本、分页前过滤及聚合直读隔离。沿用原权限，不增加角色、入口或跨域读合同。**本域合成 HTTP 验证通过，独立内容入口仍交 02，整链未验收。**

## 版本

- 基线 25412ff2605562e52ea65b0aff6e299669c12f8b。[前版](snapshot-06.sha256)对应[逐字节副本](preserved-06.sha256)，修改前 19/19。与前版相比仅 learning/education_service.py、tests/integration/test_education_confirmation.py、具名 Spec 改动。原 11 个已跟踪、8 个未跟踪文件均列入 SHA，未动 Git 暂存区。
- [本版](snapshot-07.sha256) 8554d03a9937794f7400e7afd3bd6e3a59ff83c5610b750da5f674b7b8f29062，19/19。[原件](preserved-07.sha256) 0232024b77d7d968f17eec9094c688539bbc9d480b89cfc13bc5ced1b03d2634，19/19。[联验后依赖清单](dependencies-07.sha256) 776c9d145eb368a1d45e8c93a398b8087fec3f55e59023967194aa882344a4e6，采集后 20/20。其他 owner 的并行依赖未冻结，不推定未来版本。
- 04 源文件 SHA 56300f9c，测试 b7729d14，Spec ec410059。前版只读缺陷在 aaf65304，原失败测试文件 SHA 727735df。测试使用 app fixture 的隔离内存 SQLite、test provider 和真实 API 路由。家庭身份走本地调试成员绑定，不用 X-Family-ID 代替 viewer，无请求上下文覆盖。未访问真实家庭、图片或外部服务。

## 真实失败与修正

最初执行 PYTHONPATH=apps/api/src nice -n 15 .venv/bin/python -B - 的独立 TestClient 探针，exit 0。合成家长用 save_draft 修改名字、边界和内容，随后同家庭 active viewer 按真实 GET 读取，结果如下。仅记录状态与合成标记检出情况。

| 读取 | 前版 | 本版 04 |
| --- | --- | --- |
| readDraft | 200 返回编辑结构和正文 | 403，未编辑及已消费时也不下发 |
| previewLearning | 200 检出已改名称 | 200，查询锚点与 limit 前过滤未决编辑及排除行 |
| readAggregate | 200 检出已改边界与新内容 ID | 未决编辑 404，未改稿与正式行可读 |
| members / points / resolutions | 均 200，未见上述正文标记 | 从同一聚合可见范围读取，未决编辑 404 |
| 02 readContent | 已知未决新 ID 可 200 取正文 | 02 原路径，独立整改待验证，本版不签通过 |

单独阻止 readDraft 无法遮住已替换的聚合摘要。04 在同一读取快照使用已查数据库中的成员角色，无新增角色查询。viewer 的聚合只允许 proposed、needs_confirmation、accepted，过滤与分页同一 SQL。草稿和聚合详情均在返回前复核。预览与子页游标作用域绑定编辑可见性，角色降级后旧页拒绝，已学来源游标不动。锁读与成员授权分开，写入仍经原锁及当前管理者或编辑者授权。历史关联、正式提交、成员所属家庭及归档规则不放宽。

## 命令与结果

```bash
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k viewer_cannot_reopen
P="apps/api/src/push_kids/learning/education_service.py tests/integration/test_education_confirmation.py"; .venv/bin/ruff format $P && .venv/bin/ruff check $P && .venv/bin/ruff format --check $P && git diff --check -- $P
nice -n 15 .venv/bin/python -m pytest tests/integration/test_education_confirmation.py -q --tb=short -p no:cacheprovider -k 'viewer_cannot_reopen or preview_does_not_mix or split_uses_real or merge_only_verified or archive_keeps_existing or worker_only_auto or confirm_one_new_definition or aggregate_source_edges or pending_root_is_readable'
```

- 首条首次 exit 1，1 failed、70 deselected，readDraft 实得 200，要求 403。初修后权限断言通过，确认正例使用了不符合原题的改名而被原任务守卫拒绝，exit 1。测试通过第二次真实编辑恢复原对象后才确认。加共享内容例时传入 params 覆盖 URL 上的 limit，未取得续页，1 failed、1 passed。改为同一 params 显式传 revision 与 limit，2 passed、70 deselected。保留原守卫。
- 第二条 Ruff 修整测试文件后，两文件 lint、format --check 及 git diff --check exit 0。未跟踪文件另比前版清单和原件，未将 Git 空 diff 当作代码验证。
- 第三条加入排除、恢复和同一 accepted 行成员游标降权重验，exit 0，13 passed、59 deselected、1 Starlette 弃用提示，5.18s。两组新增 HTTP 测试从 viewer 到 editor、manager 再降级。验证只读成员无确认权、零事前正式记录，家长恢复原名确认后正式摘要、成员、发生来源仍可读。另一例真实拆分，共用同一内容 ID，首项未决、次项已接受，viewer 的 limit=1 仍返回正式项且无假续页。降权前聚合和成员游标均 422，重新读成功。其余定向覆盖拆并、归档、收据恢复、自动资格与读取快照。

## 未闭合边界

已将 02 独立内容地址的实证与夹具路径回传主会话、10、00。即使隐藏名称及内容 ID，降权者仍可能知道旧 ID。需 02 按已核授权分别验证未决、历史草稿、已接受及共用引用，07 核角色切换时已有缓存与晚到响应。04 未改其他域、UI、ER、接口字段或发布配置。

对照 FEAT-001、FEAT-002、BHV-003/004/005/015 及架构与发布规则，学习域原只读编辑副本偏差已修，独立正文读取仍属同一政策的缺项。共享 Feature、Behavior、Architecture、UI 和发布文档交主会话统一处理。原[归档编辑失败和独立评审意见](EVD-06.md)仍开放。独立复评、双账号真机、MySQL、全量 pytest/mypy/架构套件、实际图像和三轮模型评测、部署、上传、提审与发布均 NOT_RUN。Spec 保持 APPROVED、active，未云交付。
