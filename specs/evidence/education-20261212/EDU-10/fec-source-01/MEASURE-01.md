# 教育功能源码包实测 · EDU-10 · 2026-12-13

**当前结果为 FAIL。** [HOST-04](../../EDU-07/host-04/EVD.md) 与 FIX-06 同版 234 文件共 1,539,174 B，超 39,174 B。相对 UI05 净增 40,215 B，其中非资源增 70,792 B，资源减 30,577 B。仅计已验证改动。下方 A 至 D 保留原始比较口径，E 增量另列。

上次测量的 [HOST-03](../../EDU-07/host-03/EVD.md) 与 [FIX-06](../../EDU-08/fix-06/EVD.md) 同版 234 文件共 1,532,387 B，比现行源码上限多 32,387 B。相对 UI05，脚本和模板等增 64,005 B，资源减 30,577 B，净增 33,428 B。未取得该版本微信预览、上传和运行时测量结果。

## 四个版本的比较方法

[逐路径大小与 SHA-256](source-bytes.tsv) 共 241 个路径。各列为实际文件内容字节，0 与短横线组合代表该版本不存在。下表仅列发生变化的 38 个路径，省略共同前缀 `apps/miniprogram/`。四列依次为以下版本，最后一列为 D 减 A。

- A 为 [UI05 交接版](../../../UI05-EDUCATION-HANDOFF-20261212.md)。隔离 worktree 实读 230 项，和交接时开发者工具副本的 theme-source-sha256.json 字节摘要 230/230 一致。保留当时已做的资源优化，不重复计作教育功能的收益。
- B 为 [07 合同 03 对照版](../../EDU-07/contract-03/bytes.json)。在 A 上纳入 07 的两个组件与独立适配、08 的两份独立逻辑。按两域挂载前留存件重建后，逐文件大小和哈希与该 JSON 的 files 239/239 完全相同。08 更早的 package-cancel-03 有三处并行差异，未拿它替换 B。
- C 为 [10 的 APP-05](../APP-05.sha256)，233/233 一致，含 07 HOST-02、08 FIX-05 与 [R0 包体 04](../PACKAGE-04.md)、[R0 包体 05](../PACKAGE-05.md)。其既有测试和 2,791 B 余量止于 C。
- D 为 [07 HOST-03 的完整清单](../../EDU-07/host-03/app.sha256)，实读 234/234 一致。08 FIX-06 仅在 C 上增 760 B，07 HOST-03 增 34,418 B。D 属于联调截面，仍有未完成功能。

