# EDU-10 · 修复期间的无损资源与包体核验 05

2026-12-13 · R0 · 基线 25412ff2605562e52ea65b0aff6e299669c12f8b。主会话仅核准下述两份现有 PNG 的存储重压。对应 [EDU-10-SPEC-03](../../../active/EDU-10-MIGRATION-INTEGRATION-ROLLOUT.md) TP-04/07，[前一截面](PACKAGE-04.md)保留原测试与超限记录。未改前端计数规则、设计原件、历史批准清单、图像内容或项目依赖。

## 原始字节和重放

| assets/illustrations 下的原文件 | 当前输入 B | 输出 B | 减少 B | 像素 / 模式 |
|---|---:|---:|---:|---|
| calendar-still-life.png | 65,860 | 62,147 | 3,713 | 320×245 RGBA |
| report-growth.png | 51,314 | 47,698 | 3,616 | 320×213 RGBA |

- [逐项 SHA-256 与校验值](ASSETS-05.json)的 prior_file 从本次会话的库外证据根目录解析，原件另存于 asset-05/ 下，按原文件名读取。原 calendar 使用 04 重压后的 31261f6e，report 使用 UI05 交接后的 6c56b3b6。旧 [04 检查点](HANDOFF-04.md)的 69 项原件在库外 checkpoint-04/ 按仓库原路径重放，包含当时的 Spec 与文档。05 不回写旧清单。
- 实际使用项目外 uv --no-project --offline --no-build 隔离环境中的 zopfli 0.2.3.post1，15 轮。先检查签名和每块 CRC32，拼接原 IDAT 后解压，对同一扫描线字节生成 DEFLATE，保留全部非 IDAT 原块原顺序。两文件均验通过才按原权限逐个替换，替换前再次逐字比对当前文件和备份。另用本地 zlib 和 Pillow 11.3.0 在写入前后校验每个 CRC、非 IDAT 原字节、解压扫描线、模式、尺寸、解码 RGBA 与透明通道，全相等。原文件保留，未采用旧图替换新图。
- 前置原文件清单 SHA-256 为 6f726fa4a614f7589ec4e6e85501d86b71310910f7239724c2114dd4d5b123e0。将 [05 文件清单](APP-05.sha256)两行按 JSON 的 prior_sha256 替回即得。233 个路径仅这两行不同，实减 7,329 B。该截面的应用和 11 个测试也在库外 asset-05/tree/ 留存。

## 同版结果

08 在途修复时先测得 1,504,390 B，重压前再测 1,504,538 B，两个检查均退出 1。重压后 validate_miniprogram 退出 0，22 页，1,497,209 B，距离 1,500,000 B 上限余 2,791 B。check_themes 退出 0，六主题，assetBytes 141499，netGrowth 21。图像和界面外观没有新增变化。11 份前端测试串行 184 passed / 0 failed / 0 skipped，应用 233 项和[测试输入](TESTS-05.sha256) 11 项前后均一致。

```bash
set -euo pipefail
d=specs/evidence/education-20261212/EDU-10
shasum -a 256 -c "$d/APP-05.sha256" | wc -l
shasum -a 256 -c "$d/TESTS-05.sha256" | wc -l
node --test --test-concurrency=1 tests/frontend/{api-error,cloud-transport,education-api,record-types,footprints,submission-materials,media-preview,learning-photo-crop,learning-history,education-learning,education-mistakes}.test.js | tail -9
shasum -a 256 -c "$d/TESTS-05.sha256" | wc -l
shasum -a 256 -c "$d/APP-05.sha256" | wc -l
.venv/bin/python -B tools/validate_miniprogram.py
node tools/check_themes.js
```

这是 08 修复过程中的截面。全日去重、真实组目录、七八域最终联调、两档六主题原生与真机均未验。不得据本次结果关闭[独立评审问题](../../../../docs/quality/issues/ISS-20261213-EDUCATION-MISTAKE-FRONTEND.md)或认定可交付。无新增 API、数据模型、处理策略或发布流程，Feature、BHV、架构与发布手册沿用[04 核对记录](CURRENT-FACTS-04.md)。
