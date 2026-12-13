# EVD-EDU-08-FIX-06 · 历史作答重试与筛选恢复

2026-12-13，[EDU-08-SPEC-02](../../../../active/EDU-08-MISTAKE-MINIPROGRAM-UI.md) APPROVED / active。EDU-MP-ARCH-01、合同 02 与已批 03、SHARED-UI-01、DREV-20261212-EDU-MISTAKES-01、FDB-20261107-05、FEC-20261107-AGENT-DEVICE-MATRIX-03 不变。只处理[第二轮独审](../../REVIEW-EDU-08-IMPLEMENTATION-R2.md) e0dd703d 的 R2-01/02。REQUEST_CHANGES 未关闭。

## 版本

- UNCOMMITTED，codex/feat-001-kebiao-mcp，HEAD 25412ff2605562e52ea65b0aff6e299669c12f8b。修改前保存 [FIX-05 的 11 项](prior/final.sha256) 0bca3f42 与 [163 项](prior/SHA256SUMS) bcc52ca2。原 11 项及 Spec 原件按文件名加 .txt 放在 prior，其他不变项保留原路径。Python hashlib 逐项复算[通过](verify.log)。原稿与批准清单未改。
- subject_revision 为 [final.sha256](final.sha256) 022ccd8875bfa8d269095fbee31956a2767ade6d276d9db2f86883ad9cec830a，11 项。[依赖](dependencies.sha256) e8b7e15e41f2e32dab30790be55d61e9d4f96f2b68d5cb9c97920501880df512，26 项。含 07 并行更新的 records/index.wxml cc642b16，不能引用 FIX-05 的 d18b29bd 作同版宿主。[总清单](../SHA256SUMS)覆盖未跟踪的测试、原有新增文件、Spec 和 EVD。
- 相对 FIX-05 只变更 pages/mistakes/detail.js +120 B、index.js +617 B、index.wxml +23 B、tests/frontend/education-mistakes.test.js 及本域 Spec/EVD。10 项源码合计 69,235 → 69,995 B，净 +760 B。没有新路由、样式、资源、共享组件或其他归属修改。

## 行为及证据

R2-01 失败时单独保存确切 attempt ID。已有 WXML 的 history 点击事件按该 ID 重读，分页失败按原 cursor 重读，页尾不再请求第一页。成功、返回、切面板和切档案均清掉待重试作答。旧版与新版走同一路径，无新增写入。

R2-02 应用筛选时只随当前作用域保留一组已选 ID 和名称，服务端当前页同 ID 优先。目录按 05 的 50 项加全部、未匹配、至多一项页外选择。选择器值和文字一起还原，草稿取消后去除不再选中的临时项。切换档案或重置恢复空条件，不把名称放入查询或本地存储。

从仓库根单进程 Node v22.22.0，接口仅合成桩。单域命令 `TZ=UTC node tests/frontend/education-mistakes.test.js`。TAP 去工作区前缀和行末空白。以下阶段 SHA 均复算 11/11。

| 源码与用例 | 真实结果 |
| --- | --- |
| [Red](red.sha256) 用 prior 源码及 [red.test.js.txt](red.test.js.txt) | [46/50](red.tap)，退出 1。新版与旧版均重复 a1/a0、末页多读及 c51 标签变「知识点」。 |
| [first](first.sha256) 在 prior 上取 first/ 的三个 .txt，沿用 Red 用例 | [50/50](green-first.tap)，退出 0。增加[选择器下标反例](picker.test.js.txt)后[49/50](red-picker.tap)，退出 1，翻页后仍指向旧位置。 |
| [picker](picker.sha256) 替换 [index.js](picker.index.js.txt) | [50/50](green-picker.tap)，退出 0。加入[取消后上限反例](bounded.test.js.txt)后[50/51](red-bounded.tap)，退出 1，临时项残留使选项达到 54。 |
| [bounded](bounded.sha256) 用最终源码及上述 51 项 | [51/51](green.tap)，退出 0。补连续失败、切档案、退出和空结果，最终[52/52](green-recovery.tap)退出 0。 |
| `TZ=UTC node -e 'for(const f of ["mistake-notebook","ai-mistake-check","education-mistakes"]) require("./tests/frontend/"+f+".test.js")'` | [初跑 72/72](regression.tap)、[最终 73/73](regression-final.tap)，均退出 0，跳过及取消均为 0。 |

- `./node_modules/.bin/eslint apps/miniprogram/pages/{mistakes/{actions,index,index.groups,detail,detail.observation},records/mistakes}.js tests/frontend/education-mistakes.test.js`、git diff --check（final 路径及 Spec，限已跟踪部分）、shasum -a 256 -c final.sha256 和 dependencies.sha256 均退出 0。
- `.venv/bin/python tools/validate_miniprogram.py` [初检 1,530,807 B](size.log)、[复测 1,532,387 B](size-final.log) 均退出 1，后一次超 32,387 B。共享树其他路径在变，08 本轮差值单列在上文。`node tools/check_themes.js --output=specs/evidence/education-20261212/EDU-08/fix-06/themes.json` 和同命令改用 themes-final.json 均在源码上限[首次失败](themes.log)、[再次失败](themes-final.log)，退出 1，未生成成功 JSON。主题资产 141,499 B。原始、花园、星际、夜色、海洋、科技均复用同一选择器和控制器，390×844 与 430×932 原生、长字、读屏、焦点、偏好和切换 NOT_RUN。包体归 10 统筹。

## 保留问题及文档

- R2-03 未修。05 的 service.py _legacy_only 按家庭、孩子、题及任一 EDU 明细拒绝整题旧 PATCH / DELETE。education_queries.py 的 legacy 只描述某次作答。较新的手填作答可能仍展示不支持的整题操作，不能据此认定服务端越权。05/00 先核题级权限来源，必要时另行具名审批。未扫完整历史、未禁用纯旧题编辑、未扩字段或权限。
- R1-04 仍部分完成，目录、组内游标和上海日去重数待 00/05 合同。其他 R1 四项由 R2 独立确认已修。未使用最后一轮评审，主会话待新旧路径及依赖固定后安排。[问题记录](../../../../../docs/quality/issues/ISS-20261213-EDUCATION-MISTAKE-FRONTEND.md)保持 open。
- FEAT-017-EDU-20261213-02、BHV-EDU-20261213-02 和 UI-019-EDU-LOCAL-05 已限定上一轮合成验证及默认关闭。协调方需同步本轮重试与筛选证据、混合题限制和包体状态。核对 FEAT-001/016、Architecture、部署边界，本域无新 API、迁移、授权或交付事实。旧路径仍有消费者。未运行重测试、真实 HTTP/DB、原生、模型、真实材料或发布。未提交或推送，未派子代理，成本收益 NOT_MEASURED。