| 路径 | A | B | C | D | 净变化 B |
|---|---:|---:|---:|---:|---:|
| `assets/icon-ball.png` | 2,488 | 2,488 | 0 | 0 | -2,488 |
| `assets/icon-camera.png` | 1,740 | 1,740 | 0 | 0 | -1,740 |
| `assets/icon-family.png` | 2,173 | 2,173 | 0 | 0 | -2,173 |
| `assets/icon-leaf.png` | 2,292 | 2,292 | 0 | 0 | -2,292 |
| `assets/icon-refresh.png` | 2,051 | 2,051 | 0 | 0 | -2,051 |
| `assets/icon-shield.png` | 2,159 | 2,159 | 0 | 0 | -2,159 |
| `assets/illustrations/calendar-still-life.png` | 74,296 | 74,296 | 62,147 | 62,147 | -12,149 |
| `assets/illustrations/report-growth.png` | 51,314 | 51,314 | 47,698 | 47,698 | -3,616 |
| `assets/illustrations/settings-daily.png` | 8,399 | 8,399 | 8,120 | 8,120 | -279 |
| `assets/tab-records-key.png` | 1,630 | 1,630 | 0 | 0 | -1,630 |
| `components/knowledge-content/index.js` | 0 | 2,490 | 2,490 | 2,490 | 2,490 |
| `components/knowledge-content/index.json` | 0 | 19 | 19 | 19 | 19 |
| `components/knowledge-content/index.wxml` | 0 | 568 | 568 | 568 | 568 |
| `components/question-source/index.js` | 0 | 1,935 | 1,935 | 1,935 | 1,935 |
| `components/question-source/index.json` | 0 | 19 | 19 | 19 | 19 |
| `components/question-source/index.wxml` | 0 | 491 | 491 | 491 | 491 |
| `pages/mistakes/actions.js` | 2,014 | 2,014 | 2,130 | 2,130 | 116 |
| `pages/mistakes/detail.facts.wxml` | 0 | 0 | 1,218 | 1,218 | 1,218 |
| `pages/mistakes/detail.js` | 8,592 | 8,592 | 10,931 | 11,051 | 2,459 |
| `pages/mistakes/detail.observation.js` | 0 | 3,819 | 7,581 | 7,581 | 7,581 |
| `pages/mistakes/detail.wxml` | 6,882 | 6,882 | 7,413 | 7,413 | 531 |
| `pages/mistakes/index.groups.js` | 0 | 1,610 | 1,659 | 1,659 | 1,659 |
| `pages/mistakes/index.js` | 5,899 | 5,899 | 9,830 | 10,447 | 4,548 |
| `pages/mistakes/index.wxml` | 3,470 | 3,470 | 6,146 | 6,169 | 2,699 |
| `pages/records/index.js` | 23,481 | 23,481 | 22,806 | 22,806 | -675 |
| `pages/records/index.json` | 244 | 244 | 368 | 368 | 124 |
| `pages/records/index.wxml` | 8,651 | 8,651 | 8,651 | 8,806 | 155 |
| `pages/records/intake.js` | 4,528 | 4,528 | 4,528 | 6,035 | 1,507 |
| `pages/records/mistake-detail.wxml` | 3,725 | 3,725 | 3,956 | 3,956 | 231 |
| `pages/records/mistakes.js` | 19,147 | 19,147 | 18,371 | 18,371 | -776 |
| `pages/submission/confirm.js` | 4,970 | 4,970 | 4,970 | 5,568 | 598 |
| `pages/submission/confirm.json` | 134 | 134 | 268 | 268 | 134 |
| `pages/submission/confirm.wxml` | 5,696 | 5,696 | 5,696 | 5,824 | 128 |
| `pages/submission/detail.js` | 10,953 | 10,953 | 10,639 | 10,639 | -314 |
| `pages/submission/draft.js` | 21,280 | 21,280 | 19,870 | 19,870 | -1,410 |
| `pages/submission/intake.education.js` | 0 | 4,415 | 5,990 | 27,855 | 27,855 |
| `pages/submission/intake.education.wxml` | 0 | 0 | 0 | 10,165 | 10,165 |
| `utils/api.js` | 7,950 | 7,950 | 7,900 | 7,900 | -50 |
| 全树含未变化项 | 1,498,959 | 1,514,325 | 1,497,209 | 1,532,387 | +33,428 |

| 归属或类型 | A 至 B | B 至 C | C 至 D | A 至 D |
|---|---:|---:|---:|---:|
| 07 学习与共享组件 | +9,937 | −566 | +34,418 | +43,789 |
| 08 错题与记录子模板 | +5,429 | +14,077 | +760 | +20,266 |
| 10 传输 | 0 | −50 | 0 | −50 |
| 10 资源 | 0 | −30,577 | 0 | −30,577 |

相对 A，D 的 JS 增 47,523 B，WXML 增 16,186 B，JSON 增 296 B，WXSS 不变。D 全部资源 405,234 B，其中 PNG 201,963 B，WebP 61,772 B，JPG 141,499 B。六主题注册表派生的五套新增插画仍为 141,499 B。D 比 Git 基线 25412ff2 的 1,497,188 B 多 35,199 B，这一比较单独用于解释主题脚本的基线。

## E 版 · 进一步挂载

[HOST-04 全部 234 项](../../EDU-07/host-04/app.sha256)相对 D [只有六项变化](../../EDU-07/host-04/bytes.txt)，共增 6,787 B。记录页 index.json −124 B、index.wxml +138 B、intake.js +390 B，确认页 confirm.js −154 B、intake.education.js +5,795 B、intake.education.wxml +742 B。主增量含退出清理、冲突后本页保留、重入查原收据、已选明细校验、聚合考点、旧图不可用提示、只读发现与上海时间。跨进程、归档草稿和动作精确授权未齐。不能为节省字节去掉原键、题源版本或跨主体清除。资源无变。D 的每项大小、摘要加上述六项与 E 清单即可复核全部路径。

