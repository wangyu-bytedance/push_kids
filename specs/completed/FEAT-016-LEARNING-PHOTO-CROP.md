# FEAT-016 — 学习截图上传前裁剪

- Status: DONE
- Development delivery: 微信 0.1.22 开发版，2026-11-30 10:43:32（北京时间），[官方上传回执](../evidence/client-0.1.22-upload/receipt.json)。按 GOV-002 从 VERIFYING 归档，独立验收为 PARTIAL。
- Risk: R1，变更限于小程序学习照片输入，沿用同一学习上传合同，可随客户端版本回退。
- Owner / Implementer / Verifier: Codex
- Reviewer: 主会话按本 Spec 定向核对。
- Date: 2026-11-30
- Spec revision: LEARNING-PHOTO-CROP-SPEC-01
- User confirmation: 产品负责人，2026-11-30，回复「好的按照这个方案落地」，对应上一条 FEAT-016 Spec01 + DREV01 确认请求。
- Affected Feature IDs: 新增 FEAT-016，扩展 FEAT-001 的照片学习录入。已核对 FEAT-012 的足迹原图与 EXIF 合同。
- Feature current-state documents: [FEAT-001](../../docs/domain/features/FEAT-001-push-kids-mvp.md)、[FEAT-016](../../docs/domain/features/FEAT-016-learning-photo-crop.md)。
- Feature baseline revision: FEAT-001 `FEAT-STATE-20261105-KNOWLEDGE-SUCCESS-12` 的「单次照片学习记录」与当前工作区两入口代码；FEAT-016 新功能，基线 N/A。
- Feature merge owner: Codex

## 前端影响和设计审批

