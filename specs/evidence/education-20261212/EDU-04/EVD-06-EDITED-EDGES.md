# EDU-04 编辑后重新核对图示

2026-12-13 · [定向证据补充](EVD-06-GEOMETRY.md) · [EDU-04-SPEC-02](../../../active/EDU-04-AGGREGATION-AND-CONFIRMATION.md) R3。沿用 02 76aff4da。[04 既有清单](snapshot-06.sha256) 19/19、[同版依赖](dependencies-06-geometry.sha256) 20/20 复核一致。仅新增[隔离探针](probe_06_edited_edges.py)，SHA-256 为 3981bba7df8e15ea801af0d4a612f90e7eec79e783bbea8381458668c667325f。未改生产实现，不另计 Red。

```bash
P=specs/evidence/education-20261212/EDU-04/probe_06_edited_edges.py
.venv/bin/ruff check "$P" && .venv/bin/ruff format --check "$P"
nice -n 15 .venv/bin/python -m pytest specs/evidence/education-20261212/EDU-04/probe_06_edited_edges.py -p tests.conftest -p no:cacheprovider -q --tb=short
```

两项静态检查 exit 0。pytest exit 0，2 passed，0.67s，加载测试夹具时 Starlette 弃用提示。分别将两题均有文字支撑的 AB 改为 AC、仅留第一题的 s1 为图示。两次均实际保存草稿并回读到新内容版本 2，正式确认在原锁内重验依据失败。两例的定义映射、学习、发生、正式提交收据和复习项均为零。只验证合成 SQLite 的确认路径，未测 MySQL 并发或真实图片。已向 10 释放测试时段。

不合并计算其他会话的重叠用例。无产品文档、界面、合同或交付事实变化。归档编辑缺项仍见第六版，独立复评及重套 NOT_RUN，Spec APPROVED 留 active。
