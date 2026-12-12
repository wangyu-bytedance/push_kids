const api = require("../../utils/api");
const { localParts } = require("../../utils/date");
const { claimDraftPhotos } = require("../../utils/cloud-media");
const { chooseLearningPhotos, discardCrops, photoContext, assertPhotosAvailable } = require("../learning-photo-crop/selection");
const { evidence, decide, open, occurred, write, confirm } = require("../mistakes/actions");

const freshKey = () => api.newIdempotencyKey("mistake");
const input = id => `/mistake-inputs/${encodeURIComponent(id)}`;
const blank = () => ({
  photos:[], regions:[], numbers:"", index:0, page:0, subjects:[], date:localParts().date,
  mode:"marked", question:"", answer:"", note:"", error:"", receipt:null, busy:false, again:false
});
function selection(m, draft) {
  const body = { input_revision:draft.revision, mode:m.mode, record_another_event:m.again };
  if (m.mode === "numbers") body.numbers = m.numbers.trim().split(/[，,、\s]+/).filter(Boolean);
  if (m.mode === "regions") body.regions = m.regions.map(r => ({ box:r.box, media_id:draft.media_ids[r.page], item:r.item }));
  if (["all","manual"].includes(m.mode)) body.confirmed_all = true;
  if (m.mode === "manual") Object.assign(body,{ manual_question:m.question, manual_answer:m.answer, manual_note:m.note });
  return body;
}
function current(page, scope) {
  return page.mScope === scope && scope() && !page.photoPageDisposed && page.data.canWrite;
}
async function upload(page, scope, m, base) {
  await assertPhotosAvailable(m.photos);
  if (!current(page,scope)) return;
  const key = page.mBatch;
  let draft = page.mId ? await api.request(input(page.mId)) : await write(`/children/${page.data.childId}/mistake-inputs`, { ...base, expected_media_count:m.photos.length }, key);
  if (!current(page,scope)) return;
  page.mId = draft.id;
  if (draft.phase === "uploading") {
    const n = draft.media_ids.length;
    if (getApp().globalData.useCloud) {
      await claimDraftPhotos({ ...draft, media_count:n },m.photos,null,key,n,() => current(page,scope));
    } else for (const photo of m.photos.slice(n)) {
      if (!current(page,scope)) return;
      await api.appendSubmissionMedia(draft.id,photo);
    }
    if (!current(page,scope)) return;
    draft = await api.request(input(draft.id));
  }
  if (!current(page,scope)) return;
  if (draft.phase === "partial" && !m.receipt) return draft;
  if (["processing","saved","cancelled"].includes(draft.phase)) return draft;
  return write(input(draft.id)+"/recognize",selection(m,draft),page.mKey);
}

