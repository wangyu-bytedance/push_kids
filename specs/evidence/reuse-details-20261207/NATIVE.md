# 复用明细与题目 — 原生证据

仅本地微信开发者工具原生模拟器；不替代生产数据联调、真实微信双账号、物理设备或读屏。测试夹具使用合成孩子和名词复数材料，无儿童真实正文或图片。

## 来源与执行

1. `uv run python tools/prepare_theme_native.py /private/tmp/push-kids-reuse-native-20261207`，冻结生产输入SHA清单。测试副本保留生产WXML/WXSS；config/API和Page的装载生命周期由既有工具替换为离线夹具。不得将副本上传。
2. `node specs/evidence/reuse-details-20261207/native-runner.cjs 390 --prepare`，只在副本App增加nativeDetailsApply/Geometry/ActionSetup，供官方自动化桥接调用。生产源码没有这些方法。
3. 官方DevTools `cli auto --project … --auto-port 9631 --trust-project`，CUA切换设备。390档工具标记iPhone12/13(Pro)，430档标记iPhone14/15ProMax；每次测量均以原生wx.getWindowInfo验证精确390×844 / 430×932，不能据名称声称真实iPhone14验收。
4. `node …/native-runner.cjs <width> --hold`输出节点几何、computedStyle和官方截图；每组断言当前路由、theme、viewport、必需/缺省节点、水平边界、正文≥14px及动作触区≥44px。PNG未经处理，截图像素比例与逻辑视口区分。Today原“完成”按钮33px文本按钮由既有44px act-done-hit包裹，检查真实命中容器；本次新入口独立≥44px。
5. `node …/native-runner.cjs <width> --actions`使用官方Element.tap，跨组件用Element.getElements；每主题实际展开答案、材料下一页/上一页，保留展开答案；报表/独立计划的三视图、记录、只读确认、今日共九条来源路径分别进入原题目页并返回。动作GET为合成响应，非GET直接拒绝，未点击提交反馈、删除确认或学习确认。原编辑/确认语义由既有前端回归验证，原生编辑保存未执行。

每主题最终26状态：正文、答案、材料加载/错误/空/缺来源、题目错误、只读长文、资料分页；两inventory宿主×三视图；独立计划菜单/只读/删除和报表菜单/删除；记录、只读确认、无例子卡片、今日首屏、反馈面板与滚动后入口。390的matrix150组加matrix-extra六组；430的matrix156组。报表五态和滚动入口已在修复夹具后重采，最终matrix合并替换对应SHA；试跑与重采来源单独留在native-trials，不重复计入终态分母。

## 已完成与限制

- 390×844：156状态组PASS（150+6），60动作行PASS；全六主题，零节点无效/水平越界/截图失败。`native/390/matrix.json`、`matrix-extra.json`、`actions.json`绑定同一source-sha256.json。
- 430×932：156状态组PASS，0失败/无效；60动作行PASS。两档312组全部PNG和来源摘要已逐项校验，[verification](verification.json)。
- 六主题新例子区域及目录入口对比度分别最低4.55/4.59；[计算值](affected-contrast.json)。全量前端含六主题恢复/切换回归PASS；[原生偏好](native-preference.json)测得store/当前页/持久化ID一致、25 bytes，未另做真实重启。资源与payload见[contracts](theme-contracts.json)。
- 真机iOS/Android、系统大字、读屏、真实账号跨家庭/图片owner、云端新GET主路径：NOT_RUN。

## 首次试跑与修正

最初把createSelectorQuery对象放入跨上下文App.callFunction导致“object could not be cloned”，随后改为副本App内定义helper、仅传JSON；helper未重编译、缓存路由/首屏家庭引导、报表夹具缺children均曾导致试跑失败，修正后以原生route/theme/viewport断言重新采集。原生导航完成早于画面/路由稳定，初120ms检查过早；跨组件Page.getElements的深选择器实际只返回component，随后按官方Element.getElements选到button后重跑。上述失败不计最终通过分母。

初390触控断言错误地把原完成按钮文本高度当命中容器；改为核对既有44px容器后重跑。本次长入口原固定94px会换行，生产样式改为auto，遵循获批DREV02自然宽度；最终两档来源摘要均覆盖该调整。合成GET仅覆盖动作所需材料/题目，返回旧tab时可能出现夹具未定义GET提示；这不是生产API联调，不能把该场景称全流程业务PASS。

独立复评发现App上下文直接对报表组件setData时，跨上下文数组在WXML长度读取异常，出现“条目与空态并存”。仅私有副本组件增加applyNativeReviewFixture(serialized)，在组件自身上下文JSON.parse后setData；生产组件不变。重采五个报表场景×六主题×两视口60组，增加result-head存在、empty缺省断言，数量与互斥状态恢复。初首屏Today截图部分主题未覆盖新入口，另增滚动入口12组，断言其top≥80、bottom≤视口高度−80并留PNG。原冲突图保留native-trials/report-cross-context，不能用于最终PASS。

最后抽样发现Today合成dashboard遗漏todo_count，导致有卡片仍显示“没有到期内容”；仅补todo_count=1后重采今日首屏、反馈、滚动入口两档六主题共36组，替换相应终态SHA，组数仍312。重采来源在native-trials/today-recapture；修正不涉及生产数据或代码。
