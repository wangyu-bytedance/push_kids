# 旧全量两项404 — 诊断与处置

- 原证据：add-three-today-20261207/python-default.log，两项test_review_materials在POST /api/v1/submissions期望202却得404；此前整轮1487PASS/144SKIP/2FAIL，保持FAIL。
- 实际诊断：检查失败栈、该模块app/client fixture、tests/conftest.py child/family_headers fixture，以及learning路由和create_manual/create_photo的scope/活动孩子/媒体凭据校验。原日志没有响应正文、响应错误代码或该请求对应数据库前像，无法把404可靠归因到某条拒绝分支；不猜是“材料开关关闭”、已有缺陷或本维护新增。
- 可确认边界：失败发生在材料生成/本维护调用之前的提交入口；测试使用独立内存库和合成家庭。闭合catalog维护模块没有接入该HTTP路由，也未改生产学习/身份/材料能力默认值。这是调用图证据，不单独证明零关联。
- 复验：原两项孤立2PASS；包含原材料完整模块和新维护/相邻合同的多次定向75/76PASS。新Spec02审前默认完整组合1491PASS/144SKIP/335.04s，原两项均在该整轮执行并通过。评审修复后最终全量另见python-final.log真实终态。
- 诊断状态：PARTIAL / ROOT_CAUSE_UNCONFIRMED / NOT_REPRODUCED_IN_CURRENT_REPLAYS。当前全量PASS不表示旧故障定根因或原失败不存在；孤立重测也不替代整轮。
- 处置：保留旧FAIL和原始日志，不为未复现404改生产代码，不放松202断言、不删除测试、不绕过门禁。后续重现时保存脱敏响应错误、同家庭/孩子存在及active前像、测试顺序/时钟/设置哈希，再定位。当前新Spec02是否可执行依据最终同版本完整回放、定向/真实MySQL与独立R2评审，不把“未复现”写成历史修复PASS。
- Owner: 主会话；A-05诊断已执行，原因确认仍缺证据，不能追认已修复。