const methods = {
  resetMistake() {
    clearTimeout(this.mTimer);
    discardCrops(this.mOwned);
    this.mOwned = [];
    this.mScope = null;
    this.mPrevious = null;
    this.mId = "";
    this.mBatch = freshKey();
    this.mKey = freshKey();
    this.mTime = "";
    this.setData({ m:blank() });
  },
  async switchRecord(e) {
    if (this.data.saving || this.data.voiceBusy || this.data.m.busy || this.photoSelection) return;
    const active = e.currentTarget.dataset.mode === "mistake";
    this.setData({ mistakeMode:active });
    if (active && this.data.canWrite && !this.mScope) await this.newMistake();
  },
  async newMistake() {
    this.resetMistake();
    const child = this.data.childId;
    const scope = this.mScope = photoContext();
    try {
      const [all, books, caps] = await Promise.all([api.request(`/children/${child}/subjects`),
        api.request(`/children/${child}/curriculum-preferences`).catch(() => null),
        api.request(`/children/${child}/mistake-capabilities`).catch(() => null)]);
      if (!current(this,scope)) return;
      const subjects = all.filter(s => s.active && s.kind === "learning").map(s => {
        const book = books?.items.find(b => b.subject_id === s.id);
        return { id:s.id, name:s.name, book:[book?.publisher,book?.edition,book?.volume].filter(Boolean).join(" · ") };
      });
      const assisted = caps?.assisted_supported === true;
      this.setData({ "m.assisted":assisted, "m.mode":assisted?"assisted":"marked",
        "m.subjects":subjects, "m.error":subjects.length ? "" : "请先在设置中添加学习科目" });
    } catch (err) {
      if (current(this,scope)) this.setData({ "m.error":err.message });
    }
  },
  openNotebook() { open(); },
  openSaved(e) { open(e.currentTarget.dataset.id); },
  mField(e) {
    const m = this.data.m;
    if (m.busy || m.receipt?.entries?.length) return;
    const { field, value } = e.currentTarget.dataset;
    if (this.mId && ["date","index"].includes(field)) return;
    if (m.receipt?.phase==="failed" && field==="mode" && value!==m.mode) {
      this.mId="";
      this.mBatch=freshKey();
      this.setData({"m.receipt":null});
    }
    if (["date","index"].includes(field)) this.mBatch = freshKey();
    this.mKey = freshKey();
    if (field === "date") this.mTime = "";
    this.setData({ ["m."+field]:value ?? e.detail.value, "m.error":"" });
  },
  async mSupplement() {
    const scope=this.mScope,m=this.data.m;
    if (!scope || !current(this,scope) || m.busy || this.photoSelection) return;
    this.photoSelection=true;
    try {
      if(!await confirm("补充照片","请只拍这道题的完整题干、作答和图示。将单独核对新照片，已收录的题目保持不变。") || !current(this,scope)) return;
      const batch=await chooseLearningPhotos(9,"add",()=>current(this,scope));
      if(!batch) return;
      if(!current(this,scope)) return discardCrops(batch.owned);
      this.mPrevious ||= {id:this.mId,m:{...m,focus:null}};
      this.mOwned.push(...batch.owned);
      this.mId="";
      this.mBatch=freshKey();
      this.mKey=freshKey();
      this.setData({m:{...blank(),index:m.index,subjects:m.subjects,date:m.date,mode:"assisted",
        photos:batch.paths,assisted:true,supplement:true}});
    } catch(err) { if(current(this,scope)) this.setData({"m.error":err.message}); }
    finally { this.photoSelection=false; }
  },
  mReturn() {
    if(!this.mPrevious || this.data.m.busy || !this.mScope || !current(this,this.mScope)) return;
    this.mId=this.mPrevious.id;
    this.setData({m:this.mPrevious.m});
    this.mPrevious=null;
    this.mTime="";
    this.mKey=freshKey();
    this.pollMistake();
  },
  async mChoose() {
    const scope = this.mScope, m = this.data.m;
    if (!scope || !current(this,scope) || m.busy || this.photoSelection || m.photos.length === 9) return;
    this.photoSelection = true;
    try {
      const batch = await chooseLearningPhotos(9-m.photos.length,"add",() => current(this,scope));
      if (!batch) return;
      if (!current(this,scope)) return discardCrops(batch.owned);
      if (this.mId) await write(input(this.mId)+"/cancel",{});
      if (!current(this,scope)) return discardCrops(batch.owned);
      this.mOwned.push(...batch.owned);
      this.mId = "";
      this.mBatch = freshKey();
      this.mKey = freshKey();
      const pending = m.receipt?.pending || [];
      const supplement = m.receipt?.phase === "partial" ? { "m.mode":"numbers", "m.numbers":pending.join(",") } : {};
      this.setData({ ...supplement, "m.photos":m.photos.concat(batch.paths), "m.regions":[], "m.receipt":null, "m.error":"", "m.page":m.photos.length });
    } catch (err) { if (current(this,scope)) this.setData({ "m.error":err.message }); }
    finally { this.photoSelection = false; }
  },
  mRemove(e) {
    const m = this.data.m;
    if (m.busy || this.mId || this.photoSelection) return;
    this.mBatch = freshKey();
    this.mKey = freshKey();
    this.setData({ "m.photos":m.photos.filter((_,i) => i !== e.currentTarget.dataset.i), "m.regions":[], "m.page":0 });
  },
  regionStart(e) {
    const touch = e.touches[0];
    this.drag = { x:touch.clientX, y:touch.clientY, page:this.data.m.page };
  },
  regionMove() {},
  regionEnd(e) {
    const drag = this.drag, end = e.changedTouches[0], scope = this.mScope;
    this.drag = null;
    if (!drag || !end) return;
    wx.createSelectorQuery().in(this).select(".m-paper").boundingClientRect(rect => {
      const m = this.data.m;
      if (!rect || !scope || !current(this,scope) || m.busy || m.page !== drag.page || m.regions.length >= 20) return;
      const clamp = v => Math.min(1,Math.max(0,v));
      const [x,r] = [drag.x,end.clientX].map(v => clamp((v-rect.left)/rect.width)).sort((a,b) => a-b);
      const [y,b] = [drag.y,end.clientY].map(v => clamp((v-rect.top)/rect.height)).sort((a,b) => a-b);
      if (r-x < .02 || b-y < .02) return;
      const item = String(m.regions.length+1);
      const style = `left:${100*x}%;top:${100*y}%;width:${100*(r-x)}%;height:${100*(b-y)}%`;
      this.mKey = freshKey();
      this.setData({ "m.regions":m.regions.concat({ item,page:m.page,box:[x,y,r-x,b-y],style }) });
    }).exec();
  },
  undoRegion() {
    if (this.data.m.busy) return;
    this.mKey = freshKey();
    this.setData({ "m.regions":this.data.m.regions.slice(0,-1) });
  },
  mResult(receipt) {
    if (receipt.id) this.mId = receipt.id;
    const busy = receipt.phase === "processing";
    this.mPoll=(this.mPoll||0)+1;
    const next = { "m.busy":busy, "m.focus":null, "m.conflict":false, "m.receipt":receipt, "m.error":"" };
    if (receipt.entries?.length) {
      receipt.entries = receipt.entries.map(e=>({
        ...e, preview:e.stem?.slice(0,40),
        label:({pending:"请家长核对",incomplete:"待补图",excluded:e.can_decide?"未收录 · 补选":"未收录"})[e.state] || evidence(e.basis)
      })).sort((a,b)=>Number(b.state==="pending")-Number(a.state==="pending"));
    }
    if (receipt.phase === "needs_selection") next["m.mode"] = "numbers";
    if (receipt.phase === "failed") next["m.error"] = "识别失败，材料已保留。请重试或手动录入。";
    this.setData(next);
    if (busy && !this.hidden) this.mTimer = setTimeout(() => this.pollMistake(),2000);
    else if (!busy) this.mKey = freshKey();
  },
  mInspect(e) {
    const m=this.data.m;
    const item=m.receipt.entries[e.currentTarget.dataset.i];
    if (m.busy || !this.mScope || !current(this,this.mScope)) return;
    if (item?.question_id) return open(item.question_id,item.attempt_id);
    this.mKey=freshKey();
    this.setData({"m.focus":item || null});
  },
  mPhoto() {
    const urls=this.data.m.photos;
    if (this.mScope && current(this,this.mScope) && urls.length) wx.previewImage({urls,current:urls[0]});
  },
  async mDecide(e) {
    const {focus:f,receipt:r,busy,conflict}=this.data.m, scope=this.mScope;
    const choice=e.currentTarget.dataset.choice;
    if (!f?.can_decide || !scope || !current(this,scope) || busy || conflict) return;
    this.setData({"m.busy":true,"m.error":""});
    try {
      if (choice==="wrong" && f.state==="excluded" &&
          !await confirm("补选为错题？","将这次作答收录到错题集。")) return;
      if (!current(this,scope)) return;
      if (this.mChoice!==choice) this.mKey=freshKey();
      this.mChoice=choice;
      this.mPoll=(this.mPoll||0)+1;
      const result=await decide(r.id,r.revision,f.item_id,choice,this.mKey);
      if (current(this,scope)) this.mResult(result);
    } catch (err) {
      const stale=err.statusCode===409;
      if (current(this,scope)) this.setData({"m.conflict":stale,"m.error":stale?"结果已更新，请刷新后再核对。":err.message});
    } finally { if(current(this,scope)) this.setData({"m.busy":false}); }
  },
  async pollMistake() {
    const scope = this.mScope;
    if (!this.mId || !scope || !current(this,scope) || this.hidden) return;
    clearTimeout(this.mTimer);
    const tick = this.mPoll = (this.mPoll || 0) + 1;
    try {
      const result = await api.request(input(this.mId));
      if (this.mPoll === tick && current(this,scope)) this.mResult(result);
    } catch (err) {
      if (current(this,scope) && this.mPoll===tick) this.setData({ "m.busy":false, "m.error":err.message });
    }
  },
  async cancelMistake() {
    const scope = this.mScope;
    if (!scope || !current(this,scope)) return;
    this.mPoll = (this.mPoll || 0) + 1;
    try {
      const r = await write(input(this.mId)+"/cancel",{});
      if (!current(this,scope)) return;
      clearTimeout(this.mTimer);
      if (r.saved_ids.length) this.mResult(r);
      else await this.newMistake();
    } catch (err) { if (current(this,scope)) this.setData({ "m.error":err.message }); }
  },
  async submitMistake() {
    const scope = this.mScope, m = this.data.m;
    if (!scope || !current(this,scope) || m.busy || this.photoSelection) return;
    const subject = m.subjects[m.index];
    if (!subject || (!m.photos.length && !(m.mode === "manual" && m.question.trim())))
      return this.setData({ "m.error":"请选择科目并添加照片，或手动填入原题。" });
    if ((m.mode === "numbers" && !m.numbers.trim()) || (m.mode === "regions" && !m.regions.length))
      return this.setData({ "m.error":"请圈选区域或填写题号。" });
    this.setData({ "m.busy":true, "m.error":"" });
    try {
      if (m.mode === "all" && !await confirm("整张都是错题？","仅在确认这些照片里的每道题都是错题时继续。")) {
        if (current(this,scope)) this.setData({ "m.busy":false });
        return;
      }
      if (!current(this,scope)) return;
      this.mTime ||= occurred(m.date);
      const base = { subject_id:subject.id, occurred_at:this.mTime };
      let receipt;
      if (m.receipt?.entries?.length) receipt=await write(input(m.receipt.id)+"/recognize",
        selection({...m,mode:"assisted"},m.receipt),this.mKey);
      else if (m.photos.length) receipt = await upload(this,scope,m,base);
      else {
        const row = await write(`/children/${this.data.childId}/mistakes`,{ ...base, question:m.question, answer:m.answer || null,
          note:m.note || null, confirmed_wrong:true, record_another_event:m.again },this.mKey);
        receipt = { phase:"saved", saved_ids:[row.id], pending:[] };
      }
      if (receipt && current(this,scope)) this.mResult(receipt);
    } catch (err) {
      if (current(this,scope)) this.setData({ "m.busy":false, "m.error":err.message });
    }
  }
};
module.exports = { blank, methods };
