# 裁剪按钮文字对齐验收

2026-11-30 按 [CROP-BUTTON-ALIGNMENT-01](../../completed/BUG-20261130-CROP-BUTTON-ALIGNMENT.md) 复测一个场景。微信开发者工具选择 iPhone 12/13 (Pro) 390×844 逻辑视口，原始风格，用一张合成图进入裁剪并展开精确调整。

| 位置 | 按钮高度 | 修正前文字中心偏差 | 修正后文字中心偏差 |
| --- | ---: | ---: | ---: |
| 重置选区、收起调整 | 44px | −12.02px | +1.02px |
| 取消裁剪、使用裁剪图 | 48px | −6.24px | 0px |

测量使用模拟器原生节点区域和截图中文字像素的纵向中心，负值表示偏上。偏差阈值为 2 个逻辑像素。修复前断言失败，修复后四项通过。两次采集的按钮组和底部操作区高度一致。[修正前截图](before.png) · [修正前节点和截图哈希](before.json) · [修正后截图](after.png) · [修正后节点和截图哈希](after.json)

- 修正前源码为 0.1.22，摘要 `bd0dc77ce42c261ce3ae1e69d0b3195d75acd408280b96cb5a392dfa6501e8b1`。
- 修正后 0.1.23 开发版源码摘要 `23c244e6b6d8cab5620523f2d81c07016b68e4327df55c6136e8a8ca1a88c597`。客户端仅 `pages/learning-photo-crop/index.wxss` 有差异。[上传回执](../client-0.1.23-upload/receipt.json)
- `tools/validate_miniprogram.py` 和 `git diff --check` 通过。小程序源码 1,445,937 字节，20 页。
- 其他机型、主题、场景、真机和可访问性为 NOT_RUN。用户批准仅本次开发版上传沿用单机型结果。[批准记录](../client-0.1.23-upload/operator-authorization.json)
