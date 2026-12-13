# EDU-10 小程序原始字节预算与交接 04

2026-12-12 · [EDU-10-SPEC-03](../../../active/EDU-10-MIGRATION-INTEGRATION-ROLLOUT.md) TP-04/07 · [UI05 宿主](../../UI05-EDUCATION-HANDOFF-20261212.md)移交后本地检查。基础提交 `25412ff2605562e52ea65b0aff6e299669c12f8b` 加共享工作树，未操作 Git index。

## 范围和度量

- 执行仓库工具 `.venv/bin/python -B tools/validate_miniprogram.py`，覆盖 apps/miniprogram 全部原始文件。维持 1,500,000 B。UI05 仅余 1,041 B，在途树曾达 1,526,663 B。各会话修改交错，中间截面不能相减当作单一实现收益。
- 主会话逐项核准两张原 PNG 的 R0 无损 DEFLATE 重压和 7 个无运行引用图标原字节移存。两图共减 8,715 B，图标共减 14,533 B。未改尺寸、色彩、采样、路径计数或批准快照。原图另存应用目录外，重压前原始摘要校验、重压后独立 CRC 和解码对比均退出 0。
- 页面使用的 `icon-photo.png` 和主题动态资源保留。审批前按文件名和去扩展名检索应用、工具、测试、构建及当前文档，并核对资源动态路径。七个旧图标仅有 105 处历史引用。冻结证据仍指原路径，按[重放映射](LEGACY-ICONS-04.json)取 docs/design/frontend/retained-assets/legacy-icons 下同名原件。复验 7 个原位置均不存在，新路径大小和 SHA-256 全部一致。未改历史 manifest。
- 10 的 `api.education` 复用云端和本地传输、请求错误和原鉴权。校验孩子与路径、写操作键、双能力和 edu.2 响应。旧路径不自动改协议。新增入口前测试缺函数，补齐后 7/7。合并重复请求处理和本地身份头后 api.js 从接线初稿 8,838 B 到 8,183 B，再到 7,900 B。07/08 各自保留旧批、同页弹层和手工路径，未用压缩源码或跳过计数过门槛。
- 日历图、图标及在途代码变化后仍有 1,503,047 B 的失败。08 去重与传输收敛后 1,499,053 B，settings-daily 再减 279 B。最终复核 [07 全包清单](../EDU-07/host-02/app.sha256) `e1ba0beae5539047d75682992c09e1039596366d4a0c7b170f427741c236f0c2` 前后 233/233，[07 主体](../EDU-07/host-02/final.sha256) 13/13，[08 主体](../EDU-08/host-04/final.sha256) 10/10。22 页共 **1,498,774 B**，余 **1,226 B**。新增页面或控制器必须按新快照再验。

## 文件证据

### calendar-still-life.png

- 74296 → 65860 B，减少 8436 B。320 × 245，原件在本会话受控目录保留为 `calendar-still-life-before-04.png`。
- 原件 `f2636f6673094fec3427f12c27f0039a8a72caaaff73efef057c6df83b7b8589`
- 当前 `31261f6e6ce2f7f4e10dc12bb8078257509da187eda28bccc97f8faadae9094d`
- 解压扫描行 `34edd92b19ce5b7352e93655d2c3368604a705f78299ccfdf4a846a148e4301b`
- 非 IDAT 块 `1264deb7a38d672a3be2c7fbfcd2ae1bba0af6dda240b8889fbfd7879a0eb05d`
- 解码 RGBA `26aefa4b3e9793e0a8b39be130f829423ec0303ef8e03f5207f96d4e294a3fe3`
- 透明通道 `8fe2281c321fe1f716d46a3a61f0dae7c8bdd12cc5feecb5efa460742b38302d`

### settings-daily.png

- 8399 → 8120 B，减少 279 B。220 × 188，原件在本会话受控目录保留为 `settings-daily-before-04.png`。
- 原件 `003eb8a2d92a7809c5ed3e4b1b6a40cdb2d1ab05f08e288a7b21841cd8e3d2a7`
- 当前 `2f7e5c4364e0b0c9694f362c2189416d84a4ef52e3227514849e0251a28cb0ca`
- 解压扫描行 `09295613a63aa7f17068e1dcf15f03c093347dafcae2a2da9b1e723b6c8efeb6`
- 非 IDAT 块 `da2e318f760e02fadcdff3b9dbe983139efa6431bd7495670929fe2541dda4aa`
- 解码 RGBA `3ed92faa612040500b9ba66c55a457d588982bb2d0f7cdc200f85d958ba98632`
- 透明通道 `5f531c0c610b6947446f849e77f0900a148e9cca11f4334e759ee64f6a053f5a`

重压分别运行 `.venv/bin/python -B tools/recompress_png.py apps/miniprogram/assets/illustrations/<文件名>`。对比用 Python 读取 PNG 签名后的所有 chunk，校验各块长度与 CRC32，拼接 IDAT 后 zlib 解压并逐字比较。Pillow 只解码比对原始 RGBA、透明通道和尺寸。非 IDAT 数据包含原长度、类型、内容及 CRC。这里只记录仓库内插图，不含用户材料。

## 复验

```bash
node --test --test-concurrency=1 tests/frontend/{api-error,cloud-transport,education-api}.test.js
node_modules/.bin/eslint apps/miniprogram/utils/api.js tests/frontend/education-api.test.js
node tools/check_themes.js --output=specs/evidence/education-20261212/EDU-10/THEMES-04.json
.venv/bin/python -B tools/validate_design_evidence.py --check-current-policy
set -euo pipefail
for m in EDU-07/host-02/app EDU-07/host-02/final EDU-08/host-04/final; do
shasum -a 256 -c "specs/evidence/education-20261212/$m.sha256" | wc -l
done
node --test --test-concurrency=1 tests/frontend/{api-error,cloud-transport,education-api,record-types,footprints,submission-materials,media-preview,learning-photo-crop,learning-history,education-learning,education-mistakes}.test.js | tail -9
.venv/bin/python -B tools/validate_miniprogram.py
shasum -a 256 -c specs/evidence/education-20261212/EDU-07/host-02/app.sha256 |wc -l
```

全部退出 0。传输 7 项计入串行 11 文件 168 项，不相加。[六主题静态](THEMES-04.json)资源 141,499 B。新批上传、真实模型、原始风格两档原生几何与截图、其余主题原生、真机、上传、独立实现评审仍未完成。07 [宿主证据](../EDU-07/host-02/EVD.md)和 08 [本地接线](../EDU-08/host-04/EVD.md)分别限定适用范围。UI05 历史验收不转移。


## 2026-12-13 · 修复期间的工作树

08 开始处理[五项独立评审问题](../REVIEW-EDU-08-IMPLEMENTATION-R1.md)后，重新运行同一 validate_miniprogram 命令，退出 1，1,504,390 B，超出 4,390 B。原 233 文件工作树已有 8 处变化。上方通过记录只覆盖处理这些问题之前的工作树。08 的原始文件在同目录的 [prior](../EDU-08/fix-05/prior/final.sha256) 按原哈希保存。当前验收保持未通过。

只读测量改用项目外的 zopfli 0.2.3.post1，15 轮，仅对原有 IDAT 解压字节重新编码，逐项验解压一致。calendar-still-life 与 report-growth 估计可再减少 3,713 B 和 3,616 B。此处未写入新资源，也未增加运行时依赖。
