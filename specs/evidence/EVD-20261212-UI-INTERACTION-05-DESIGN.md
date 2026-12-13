# EVD-20261212-UI-INTERACTION-05-DESIGN

- Date: 2026-12-12
- Stage/status: design APPROVED / inheritance verification PARTIAL
- Spec/architecture: UI-INTERACTION-SPEC-05 + DREV05组合已批 / UI-INTERACTION-ARCH-02既有批准保持。
- Approved by/at/evidence: 项目用户，2026-12-12，本会话明确「批准 Spec05 和设计05，继续落地」。绑定05固定index SHA bdb266651b5b613d6bb461546b51a08edc35c09a6c4dd545aa5392c780d72056与04未变区域显式继承；不追认04本身批准。继承验证未完成，不提前记PASS。
- User annotations: S02-review每日任务“这里也需要支持折叠”；独立学习建议卡“删除”。
- Source/contract: [05 index.html](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05/index.html)、[FRONTEND-SPEC](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05/FRONTEND-SPEC.md)、[集中错题预览](../../docs/design/frontend/prototypes/DREV-20261212-UI-INTERACTION-05/mistake-review.html)。
- New exports: [UI-001 APPROVAL](../../docs/design/frontend/snapshots/UI-001/DREV-20261212-UI-INTERACTION-05/APPROVAL.md)；[UI-019继承](../../docs/design/frontend/snapshots/UI-019/DREV-20261212-UI-INTERACTION-05/INHERITANCE.md)。

## Baseline and exact scope

Baseline是04固定index SHA `dd2dacb9f7aea7c287c86c1e0bf9947943b0b328c613cc663d9a671a4eb777e8`、模板 `f4eb780f4df8ee88aba893ae33e040042ec9419f2977a98af1cd0da1e9b7592c`及1431张旧PNG。04未批准，本次不追认；旧文件全部只读。04稿每日任务没有折叠、底部有独立建议卡，是用户本次批注直接定位的设计baseline，不冒称生产Red。生产原defaultSections真实按remaining_count>0，05遵循它，不误改为total_count。

只新增05源/窄导出和继承核验脚本、今日真实PNG、05清单/继承声明、本文；主Spec、索引、当前态和生产文件由主会话负责，本切片未改。每日任务复用原型现有fold，三分区独立；未完成默认展开，空/全完成收起，手动展开可撤销。删除未确认独立建议卡/查看动作，不删除服务、API、历史、自动提示或已有待学Task。已有Task场景本稿未覆盖，保留历史批准/证据和记录删除路径，不冒充新验收。

## Verification log

| Check | Actual result |
| --- | --- |
| `python3 .../05/render.py --check-only` | PASS，双尺寸真实Chrome交互/几何/零外部请求检查。 |
| `python3 .../05/render.py` | PASS；33个today场景×六主题×双视口=396张基础图，286张续屏，共682PNG / 57,457,612字节。 |
| `python3 .../05/verify_inheritance.py` | PARTIAL；1431旧PNG逐hash通过；390双源未变区域全部像素匹配，430在midnight/S09-photo发生间歇差异后停止全矩阵重试。焦点/活动页假设未证明为根因，不冒称已修复。 |
| `python3 .../05/verify_inheritance_dom.py` | PASS补证；1431旧PNG逐hash、63个非today场景×六主题×双视口=756次main DOM完全相同。失败场景430/midnight/S09-photo以全新页单次实验RGB差异为空；根因仍NOT_PROVEN，综合像素结果保持PARTIAL。零外部请求/运行错误。见inheritance-results.json。 |
| ruff check/format | 最终PASS；4 Python files already formatted。 |
| 05新manifest（默认批准校验）、04两manifest allow-pending；current policy | PASS；05默认命令实际DESIGN_EVIDENCE_VALID，04仍待批不追认。 |
| 原生/真机/读屏、真实业务权限/并发/模型、生产预算、云端交付 | NOT_RUN；设计准备不能替代这些验收。 |

记录/设置/UI-019明确继承04固定源、两manifest及真实hash，批准目标是Spec05+DREV05组合包。validator不允许跨manifest目录Export，05只在UI-001列新今日导出，UI-019放继承声明；不通过旧路径伪造新导出校验通过。05 index SHA `bdb266651b5b613d6bb461546b51a08edc35c09a6c4dd545aa5392c780d72056`；source SHA `6acbb4dad634dddf044e1d711912963b4f16beced401820695b78888258ea95f`。固定源未因批准或辅助检查改动，无旧PNG复制。集中错题预览wrapper五个目标实际可达；不将3B待批准目标误报为已批准或现行原生。

失败过程：最初验证脚本使用Python3.9不支持的zip(strict)后移除；RGBA差异空alpha可能掩盖比较，改为RGB后实际发现不稳定差异；尝试blur/活动页与scroll归一后390全量通过，430仍失败，停止继续猜测修复，转定点实验与全DOM补证。临时诊断图已移至/tmp，不纳入评审资产。上述都属于设计检查脚本，不修改04/05固定业务源。
