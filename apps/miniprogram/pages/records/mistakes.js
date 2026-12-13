const api = require("../../utils/api");
const { shanghaiDay } = require("../../utils/schedule-date");
const { claimDraftPhotos } = require("../../utils/cloud-media");
const { chooseLearningPhotos, discardCrops, photoContext, assertPhotosAvailable } = require("../learning-photo-crop/selection");
const { evidence, decide, preview, write, confirm } = require("../mistakes/actions");
const { readSaved } = require("../mistakes/detail.observation");

const freshKey = () => api.newIdempotencyKey("mistake");
const input = id => `/mistake-inputs/${encodeURIComponent(id)}`;
const blank = () => ({
  photos:[], regions:[], numbers:"", index:0, page:0, subjects:[],
  mode:"marked", question:"", answer:"", note:"", error:"", receipt:null, busy:false, again:false,
  recovery:false, focus:null, detail:null, detailLoading:false, learnOpen:false, learnConfirmed:false, notice:""
});
function selection(m, draft) {
  const body = { input_revision:draft.revision, mode:m.mode, record_another_event:m.again };
  if (m.mode === "numbers") body.numbers = m.numbers.trim().split(/[，,、\s]+/).filter(Boolean);
  if (m.mode === "regions") body.regions = m.regions.map(r => ({ box:r.box, media_id:draft.media_ids[r.page], item:r.item }));
  if (["all","manual"].includes(m.mode)) body.confirmed_all = true;
  if (m.mode === "manual") Object.assign(body,{ manual_question:m.question, manual_answer:m.answer || null, manual_note:m.note || null });
  return body;
}
function current(page, scope=page.mScope) {
  return scope && page.mScope === scope && scope() && !page.photoPageDisposed && page.data.canWrite;
}
function freshInput(page) {
  page.mId = "";
  page.mBatch = freshKey();
  page.mKey = freshKey();
  page.mTime = "";
}
async function upload(page, scope, m, base) {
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
  syncMistakeOverlay() {
    if ((this.data.m.learnOpen || this.data.m.focus) && this.mScope && !current(this,this.mScope)) this.setData({"m.focus":null,"m.detail":null,"m.learnOpen":false,"m.learnConfirmed":false});
    const bar = this.getTabBar && this.getTabBar();
    if (bar) bar.setData({recordOverlayVisible:!!(this.data.m.learnOpen || this.data.m.focus) && !this.hidden && !this.photoPageDisposed});
  },
  resetMistake() {
    clearTimeout(this.mTimer);
    discardCrops(this.mOwned);
    this.mOwned = [];
    this.mScope = null;
    this.mPrevious = null;
    freshInput(this);
    this.setData({ m:blank() });
    this.syncMistakeOverlay();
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
      const [all, caps] = await Promise.all([api.request(`/children/${child}/subjects`),
        api.request(`/children/${child}/mistake-capabilities`).catch(() => null)]);
      if (!current(this,scope)) return;
      const subjects = all.filter(s => s.active && s.kind === "learning").map(s => ({id:s.id,name:s.name}));
      const assisted = caps?.assisted_supported === true;
      this.setData({ "m.assisted":assisted, "m.mode":assisted?"assisted":"marked",
        "m.subjects":subjects, "m.error":subjects.length ? "" : "请先在设置中添加学习科目" });
    } catch (err) {
      if (current(this,scope)) this.setData({ "m.error":err.message });
    }
  },
  openSaved(e) { return this.inspectMistake({ question_id:e.currentTarget.dataset.id }); },
  mField(e) {
    const m = this.data.m;
    if (m.busy || m.receipt?.entries?.length) return;
    const { field, value } = e.currentTarget.dataset;
    if (this.mId && field === "index") return;
    if (m.receipt?.phase==="failed" && field==="mode" && value!==m.mode) {
      this.mId="";
      this.mBatch=freshKey();
      this.setData({"m.receipt":null});
    }
    if (field === "index") { this.mBatch = freshKey(); this.mTime = ""; }
    this.mKey = freshKey();
    this.setData({ ["m."+field]:value ?? e.detail.value, "m.error":"" });
  },
  mSupplement() { return this.mChoose(true); },
  mReturn() {
    if(!this.mPrevious || this.data.m.busy || !current(this)) return;
    this.mId=this.mPrevious.id;
    this.setData({m:this.mPrevious.m});
    this.syncMistakeOverlay();
    this.mPrevious=null;
    this.mTime="";
    this.mKey=freshKey();
    this.pollMistake();
  },
  async mChoose(mode) {
    const scope = this.mScope, m = this.data.m;
    const extra = mode === true;
    const photos = extra ? [] : m.photos;
    if (!current(this,scope) || m.busy || this.photoSelection || photos.length === 9) return;
    this.photoSelection = true;
    let batch;
    try {
      if (extra && (!await confirm("补充照片","请只拍这道题的完整题干、作答和图示。将单独核对新照片，已收录的题目保持不变。") || !current(this,scope))) return;
      batch = await chooseLearningPhotos(9-photos.length,"add",()=>current(this,scope));
      if (!batch || !current(this,scope)) return;
      if (!extra && this.mId) await write(input(this.mId)+"/cancel",{});
      if (!current(this,scope)) return;
      if (extra) this.mPrevious ||= {id:this.mId,m:{...m,focus:null}};
      freshInput(this);
      this.mOwned.push(...batch.owned);
      const added = batch.paths;
      batch = null;
      if (extra) {
        this.setData({m:{...blank(),index:m.index,subjects:m.subjects,mode:"assisted",
          photos:added,assisted:true,supplement:true}});
        this.syncMistakeOverlay();
      } else {
        const pending = m.receipt?.phase === "partial" ? { "m.mode":"numbers","m.numbers":(m.receipt.pending || []).join(",") } : {};
        this.setData({ ...pending,"m.photos":photos.concat(added),"m.regions":[],"m.receipt":null,"m.error":"","m.page":photos.length });
      }
    } catch (err) { if (current(this,scope)) this.setData({ "m.error":err.message }); }
    finally {
      if (batch) discardCrops(batch.owned);
      this.photoSelection = false;
    }
  },
  mRemove(e) {
    const m = this.data.m;
    if (m.busy || this.mId || this.photoSelection) return;
    freshInput(this);
    const index=Number(e.currentTarget.dataset.index ?? e.currentTarget.dataset.i);
    this.setData({ "m.photos":m.photos.filter((_,i) => i !== index), "m.regions":[], "m.page":0 });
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
      if (!rect || !current(this,scope) || m.busy || m.page !== drag.page || m.regions.length >= 20) return;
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
    this.mDetailRequest = (this.mDetailRequest || 0) + 1;
    const next = { "m.busy":busy, "m.focus":null, "m.detail":null, "m.detailLoading":false,
      "m.learnOpen":false, "m.learnConfirmed":false, "m.conflict":false, "m.receipt":receipt, "m.error":"" };
    if (receipt.entries?.length) {
      receipt.entries = receipt.entries.map(e=>({
        ...e, preview:e.stem?.slice(0,40),
        label:({pending:"请家长核对",incomplete:"待补图",excluded:e.can_decide?"未收录 · 补选":"未收录"})[e.state] || evidence(e.basis)
      })).sort((a,b)=>Number(b.state==="pending")-Number(a.state==="pending"));
    }
    if (receipt.phase === "needs_selection") next["m.mode"] = "numbers";
    if (receipt.phase === "failed") next["m.error"] = "识别失败，材料已保留。请重试或手动录入。";
    this.setData(next);
    this.syncMistakeOverlay();
    if (busy && !this.hidden) this.mTimer = setTimeout(() => this.pollMistake(),2000);
    else if (!busy) this.mKey = freshKey();
  },
  mInspect(e) {
    const m=this.data.m;
    const item=m.receipt?.entries?.[e.currentTarget.dataset.i];
    if (m.busy || !current(this)) return;
    return this.inspectMistake(item);
  },
  async inspectMistake(item) {
    const scope = this.mScope;
    if (!current(this,scope) || this.data.m.busy) return;
    const tick = this.mDetailRequest = (this.mDetailRequest || 0) + 1;
    this.mKey=freshKey();
    this.setData({"m.focus":item || null,"m.detail":null,"m.detailLoading":!!item?.question_id,
      "m.learnOpen":false,"m.learnConfirmed":false,"m.error":""});
    this.syncMistakeOverlay();
    if (!item?.question_id) return;
    const active = ()=>tick === this.mDetailRequest && current(this,scope);
    try {
      const path = "/mistakes/"+encodeURIComponent(item.question_id);
      const child = this.data.childId;
      const detail = await readSaved(child,path,item.attempt_id,active);
      if (!active()) return;
      let eligible = false;
      if (detail.observed?.writable && detail.links.length) {
        const grant = await api.education(child,path+"/attempts/"+encodeURIComponent(detail.attempt_id)+"/eligibility");
        if (!active()) return;
        const ids = new Set(detail.links.map(l=>l.concept_id));
        eligible = grant.can_confirm_learning === true && grant.subject_id === detail.subject_id &&
          grant.revision === detail.revision && grant.concept_ids.length === ids.size &&
          grant.concept_ids.every(id=>ids.has(id));
      }
      this.setData({"m.detail":{...detail,evidence:evidence(detail.basis),eligible}});
    } catch (err) {
      if (active()) this.setData({"m.error":err.message});
    } finally {
      if (active()) this.setData({"m.detailLoading":false});
    }
  },
  mRetryDetail() { return this.inspectMistake(this.data.m.focus); },
  async mDetailPhoto(e) {
    const scope=this.mScope, detail=this.data.m.detail;
    if (!current(this,scope) || !detail) return;
    try { await preview(detail.child_id,e.currentTarget.dataset.id); }
    catch (err) { if (current(this,scope)) this.setData({"m.error":err.message+"，可再次查看原图。"}); }
  },
  mCorrect() { return this.mDecide(null); },
  mLearnOpen() {
    if (this.data.m.detail?.observed && !this.data.m.detail.eligible) return;
    if (!current(this) || this.hidden || !this.data.m.detail?.links?.length || this.data.m.busy) return;
    this.mLearnKey=freshKey();
    const today=shanghaiDay();
    this.setData({"m.learnOpen":true,"m.learnConfirmed":false,"m.learnDate":today,"m.learnToday":today});
    this.syncMistakeOverlay();
  },
  mLearnField(e) {
    if (this.data.m.busy) return;
    if (e.currentTarget.dataset.field === "confirmed") this.setData({"m.learnConfirmed":e.detail.value.includes("confirmed")});
    else if (e.currentTarget.dataset.field === "date") this.setData({"m.learnDate":e.detail.value});
    this.mLearnKey=freshKey();
  },
  mLearnClose() {
    if (!this.data.m.busy) this.setData({"m.learnOpen":false,"m.learnConfirmed":false});
    this.syncMistakeOverlay();
  },
  async mLearnSave() {
    const scope=this.mScope, m=this.data.m, q=m.detail;
    if (q?.observed && !q.eligible) return;
    if (!current(this,scope) || m.busy || !m.learnOpen || !m.learnConfirmed || !q?.links?.length) return;
    this.setData({"m.busy":true,"m.error":""});
    try {
      const result=await write(`/mistakes/${encodeURIComponent(q.id)}/learning-command`,{
        expected_revision:q.revision,attempt_id:q.attempt_id,concept_ids:[...new Set(q.links.map(l=>l.concept_id))],
        confirmed:true,occurred_at:`${m.learnDate}T12:00:00+08:00`
      },this.mLearnKey);
      if (current(this,scope)) this.setData({"m.learnOpen":false,"m.learnConfirmed":false,
        "m.notice":result?"已另行确认学习，本批错题结果仍保留。":""});
    } catch (err) { if (current(this,scope)) this.setData({"m.error":err.message}); }
    finally { if (current(this,scope)) this.setData({"m.busy":false}); this.syncMistakeOverlay(); }
  },
  mPhoto(e) {
    const urls=this.data.m.photos;
    const page=Number(e?.currentTarget?.dataset.page) || 0;
    if (current(this) && urls.length) wx.previewImage({urls,current:urls[page] || urls[0]});
  },
  async mDecide(e) {
    const {focus,detail,receipt:r,busy,conflict}=this.data.m, scope=this.mScope;
    const f = e ? focus : detail;
    const choice = e ? e.currentTarget.dataset.choice : "correct";
    if (!f?.can_decide || !current(this,scope) || busy || conflict) return;
    this.setData({"m.busy":true,"m.error":""});
    try {
      if (!e && !await confirm("这次答对了？","只撤回本次错题，其他作答及已确认学习保持。")) return;
      if (choice==="wrong" && f.state==="excluded" &&
          !await confirm("补选为错题？","将这次作答收录到错题集。")) return;
      if (!current(this,scope)) return;
      if (this.mChoice!==choice) this.mKey=freshKey();
      this.mChoice=choice;
      this.mPoll=(this.mPoll||0)+1;
      const result=await decide(e?r.id:f.input_id,e?r.revision:f.expected_revision,f.item_id,choice,this.mKey);
      if (current(this,scope)) this.mResult(result);
    } catch (err) {
      const stale=err.statusCode===409;
      if (current(this,scope)) this.setData({"m.conflict":stale,"m.error":stale?"结果已更新，请刷新后再核对。":err.message});
    } finally { if(current(this,scope)) this.setData({"m.busy":false}); }
  },
  async pollMistake() {
    const scope = this.mScope;
    if (!this.mId || !current(this,scope) || this.hidden) return;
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
    if (!current(this,scope)) return;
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
    if (!current(this,scope) || m.busy || this.photoSelection) return;
    const subject = m.subjects[m.index];
    const retry = !!m.receipt?.entries?.length;
    if (!subject || (!retry && !m.photos.length && !(m.mode === "manual" && m.question.trim())))
      return this.setData({ "m.error":"请选择科目并添加照片，或手动填入原题。" });
    if (m.photos.length > 9) return this.setData({"m.error":"每批最多9张照片"});
    if (!retry && ((m.mode === "numbers" && !m.numbers.trim()) || (m.mode === "regions" && !m.regions.length)))
      return this.setData({ "m.error":"请圈选区域或填写题号。" });
    this.setData({ "m.busy":true, "m.error":"" });
    try {
      if (m.mode === "all" && !await confirm("整张都是错题？","仅在确认这些照片里的每道题都是错题时继续。")) {
        if (current(this,scope)) this.setData({ "m.busy":false });
        return;
      }
      if (!current(this,scope)) return;
      if (m.photos.length && !m.receipt?.entries?.length) {
        await assertPhotosAvailable(m.photos);
        if (!current(this,scope)) return;
      }
      this.mTime ||= new Date().toISOString();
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
      if (current(this,scope)) this.setData({ "m.busy":false, "m.error":err.message, "m.recovery":true });
    }
  }
};
module.exports = { blank, methods };
