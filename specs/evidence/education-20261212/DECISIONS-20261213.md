# Education 待确认修订汇总

2026-12-13 · 等待用户确认。已批准的合同 02、03 和 UI 设计继续有效。下表只汇总新增范围，保留各稿独立版本、验收条件与选择权。编号可分别确认。

| 编号 | 建议批准的版本 | 解决的问题和限制 |
| --- | --- | --- |
| 02 | [第二次集中包第 1–4 项](REVIEW-PACKAGE-02.md) | 辅助判错的已核参考依据单独保存，旧卡按真实发生计数，同组取材支持同键重放，归档前普通草稿可以受限收尾。[本地两项失败](PRIMARY-SQLITE-02.md)对应第 1、4 项。 |
| 03 | [第三次集中包第 1–3 项](REVIEW-PACKAGE-03.md) | 中断只续未完成题片，数学比较式按字面显示且外发检查不放宽，错题按知识点、上海日期真实分组。这里的 03 是审阅包编号，与已批准的 EDU-CONTRACTS-03 分开。 |
| QM | [MISTAKE-QUESTION-MODE-01-R3 及其继承版本和锁序补遗](EDU-00/mistake-question-mode-01-r3/MISTAKE-QUESTION-MODE-01-R3.md) | 混合题须核整题来源，撤回后并发重放按原权限查收据。追加与撤回并发丢失问题已有本地修复，仍有三例并发重试返回 404。[独立复核范围](REVIEW-EDU-QUESTION-MODE-DESIGN-R3.md)限锁序与重放设计。 |
| 04A | [RETIRE-CALENDAR-ART-01](package-04/EDU-PACKAGE-SPEC-04.md) | 保留旧台历图原件，移出小程序，移除已无运行时消费的角色，替换测试夹具的第六张图。保持 1,500,000 字节门槛。[副本全套验证](package-04/FULL-REPLAY.md)通过，实际源码仍超限。 |
| 04B | [WEBP-PREFLIGHT-SPEC-02](package-04/EDU-PACKAGE-SPEC-04.md) | 发布预检仅准入两张 UI05 原件，精确核路径、字节、解码内容和各阶段一致性。其他 WebP 继续拒绝。 |
| H | [LEARNING-HISTORY-01-R2](EDU-00/learning-history-actions-01-r2/LEARNING-HISTORY-01-R2.md) | 正式学习历史只返回已采纳的引文或图像位置。无整页、原图、下载或额外正文读取权限。 |
| A | [EDUCATION-ACTIONS-01-R2](EDU-00/learning-history-actions-01-r2/EDUCATION-ACTIONS-01-R2.md)及[HA-R2-01 更正](REVIEW-EDU-HISTORY-ACTIONS-DESIGN-R2.md) | 逐项判定学习操作资格。错题手填、按次操作和另行学习分别核验。同批不同项可有不同资格，登记未决保存会递增取消版本，异步返回须重读复核。 |

H 与 A 沿用各自 ADR 和端口范围。新增可见页面或超出已批设计的变化仍需 DREV/FEC。以上均不授权真实材料外发、消费、生产迁库、上传或发布。

## 暂不列入批准范围

[正文读取 V](REVIEW-EDU-CONTENT-READ-DESIGN-R3.md)仍缺教材及分组绑定证明。在受控测试中，只读成员持有旧正文 ID 仍可直接读到未确认的编辑。聚合预览、详情及草稿修复不能覆盖这个入口。教育能力保持关闭。题卡事实、未通过的评审、真机与真实金标验收继续独立跟踪，见[协调记录](../../education/EDU-SESSION-EXECUTION-20261212.md)。
