# 错题整题模式与重放设计复核 R3/3

2026-12-13，独立只读评审 question_mode_design，主会话整理。REVIEW-20261028-01，基线 25412ff2605562e52ea65b0aff6e299669c12f8b。**APPROVE 限锁序与重放设计**，无新增确认缺陷。实施效果和用户批准另计。依据 FEAT-005/006/017、BHV-048、[原报告](REVIEW-EDU-QUESTION-MODE-DESIGN-R2.md)和[撤回问题记录](../../../docs/quality/issues/ISS-20261213-EDUCATION-WITHDRAWAL-SNAPSHOT.md)。

审阅 [MISTAKE-QUESTION-MODE-01-R3](EDU-00/mistake-question-mode-01-r3/MISTAKE-QUESTION-MODE-01-R3.md)，[最终清单](EDU-00/mistake-question-mode-01-r3/DRAFT-MISTAKE-QUESTION-MODE-01-R3-FINAL.sha256) 803063f492805a99d6bd4b06d7aa9cae07ab06b7140347e3409b6e94f697c6c0 与内层均 3/3，最终输入 84/84。原输入 80/82，用 05、10 原件恢复 82/82。05 REVIEW-05 为 48/48，修前后各 33/33。修订、基线与证据共六件必要，未增加生产实现。

- QM-R2-01 已在设计中修正。独立终止探测释放全部锁，再鉴权，依序锁家长范围、批次、题与作答、幸存者或空范围，再核历史与库存，最后登记。登记后只复核同范围已持锁，无法证明时不启用。
- QM-R1-01 已有部分实现证据。service.py 360–419、510–512 及 assisted.py 222–244 提前锁读幸存者。核读 [MySQL 探针](EDU-05/qm_rr_05.py)与两份 JSONL，四例从误删转为保留手填、题版 3。
- QM-R1-03 设计已回应，实现仍 FAIL。两例同摘要和一例异摘要并发仍为 200/404。service.py 453–480、580 以及 education_operations.py 355–380、521–525 尚未按候选统一锁读完整响应片与原根，库存首次取锁仍在登记后。

后续实测探测后提交或撤权、响应片损坏、库存缺失、回滚与重入锁范围。未独立启动数据库，未验证新接口、客户端或交付。当前草案继承原稿及 R2、锁序补遗，并按 R3 替换冲突时序。设计置信度高。收益 NOT_MEASURED。
