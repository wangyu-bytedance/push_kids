# DREV-20261130-LEARNING-PHOTO-CROP-01 — 学习截图上传前裁剪

- Status: APPROVED
- Task Spec: [LEARNING-PHOTO-CROP-SPEC-01](../../../../../specs/completed/FEAT-016-LEARNING-PHOTO-CROP.md)
- UI: [UI-001](../../ui/UI-001-parent-miniapp.md)
- Baseline: FDB-20261107-05
- Engineering constraints: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Editable source: [index.html](index.html)
- Viewport/state exports: [审批清单](../../snapshots/UI-001/DREV-20261130-LEARNING-PHOTO-CROP-01/APPROVAL.md)

家长在全屏本批预览里检查自己选中的学习照片。页面主要空间用于真实图片的等比预览。导航、操作、材质及文字延续当前主题。底部左侧为逐张裁剪，右侧为本批确认。

| 场景 | 画面与操作 |
| --- | --- |
| 新增、多图、单图 | 标题「添加照片」。多图显示有序缩略入口和当前位置，单图省去缩略行。底部「裁剪 / 添加照片」。 |
| 补传 | 标题「补传照片」，底部「裁剪 / 上传照片」。已有草稿照片不进入本批编辑。 |
| 裁剪、精确调整 | 标题「裁剪照片」。选区边界对任意截图内容保持可见，四角为 44px 热区。四条边可用带名称的原生滑杆调整，支持重置、可见返回及「取消裁剪 / 使用裁剪图」。确认后回到当前照片且明确显示「已裁剪」。 |
| 读取、导出 | 提供状态文字和取消，读取或导出期间不可重复执行主操作。 |
| 失败、能力不可用 | 导出失败在页面展示并可重试或取消。不可用时预览页显示原因并保留本批确认。 |

照片页消费当前主题的 `pk-canvas`、`pk-nav-*`、`pk-surface-*`、`pk-ink`、`pk-primary-strong`、`pk-on-primary`、`pk-photo-mask`、`pk-photo-ink` 等语义角色。常规操作至少 44px、8px 间距，操作区适配安全区和系统字体。裁剪手柄与滑杆操作同一个选区，切回预览恢复该图的上下文。两档视口为 390×844、430×932，主题与视口分别从项目注册表及版本化矩阵派生。

新增页和补传页共用候选照片页。图中状态及比例为可操作的 HTML 设计模拟，学习材料使用合成示例。微信相册、真实像素导出、原生截图与几何、读屏、字体及真机证据在实施后记录。
