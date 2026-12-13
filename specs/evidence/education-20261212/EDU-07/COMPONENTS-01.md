# EDU-07 → 08 / 10 · 共享组件接线 01

**已在 records 与 submission/confirm 注册，尚未验证原生挂载。** EDU-07-SPEC-02、SHARED-UI-01、DREV-20261212-EDU-LEARNING-01 与 EDU-CONTRACTS-02 均已按[集中包](../EDU-10/REVIEW-PACKAGE-01.md)批准。共享展示和授权语义见[已批交接](SHARED-UI-01.md)。本文件只指定前端内部的显示参数与意图，不另定义公共 DTO。UI05 已完成正式交接。[最小装配说明](host-01/HANDOFF.md)及[定向证据](host-01/EVD-07-HOST-01.md)记录本轮状态。

## 入口

| 注册名与相对小程序根目录的路径 | 宿主一次传入的 frame | 输出 intent 的 action |
| --- | --- | --- |
| knowledge-content · /components/knowledge-content/index | stamp、view（已通过 02 校验的单个 ContentView 片段）、expanded 布尔、hasSource 布尔 | toggle 切换展开，source 请求选择出处 |
| question-source · /components/question-source/index | stamp、ref（校验通过并与题匹配的 SourceRef）、locator（题号及小问文字，仅展示）、state、previous 和 next 布尔、mediaStamp | open、previous、next、retry、close。仅显示出来的动作有效 |

- 07 在记录与 submission 局部页面注册，08 在独立错题页消费。记录错题子模板使用 07 的宿主注册，08 不写主宿主。若需全局注册仅交 10。绑定 `frame="{{...}}"` 与 `bind:intent`，detail 仅含 `{stamp, action}`。无页面直连网络、读写 Storage、打日志或确认学习的代码。切换时用 null 清空整个 frame。
- stamp 是本次宿主内存中的单次视图标识，用非空、不复用的字符串。宿主持有家庭、孩子、材料批次、revision、题及小问、内容版本 / 片段、作答、来源、媒体变换与请求代次。任一变化、离页、取消、失权都须使旧 stamp 失效、清理临时文件和焦点锚点，重核异步完成时的当前作用域。宿主重新查当前 stamp 后才响应 intent，不能由展示题号或来源索引授权。不要把 ID、URL、票据或材料放入 stamp。
- 显示层接收**已校验的一片内容或一个来源**。宿主只选出该页所需的资料。禁止把整批结果、预览短链或媒体对象放进 frame。遇 summary_only 只展示只读核实摘要，未识别模板只显示不可用。unknown_fields 与 unasked_fields 分别处理；正文、分行诗句、句段、可见/未知边和考点按角色显示。页号、续片、只读/AI 标签和焦点由宿主控制。默认 slot 供宿主按已批准稿插入有权限的原笔迹、原图等独立观察，不能从规范字、译文或参考答案推测原答。
- question-source 的 state 为 closed、loading、ready、expired、missing、failed、forbidden。图源由宿主在本次下载并核对成功后设置 mediaStamp 等于 stamp，默认 slot 仅渲染单张本地、宽度 100%、display:block、widthFix 的当前上传画布，无内边距、旋转或二次裁剪。题框为千分比坐标转百分比。宿主切源前先清空旧 slot，禁止旧画布和新题框混用。普通文字和家长编辑文字分开标注，只展示相应引文，失权不回显，只有过期和暂时失败可重试。子组件不拉图、不接受远端 URL。08 的原答、订正、批注、首错与家长决定仍在外层，错题结果保留同页。
- 10 在 utils/api.js 负责协商 education-2 与 education-2.1、edu.2 信封、身份与错误。合同 §8 在 /api/v1/children/{child_id}/education 下的 GET /content/{content_id}?part=…、/batches/{batch_id}/questions/{question_id}/sources?revision=…（limit / cursor）、/batches/{batch_id}/questions/{question_id}/sources/{source_id}/preview?revision=…、/occurrences/{occurrence_id}/sources 和既有受控下载 / 临时文件清理。01 负责题归属和变换版本，02 负责内容结构。宿主按稳定游标续读、校验前后版本与目标，实际 HTTP 校验及映射未联调。

## 交接条件

[组件版本的 14 项独立测试](EVD-07-COMPONENTS-01.md)通过。组件共 5,522 B。合并快照 [02](bytes-02.json) 共 1,507,447 B，超出 7,447 B。按同一清单扣除 07 后仍超 1,925 B。10 需在 UI05 交接后统筹同用途旧分支替换、兼容与包体复测，保留 1,500,000 B 上限。该次尚未挂载或原生验收。

[03 实施与接线](contract-03/EVD-07-03.md)已在后续明确批准后解除 C01–03 暂停。随后 UI05 已恢复本批错题详情的同页弹层，以正式交接版本为准。C04 的 cn2: 身份兼容由 04 和 10 核对，见[协调记录](../../../education/EDU-SESSION-EXECUTION-20261212.md)。
