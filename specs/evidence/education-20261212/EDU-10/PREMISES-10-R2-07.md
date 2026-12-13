# EDU-10 第二轮 · 重新核对数据库就绪前提

2026-12-13 · 对 [06 实施快照](REVIEW-06.sha256) 的复评早报。依据[开发协议 §8](../../../../docs/ai/DEVELOPMENT-PROTOCOL.md)，先记录可推翻原判断的观察和处理边界。06 的 95 项原件已按原清单在本机仓外保全，包括更新合成材料说明前的 Spec。此文不授权变更，不是修复通过结论。

## 可独立复现的两条反例

- EDU10-R2-01。启动前失败能阻断启动，无法推出运行中重新检查时安全。bootstrap/app.py 的启动和 /health/ready 都会调用 verify_cloud_schema。检查前把会话工厂标成 False 后，健康 0037 也有可观察的 0035 窗口。06 的旧 worker 仅在标记为 True 时才排除新输入。评审实测作业被领后失败、模拟云页被删除。本域在原实现的独立内存库用真实 sessionmaker 按同一顺序切换标记，检查前、中、后三个会话最终仍是 True、False、True。即使缩短检测时间，第二个会话也不会自行恢复。
- EDU10-R2-02。相同列名、类型与可空性不保证缺省写入结果相同。旧 MistakeInput.contract_version 采用 deferred + FetchedValue，旧请求省略该列；服务读取时对非空值拒绝旧操作。实测在 SQLite 内存库仅把该列重建为可空 VARCHAR(12) DEFAULT 'edu.2'，重新 create_schema 仍 ready=True。评审另在版本库实测旧 POST 和重放冲突且留有错误的上传草稿。不能只针对字符串 edu.2 设置黑名单。

原样运行以下探针需从仓库根执行，首次未传 PYTHONPATH 导入失败，补路径后退出 0。仅用内存库，不触及已有文件库、真实媒体或云端。复现依赖 06 的旧内部方法，后续应改用正式测试的检查交错点。

```bash
PYTHONPATH=apps/api/src .venv/bin/python -B - <<'PY'
from sqlalchemy import inspect
from push_kids.platform.database import Database
from push_kids.platform.config import Settings
from push_kids.persistence.models import Base
from sqlalchemy.schema import FetchedValue
d=Database(Settings(PUSH_KIDS_ENV="test",PUSH_KIDS_DATABASE_URL="sqlite:///:memory:"))
d.create_schema()
with d.session_factory() as old:
    d._set_education_readiness(False)
    with d.session_factory() as during:
        d._set_education_readiness(True)
        with d.session_factory() as new:
            print("retained flags", [s.info["education_schema_ready"] for s in (old,during,new)])
with d.engine.begin() as c:
    tables=[t for t in Base.metadata.tables.values() if t.name.startswith("edu_")]
    names=[t.name for t in tables]
    print("education",len(names),sum(len(t.c) for t in tables))
    for t in tables+[Base.metadata.tables["mistake_inputs"]]:
        for col in t.c:
            if col.server_default is not None: print("ORM default", t.name,col.name,type(col.server_default).__name__)
        for col in inspect(c).get_columns(t.name):
            if col["default"] is not None: print("sql default",t.name,col["name"],col["default"])
    c.exec_driver_sql('ALTER TABLE mistake_inputs DROP COLUMN contract_version')
    c.exec_driver_sql("ALTER TABLE mistake_inputs ADD COLUMN contract_version VARCHAR(12) DEFAULT 'edu.2'")
d.create_schema()
print("ready after drift",d.session_factory.kw["info"]["education_schema_ready"])
d.engine.dispose()
PY
```

## 所有运行期消费者

按 06 前后工作区 `rg -n education_schema_ready apps/api/src/push_kids` 共 17 文件 21 处，其中平台发布一次，其余 20 处使用标记。未知值不能用 None 代替，is True 和 is not False 会走不同分支。

| 责任 | 当前文件及行 | 未核状态下的风险 |
|---|---|---|
| 请求能力与旧学习写 | bootstrap/education.py 135，learning/service.py 390、1414，learning/commit.py 293 | 新路由隐藏仍不保证旧提交不会接管新版数据，映射读取也可能被跳过 |
| 错题读写 | mistakes/intake.py 69，mistakes/service.py 63、345 | 错题读忽略版本，旧题级操作跳过已有新版作答校验 |
| 领取和过期媒体 | agent_processing/worker.py 276、707 | 两处排除都可能退化成真，删除发生在提交以前 |
| 归档清理 | data_management/worker.py 191，material_analysis/service.py 66，persistence/education_operations.py 110，mistakes/sources.py 166，curriculum_progress/service.py 1612，knowledge/ordered_collections.py 718，knowledge/education_targets.py 737 | 可能先执行外部删除或漏清子表后继续旧清理 |
| 学习、定义与共享清理 | learning/education_service.py 129、1158，knowledge/catalog_repository.py 671，knowledge/canonical_cleanup.py 105 | 旧模式对来源、正式映射和清理范围的处理不同 |

## 可验证的修正边界

1. 仅精确核验的 0035 对业务表示旧库，只有完整新版才表示扩展。初始未核、重新核验中的工作状态、失败均须与旧库区分。串行化同一 Database 的核验，避免过期成功覆盖后来的失败。健康同版复查继续使用上次已证结果，不临时改低版本。校验完成后一次发布结果。数据库重建、版本变化和失败时，旧会话不得带着旧结论继续执行。首检或失败不得因未设置键而误开放。
2. 明确覆盖工厂创建的旧会话、已开启事务、切换后重用、旧查询已选出对象再外删、作业领取和旧写。事务层保护只限本 Database 的会话，不改全局 SQLAlchemy 行为，不引入通用回调或外呼持锁。外部删除还须在逐项发起前确认当前授权，不能依赖事务回滚撤销已经发送的删除。检查失败与业务抢占必须有明确先后边界。维护迁移仍须按原流程停写。跨进程运行中擅自迁库不在本轮承诺。
3. 按冻结的 0036/0037 对所有新增及该次改动的列核验默认语义。实测 33 张表共 359 列，仅 edu_inputs.cancel_revision 显式缺省 0。其余不应出现非空默认表达式。另核 mistake_inputs 的 subject_id、contract_version，缺省须是没有默认值或真实 SQL NULL；引号内的 'NULL'、空字符串、函数和生成表达式都不能冒充 SQL NULL。FetchedValue 不表示已声明数据库默认值。原未改的整个旧库默认值与无关表不在此修订范围。保留方言真实表达差异，禁执行反射所得表达式。
4. 验证应含受控屏障交错、反复健康检查、不同实例互不干扰、故障后重检、旧会话不复活；精确旧版零教育表读取、真实旧操作仍可写，扩展库旧写拒绝接管；两库正常升级、版本化与未登记库的错误默认值、取消时钟、独立可空列、旧 POST 同键回放和数据库前后像。原首轮四项同版回归，跨租户、无媒体外发、无真实作业。

当前仅记录 06 的反例。正式评审报告和主会话范围确认后单独留 Red、修正及复验记录。