- Frontend impact: yes。选图后出现本批预览和可选裁剪。
- Frontend engineering impact: yes。新增本地编辑/导出状态、切换与失效保护，影响两个上传入口。
- Affected UI IDs: UI-001。当前依据为 [UI-001 的 State and interaction contract](../../docs/design/frontend/ui/UI-001-parent-miniapp.md#state-and-interaction-contract)。
- Frontend baseline revision: FDB-20261107-05，已批准。
- Frontend engineering constraint revision: FEC-20261107-AGENT-DEVICE-MATRIX-03，已批准。
- Proposed Design Revision: DREV-20261130-LEARNING-PHOTO-CROP-01
- Editable design source: [交互原型](../../docs/design/frontend/prototypes/DREV-20261130-LEARNING-PHOTO-CROP-01/index.html)
- Design source SHA-256、viewport/state exports: [审批清单](../../docs/design/frontend/snapshots/UI-001/DREV-20261130-LEARNING-PHOTO-CROP-01/APPROVAL.md)记录源与全部导出哈希。390×844 / 430×932，六主题各 10 个状态。
- Prototype status: APPROVED
- Approved Task Spec revision / Approved Design Revision / Design approval evidence: LEARNING-PHOTO-CROP-SPEC-01 / DREV-20261130-LEARNING-PHOTO-CROP-01 / 2026-11-30 用户回复「好的按照这个方案落地」。
- UI current-state merge owner and evidence: Codex，已回写 [UI-001](../../docs/design/frontend/ui/UI-001-parent-miniapp.md) 和 [实施证据](../evidence/EVD-20261130-LEARNING-PHOTO-CROP-01.md)。
- Quality dimensions: 组件、表单、本地文件生命周期、触控与可访问性、原生几何、WeChat DevTools 与真机、资源、隐私、错误反馈。简体中文及放大字号按 FEC。图表、动画无变更。
- Quality requirements: 常规控件至少 44px、正文至少 14px，操作组间距至少 8px，安全区内可达。主题来自同一注册表。小程序源码 ≤1,500,000 字节。可见照片最多 9 个引用，每次裁剪仅解码和导出一张。禁止持久化图片或路径、base64 和新的 UI 依赖。TP-04–07 保存几何、截图、字节数、主题同步/恢复和隐私核查。
- Approved deviations / permitted implementation deviations: none
- External design dependency: none

## 1. 问题与目标

家长选中一张学习截图后只能提交整图。截图里的菜单、通知栏或无关区域会一起上传。希望选图后能直接框出要保留的内容，预览裁剪结果，再按现有步骤提交学习记录。

实施前，[记录页](../../apps/miniprogram/pages/records/index.js)会直接把微信选到的临时文件加入表单，[补传页](../../apps/miniprogram/pages/submission/detail.js)会立即补传到原草稿。两个入口都从相册或相机取图并共享 9 张的提交上限。[足迹导入](../../apps/miniprogram/pages/footprints/imports.js)读取相册原图，用于解析 EXIF，另属 FEAT-012。

## 2. 范围和可观察行为

| 场景 | 预期结果 |
| --- | --- |
| 新增学习记录或补传选中照片 | 打开本批预览。多张可用缩略图逐张切换。所有照片默认保留整图，直接点「添加照片」或「上传照片」即可确认本批。拍照及相册照片使用相同入口。 |
| 选择「裁剪」 | 从整张图或本张上次有效选区开始。自由拖动四角，或用「精确调整」分别改变四条边。重置恢复整图。选区始终限制在图像范围内。 |
| 使用裁剪图 | 本机导出，预览显示该张所选范围与「已裁剪」。可再次从同一源图调整，避免重复重编码。全图选区复用本张整图。其余照片及原顺序保留。 |
| 取消、系统返回、选图为空或失败 | 取消裁剪回本批预览并保留上次确认；预览返回则放弃本批。本地已有照片、学习内容、孩子和时间保持，原补传草稿与已上传图片保持。此时零上传、零草稿或分析写入。 |
| 读取、生成或能力异常 | 生成中禁用重复提交。失败保留当前调整，提供重试或取消。裁剪不可用时仍可显式确认当前批次。已确认裁剪的照片发生网络失败时，在入口和草稿状态仍有效的会话内让家长重试同一文件。文件失效或草稿状态不明时先刷新，提示家长确认或重新选图，避免静默切换文件或盲传。 |
| 确认本批 | 新增页把确认的文件加入原表单，由家长再点「提交整理」。补传页将确认的文件交给原草稿的上传流程。选中的裁剪图才参与上传、AI 和后续原始材料回看。 |

首版范围为学习记录照片（包含截图）的上传前编辑。上传后的重裁、足迹照片、聊天文件导入、自动裁边、旋转与滤镜均在范围外。服务端媒体拒绝规则、家庭与孩子作用域、幂等、单个分析任务、手动录入及家长确认学习的规则继续生效。

验证后新增 FEAT-016 当前状态，更新 FEAT-001 的照片录入事实、BHV-002 和 UI-001 两入口及 Change Reference。复核 BHV-013/020、FEAT-012、架构、测试与发布文档的表述，记录本次对应证据。现有「选图成功后立即入表单或补传」语义由本批确认替代。

## 3. 影响图

新增由 `records/index.js` 发起，补传由 `submission/detail.js` 发起。两处共享同一照片预览/裁剪页和本地裁剪运算。现有 `api.js` / `cloud-media.js` 消费最终文件路径。当前测试入口为 [learning-history.test.js](../../tests/frontend/learning-history.test.js)、[p2-records.test.js](../../tests/frontend/p2-records.test.js) 和 [cloud-transport.test.js](../../tests/frontend/cloud-transport.test.js)。

## 4. 设计与取舍

### 调用关系

```mermaid
flowchart LR
  R["新增记录"] --> P["微信选图"]
  D["补传照片"] --> P
  P --> E["本批预览 / 裁剪"]
  E -->|添加照片| F["现有本地表单"]
  E -->|上传照片| U["现有草稿上传"]
  F -->|提交整理| U
  U --> B["现有媒体校验与分析"]
```

### 时序

```mermaid
sequenceDiagram
  actor P as 家长
  participant H as 新增或补传入口
  participant E as 本批照片页
  participant C as 微信本机画布
  participant U as 现有上传路径
  P->>H: 拍照或从相册选择
  H->>E: 传入有序的临时文件引用
  opt 对某张裁剪
    P->>E: 调整选区并使用裁剪图
    E->>C: 按图像坐标导出选区
    C-->>E: 本机临时文件
    E-->>P: 回显裁剪结果
  end
  P->>E: 添加照片或上传照片
  E-->>H: 返回有序的确认文件
  opt 补传确认或新增表单提交
    H->>U: 按原合同上传确认文件
  end
```

### 状态机

```mermaid
stateDiagram-v2
  [*] --> Picker
  Picker --> Review: 选中至少一张
  Picker --> Closed: 取消或空结果
  Review --> Loading: 选中照片并开始裁剪
  Loading --> Editing: 读取成功
  Loading --> Unavailable: 读取失败或能力不可用
  Editing --> Exporting: 使用有效裁剪选区
  Editing --> Review: 取消裁剪或使用整图
  Exporting --> Review: 保存本张裁剪并回显
  Exporting --> Error: 导出失败
  Error --> Exporting: 重试
  Loading --> Review: 取消裁剪
  Exporting --> Review: 取消并使本次导出失效
  Error --> Review: 取消裁剪
  Unavailable --> Review: 切换照片
  Unavailable --> Confirmed: 确认当前批次
  Unavailable --> Closed: 返回
  Review --> Confirmed: 确认当前批次
  Review --> Closed: 返回
  Confirmed --> [*]
  Closed --> [*]
```

### 架构

```mermaid
flowchart TB
  subgraph Client["小程序学习照片输入"]
    H["入口页负责表单或草稿及上下文"] -->|页面 EventChannel| E["照片页负责单批选区与临时输出"]
    E --> C["微信文件和 Canvas 2D 能力"]
    E --> T["现有主题注册表与页面主题适配器"]
    H --> U["现有上传适配器"]
  end
  U --> Server["现有学习媒体入口与家庭校验"]
```

照片页持有有界编辑会话，页面间只传临时文件引用与入口意图，路径不进入 URL、业务日志、持久化或分享数据。入口使用一次性结果和调用上下文代数，取消、销毁、孩子或目标草稿改变后均丢弃迟到回调。裁剪输出按归属释放，已移交且用于提交或重试的文件由原上传入口管理。操作每次只解码当前源图，导出采用服务器已接受的图像类型和现有单图大小上限（默认 10 MiB）；超出本机资源能力、像素裁剪不合法或输出不可用时给出可恢复提示。方向校正、屏幕坐标到源图坐标和输出像素一致性必须用合成图验证。新扩展点封闭，仅两个已知学习宿主使用。

| 方案 | 取舍 |
| --- | --- |
| 共享预览页与本机 Canvas 2D，推荐 | 多图只多一次批确认，两个入口交互一致，可保留任意比例的截图内容。需验证方向、内存、坐标映射及临时文件。 |
| 使用微信固定比例裁剪 | 实现小，但比例限制可能截断长截图正文。见[微信小程序 API 类型声明](https://github.com/wechat-miniprogram/api-typings/blob/master/types/wx/lib.wx.api.d.ts#L4549)。 |
| 上传后在服务端裁剪 | 会先发送截图中待移除的部分，同时涉及存储和 API 合同，超出本次局部范围。 |

## 5. 预计文件与替换

| 路径 | 行为 |
| --- | --- |
| `apps/miniprogram/pages/records/index.js` | 选图后接共享页，确认后再追加文件和更新幂等键。 |
| `apps/miniprogram/pages/submission/detail.js` | 选图后接同一页，确认后沿现有补传和 finalize 路径。 |
| `apps/miniprogram/app.json` 与 `pages/learning-photo-crop/` | 注册共享页面，承载预览、编辑、主题与导出。裁剪坐标与编码逻辑由此页面目录持有。 |
| `tests/frontend/` | 补齐双入口、裁剪结果和异常流程的可观察契约。 |
| Feature、BHV、UI-001、Spec 与证据 | 核对与更新验证过的事实及交付状态。 |

两处「选择器直接把文件交给表单/上传」的生产路径统一经过本批确认。现有票据、云 claim、本地 append、finalize 保持一个入口。

## 6. 验收与验证计划

| Test point | 验收标准和方法 | 当前结果 |
| --- | --- | --- |
| TP-01 批处理 | 先观察行为测试 Red。多选、拍摄、多轮追加、取消、9 张边界。证明裁过与未裁过的文件有序进入两入口，本批确认前零网络写入。纯文字、授权和预存草稿回归。 | PARTIAL，两入口 Red 2 项按预期失败，自动回归和 044 云联调通过，新增提交前与补传确认前均零写入。系统相册、相机和授权待验。 |
| TP-02 裁剪运算 | 使用具有可辨识四角的 PNG 和带方向的 JPEG 验证宽/高/长图、出界、最小选区、全图复位、连续重新裁剪的实际输出像素。 | PARTIAL，选区测试、6 项合成图片实际像素和原生 EXIF 6 样本通过；各设备和其他方向的原生处理待验。 |
| TP-03 失败与并发 | API 缺失、打开失败、导出失败/过限/迟到、重复点击、返回、切换孩子、上传失败重试。断言裁过的图不会被整图替代，已确认内容与草稿一致。 | PARTIAL，导出失败、过限、迟到、两入口取消、切换孩子及上传重试有自动证据。两档模拟器的加载、导出、失败重试与能力缺失覆盖全部六主题。系统异常与真机恢复待验。 |
| TP-04 自动检查 | `npm test`、`npm run lint:miniapp`、`python3 tools/validate_miniprogram.py`、`python3 tools/check_architecture.py`、`node tools/check_themes.js`、token 生成器幂等和批准 manifest 校验。 | PASS，前端 435 项，静态检查、主题预算、token 幂等和批准设计清单通过。 |
| TP-05 六主题原生 | 两个视口、全部适用状态及长内容、触控、读屏和字体放大。保留原生节点尺寸、操作间距、不溢出及截图，检查慢加载、返回、深色对比度和安全区。 | PARTIAL。发布源码的两档、六主题、十态共 120 组模拟器节点和截图 PASS，含缩略图、滑杆同步、操作尺寸和安全区。实际触屏手势、读屏和系统字体待验。 |
| TP-06 隐私和预算 | 源码/素材字节、一次解码、主题切换/恢复、返回清理、错误与日志中无图片路径、服务端回看只出现被选择版本。 | PARTIAL，源码和素材预算、路径及清理测试通过，044 新增和补传的私有回看确认只存所选版本，取消后四张均无法获得预览。真机资源与主题恢复待验。 |
| TP-07 真机 / 交付 | iPhone 14 或更新机型及代表性 Android 的相册、相机、长截图及选区可读性。按前端发布手册核对覆盖本范围的开发上传；体验、审核、正式分别记录。 | 0.1.22 官方预览和开发上传 PASS，上传包体 1,361,175 字节。体验版、真机、审核与正式发布 NOT_RUN。 |

## 7. 实施计划与收尾

1. 先用两入口的行为测试证明上传前确认缺失，再固定选区与像素结果测试。
2. 接入共享页和本地导出，验证正确结果、取消与错误恢复。用双入口回归和原生检查确认行为。
3. 合并验证事实并记录交付。按匹配云端上传证据评估 `DONE` 与归档，独立记录设备和业务验收。

实现范围已随 0.1.22 开发版交付，归档于 `completed/`。[实施证据](../evidence/EVD-20261130-LEARNING-PHOTO-CROP-01.md)保留自动化、原生模拟器、云联调和设备缺项。体验版待管理员选择，真机验收在体验版配置后进行。

### 候选阶段证据

- `node --test tests/frontend/learning-history.test.js tests/frontend/p2-records.test.js tests/frontend/cloud-transport.test.js`，现有行为基线 26/26 PASS。
- `python3 docs/design/frontend/prototypes/DREV-20261130-LEARNING-PHOTO-CROP-01/render.py`，两视口交互走查及 120 张候选导出 PASS。
- `python3 tools/validate_design_evidence.py --allow-pending --manifest docs/design/frontend/snapshots/UI-001/DREV-20261130-LEARNING-PHOTO-CROP-01/APPROVAL.md` 与 `python3 tools/validate_design_evidence.py --check-current-policy`，候选证据和当前策略 PASS。