## 还能减少多少

[07 逐功能测算](../../EDU-07/host-03/BUDGET.md)列出 21,865 B 控制器增量与 10,165 B 新模板。入口和确认页其余净增 2,388 B。先合并可证明一致的批次读取、错误恢复和重复模板，保留页面重入鉴权、四版本取消、编辑后重核、来源分页和收据恢复。旧录入、详情与手填仍有真实消费者。08 已合并批内详情和独立详情的事实模板，仍须区分指定作答重试、历史分页和旧题操作权限。不能把这些状态合成同一请求。

R0 已移存 7 枚无消费者图标 14,533 B，三幅图按原扫描行重编码累计省 16,044 B。仅移存项离开运行目录，原始路径和 SHA 见上述 04、05 记录。现有 WebP 仍由主题注册表学习、上传和预览引用。剩余 PNG 用项目外 zopfli 0.2.3.post1 保留扫描行试算合计最多省 7,068 B，五个主题 JPEG 用 jpegtran 3.2.1 保留标记、重启间隔及像素的熵编码试算再省 4,360 B。两项均只在内存测量。合计 11,428 B，全部做到仍有 20,959 B 缺口。抽测三图改行滤波比原扫描行方案多省 281 B，与前项重叠。没有批准或落盘这组优化。静态引用推测不能证明动态样式可删，不计作收益。

## 可重复核验

在仓库根目录执行。下列脚本检查清单各列以及 D 的文件集、大小和哈希，生产继续变化时会显式失败。

```bash
.venv/bin/python -B - <<'PY'
from pathlib import Path
import csv, hashlib, json
base = Path("specs/evidence/education-20261212")
with (base / "EDU-10/fec-source-01/source-bytes.tsv").open() as stream:
    rows = list(csv.reader(stream, delimiter="\t"))[1:]
assert len(rows) == len({r[0] for r in rows}) == 241
for col, count, size in [(1,230,1498959),(3,239,1514325),(5,233,1497209),(7,234,1532387)]:
    items = {"apps/miniprogram/"+r[0]: [int(r[col]),r[col+1]] for r in rows if r[col+1] != "-"}
    assert len(items) == count and sum(v[0] for v in items.values()) == size
    if col == 3:
        assert items == json.loads((base / "EDU-07/contract-03/bytes.json").read_text())["files"]
    if col in (5,7):
        manifest = base / ("EDU-10/APP-05.sha256" if col == 5 else "EDU-07/host-03/app.sha256")
        assert {k:v[1] for k,v in items.items()} == {k:h for h,k in (l.split("  ",1) for l in manifest.read_text().splitlines())}
    print(col,count,size)
e = {str(p): [len(b:=p.read_bytes()),hashlib.sha256(b).hexdigest()] for p in Path("apps/miniprogram").rglob("*") if p.is_file()}
m = base / "EDU-07/host-04"
assert {k:v[1] for k,v in e.items()} == {k:h for h,k in (l.split("  ",1) for l in (m/"app.sha256").read_text().splitlines())}
assert set(e)==set(items) and len(e)==234 and sum(v[0] for v in e.values())==1539174
assert {k:(items[k][0],v[0],v[0]-items[k][0]) for k,v in e.items() if items[k]!=v} == {k:tuple(map(int,vals)) for k,*vals in (l.split() for l in (m/"bytes.txt").read_text().splitlines() if l.startswith("apps/"))}
print("E",len(e),1539174)
PY
.venv/bin/python -B tools/validate_miniprogram.py
node tools/check_themes.js
```

两个门禁本次各自退出 1，分别在源码总量与 check_themes.js 第 66 行失败。不能从断言前已执行的部分推断六主题通过。

另以只读 `tools.release.frontend.scan_client` 分别检查 A、D、E，均在允许文件类型检查抛出 ReleaseError。对比 CLIENT_SUFFIXES，仅 `assets/illustrations/record-books.webp`（24,152 B）和 `record-camera.webp`（37,620 B）不在集合内。两项在 A、D、E 同 SHA。此错误早于发布工具的源码上限判断，须由发布负责人另案核对，不能顺手放开后缀或跳过候选扫描。未调用 CLI、实际构建、上传或云端服务。
