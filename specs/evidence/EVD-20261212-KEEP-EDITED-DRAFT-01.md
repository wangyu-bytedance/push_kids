# 决策 ⑥ · 「先保留草稿」退出重进基线

2026-12-12 · [KEEP-EDITED-DRAFT-SPEC-01](../active/FEAT-001-KEEP-EDITED-DRAFT.md) · [集成回放 P1-04](../active/REVIEW-20261212-POST-INTEGRATION.md) · 本地工作树，HEAD `fdd14d497ec69dd7dabdb6dd25223e04a6b12d16`，Node v22.22.0。

## 观察结果

**两处旧编辑入口均未保留家长修改。** 使用仓库页面加载器、真实输入处理函数和合成 GET 回包。每次打开都新建页面，服务端桩每次都返回独立副本。保留时没有调用 API，页面提示「草稿已保留，未生成记录」并返回。以下为修复前基线，脚本断言复现旧行为，产品预期为重开读回编辑值。

| 入口 | 初始摘要、科目、知识点 | 编辑后 | 保留期间请求数 | 重开 | 产品预期 |
|---|---|---|---:|---|---|
| 确认页 | 原摘要、数学、加法 | 改后摘要、语文、生字 | 0 | 原摘要、数学、加法 | FAIL |
| 历史详情 | 原摘要、数学、加法 | 改后摘要、语文、生字 | 0 | 原摘要、数学、加法 | FAIL |

- 代码核对：[共用按钮](../../apps/miniprogram/pages/submission/draft.wxml)调用[确认页](../../apps/miniprogram/pages/submission/confirm.js)或[历史详情](../../apps/miniprogram/pages/record-detail/index.js)的 `keepDraft`。两者只提示并延迟返回。带 `input_revision` 的[新待处理界面](../../apps/miniprogram/pages/submission/intake.wxml)没有同名保留入口。[路由](../../apps/api/src/push_kids/learning/router.py)中的照片草稿处理上传，确认、解决匹配和保存重试可能正式写入，均不等同于暂存编辑。
- `node --test tests/frontend/draft-subjects.test.js tests/frontend/intake-detail.test.js` 执行 16 项，16 通过，0 失败，0 跳过。该结果只覆盖已有断言。
- 新待处理项运行回放、服务端真实读写、授权和版本冲突、跨设备、六主题原生、真机及云端均为 NOT_RUN。本次只复现旧入口，未实施新合同，也未启动综合评审。

## 可复现命令

从仓库根执行。验收修复时须使用可保存的服务端或契约桩，并改为断言修改正确恢复及正式记录零增量。

~~~bash
node <<'NODE'
const { loadPage } = require("./tests/frontend/harness");
const assert = require("node:assert/strict");
const original = {id:"sid",child_id:"child",state:"pending_confirmation",source:"photo",
  media_count:1,occurred_at:"2026-12-12T01:00:00Z",created_at:"2026-12-12T02:00:00Z",
  proposal:{summary:"原摘要",subject_name:"数学",subject_kind:"learning",source:"照片",
    uncertainties:[],todo_matches:[],knowledge_points:[{subject_name:"数学",name:"加法",
    category:"运算",review_method:"口头回顾",estimated_minutes:3}]}};
const event = (dataset,value) => ({currentTarget:{dataset},detail:{value}});
function values(p) {
  const point = p.data.proposal.knowledge_points[0];
  return [p.data.proposal.summary, point.subject_name, point.name];
}
(async () => {
  for (const entry of ["pages/submission/confirm.js","pages/record-detail/index.js"]) {
    const requests = [], events = [];
    const open = async () => {
      const loaded = loadPage(entry, async (path,opts) => {
        requests.push([path,opts?.method || "GET"]);
        if(path.includes("/subjects")) return ["数学","语文"].map((name,i)=>({name,id:["math","chinese"][i],kind:"learning"}));
        assert.equal(path,"/submissions/sid");
        return structuredClone(original);
      },{wx:{showToast:({title})=>events.push(title),navigateBack:()=>events.push("返回")}});
      loaded.page.data.id = "sid";
      await loaded.page.load();
      assert.equal(loaded.page.data.editing,true);
      return loaded;
    };
    const {page,timers} = await open();
    const before = values(page);
    page.setProposal(event({field:"summary"},"改后摘要"));
    await page.movePointSubject(event({index:0},"1"));
    page.setPoint(event({index:0,field:"name"},"生字"));
    const edited = values(page);
    assert.deepEqual(edited,["改后摘要","语文","生字"]);
    const n = requests.length;
    await page.keepDraft();
    for (const cb of [...timers]) cb();
    const calls = requests.length - n;
    const reopened = values((await open()).page);
    console.log({entry,before,edited,calls,events,reopened});
    assert.equal(calls,0);
    assert.deepEqual(events,["草稿已保留，未生成记录","返回"]);
    assert.deepEqual(reopened,before);
  }
})().catch(e=>{console.error(e);process.exitCode=1});
NODE
~~~

## 本次核对文件 SHA-256

~~~text
5c340c30f9378ab5f6dff5c1c2ad53a266b9618a6b4f19d3551f8503007fb5e5  apps/miniprogram/pages/submission/confirm.js
9595b7a56ba25f6caca8d52503652a80b8f1254de995fb3fdaf8fd18002813c6  apps/miniprogram/pages/submission/draft.js
dd80d51fce9d9183b610767608a91eb93d7351bbc24aebd5a7a370d87f7c0238  apps/miniprogram/pages/submission/draft.wxml
368cc62c9cfe73ab8ff0b7be4d8232186dbc721c407ac718931c1d1286f38126  apps/miniprogram/pages/submission/intake.js
98f7b6f8f1745db890e8d859b01b07ab55ebc80180d29a1339aaab28e6c3bccb  apps/miniprogram/pages/submission/intake.wxml
adc610f55fa5073fec4f49e4eec0d84bfdc333643cf967831fa3483314ec358f  apps/miniprogram/pages/record-detail/index.js
b1a3639333d79c3c1171d477fa3a197b3ceda32f7be454963aad1fbf8b57a874  tests/frontend/harness.js
c55230ee1f76885bb012bcf1e91ab2674046be2c19db91479dbd2b8249eb18f1  apps/api/src/push_kids/learning/router.py
~~~
