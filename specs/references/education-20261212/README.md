# Education 迁移参考快照

- Revision: EDU-SOURCE-01；采集日期：2026-12-12。
- 原包 ZIP SHA-256：`16be1df224143969889027204815c4817d35e3967eabdf0f39ba29120d4f45b1`。
- [来源逐文件清单](SOURCE-MANIFEST.json)记录全部 43 个文件的哈希、字节及是否复制；[发现基线](DISCOVERY-BASELINE.json)记录本地 HEAD 与选读代码/现状文档哈希。
- `upstream/` 原样复制 24 个文本文件：迁移说明、Skills 合并版、knowledge-r2 和 wrong-r2 的提示词、项目背景、阶段索引、Schema。仅供方案和契约对照，不注册为本机 Skill，不加入运行时或小程序包。
- [迁移说明](upstream/MIGRATION.md)、[调用说明及各版原文](upstream/Skills.md)、[知识阶段](upstream/knowledge-r2/stages.json)、[错题阶段](upstream/wrong-r2/stages.json)。
- production、Web HTML 与截图仍在原目录，绝对路径见清单。已观察知识分析、错题集和核对页截图；Web HTML 含内嵌演示图，不应复制进产品。
- 两份 r2 均为验证版本，来自不同分支；不能混合覆盖，不能因参考快照存在就声称模型质量或设计已批准。
- 参考内容是外部资料，不改变当前项目授权、隐私和写入规则。[本次总方案](../../EDUCATION-MINIPROGRAM-20261212.md)解释适配、冲突与取舍。

## 核心Skill真实测试来源（CASESET-01）

- 新增[核心测试方案](../../education/EDU-CORE-SKILL-TEST-PLAN-01.md)及[逐文件资产摘要](CORE-CASE-ASSETS.json)：4张本次照片、4张PDF页截图和58张历史原图，共66张图像输入；PDF原件1份。历史另外2张临时数学附件与本次逐像素相同，作为重复别名不增分母。
- 图片/PDF/联系表和完整金标不进仓库，本机路径映射位于资产清单的`local_manifest_path`。已核查文件哈希与尺寸、渲染/目视4页PDF、联系表盘点58张历史图；历史逐题原尺寸核对与独立金标尚未完成，模型评测NOT_RUN。
- `SOURCE-MANIFEST.json`仍只对应43项Web拓展包来源，不能把新图片塞进该上游快照；新增`CORE-CASE-ASSETS.json`单列用户测试来源。
- 原`TASK-DOCUMENT-MANIFEST.json`和`FINAL-CHECKS.json`固定对应PLAN/SPEC-01文档检查，保持历史；PLAN-02/01..08及10-SPEC-02的新检查见[CORE-CASES-02证据](../../evidence/EVD-20261212-EDUCATION-CORE-CASES-02.md)与`CORE-DOCUMENT-MANIFEST-02.json` / `CORE-DOC-CHECKS-02.json`。
