const { withThemePage } = require("../../presentation/theme/adapters");
const api = require("../../utils/api");
const { readSaved } = require("./detail.observation");
const { shanghaiDay } = require("../../utils/schedule-date");
const { evidence, decide, confirm, owner, labels, day, occurred, preview, open, write } = require("./actions");

const form = [
  ["question","原题",8000], ["answer","孩子作答",4000], ["reference_answer","参考答案",4000],
  ["reason","家长记录的错因",2000], ["note","家长备注",2000], ["fragment","知识点依据（摘录原题，多个用换行分开）",2500]
].map(([key,label,max]) => ({key,label,max}));
const show = q => ({ ...q, date:day(q.occurred_at), status:labels[q.state],
  evidence:evidence(q.basis) });
const closed = { panel:"", latest:null, previous:null, fields:{}, entries:[], cursor:"", retryAttempt:"", error:"" };
const cleared = { ...closed, q:null, observed:null, canWrite:false, loading:false };

Page(withThemePage({
  data:{ ...cleared, loading:true, busy:false, notice:"", form },
  onLoad(params) {
    this.path = "/mistakes/"+encodeURIComponent(params.id);
    this.scope = owner();
    this.child = getApp().globalData.selectedChildId;
    this.attempt=params.attempt;
    return this.load();
  },
  valid() { return !this.disposed && this.scope === owner(); },
  onShow() {
    if (this.scope && !this.valid()) {
      this.setData({ ...cleared, notice:"", error:"档案已切换，请返回错题集" });
      wx.navigateBack();
    }
  },
  onUnload() { this.disposed=true; },
  async load() {
    if (!this.valid() || this.data.busy) return;
    const version = this.version = (this.version || 0)+1;
    const active = ()=>this.valid() && version === this.version;
    this.setData({ ...cleared, loading:true });
    try {
      const detail = await readSaved(this.child,this.path,null,active);
      if (!active()) return;
      const {observed,...q} = detail;
      if(this.attempt && this.attempt!==q.attempt_id) {
        const previous = await this.past(this.attempt,active);
        if (!active()) return;
        this.setData({previous,panel:"attempt"});
      }
      this.setData({ q:show(q), observed:observed || null, loading:false,
        canWrite:getApp().globalData.currentMember?.role !== "viewer" && (!observed || observed.writable) });
    } catch (err) { if (active()) this.setData({ loading:false, error:err.message }); }
  },
  async past(id,active) {
    const row = await readSaved(this.child,this.path,id,active);
    return row && show(row);
  },
  correctAttempt() { return this.markAttempt(null); },
  async markAttempt(e) {
    const { panel,previous,observed,busy,canWrite,q } = this.data;
    const past = panel === "attempt";
    const row = past ? previous : q;
    const view = past ? previous?.observed : observed;
    if (!this.valid() || busy || !canWrite || !row || (panel && !past)) return;
    if (view ? !view.writable || e === null : !row.can_decide || e !== null) return;
    if (view && (view.attempt !== row.attempt_id || view.mistake !== row.id || view.questionRevision !== row.revision)) return;
    const withdraw = !view || e?.currentTarget.dataset.action === "withdraw";
    const action = withdraw ? "withdraw" : view.correction === "已订正" ? "clear_correction" : "mark_corrected";
    const title = withdraw ? "这次答对了？" : action === "mark_corrected" ? "标记这次已订正？" : "取消订正标记？";
    this.setData({busy:true,error:"",notice:""});
    try {
      if (!await confirm(title,"仅更改这次作答，已确认的学习和复习安排保持不变。") || !this.valid()) return;
      const {attempt_id:attempt} = row;
      const revision = view ? view.revision : row.expected_revision;
      const token = [attempt,revision,action].join("/");
      if (this.change?.token !== token) this.change = {token,key:api.newIdempotencyKey("attempt")};
      if (!view) {
        await decide(row.input_id,revision,row.item_id,"correct",this.change.key);
        if (this.valid()) wx.navigateBack();
        return;
      }
      const r = await api.education(this.child,this.path+"/attempts/"+encodeURIComponent(attempt)+"/actions",{
        method:"POST",idempotencyKey:this.change.key,data:{action,expected_revision:revision,confirmed:true}
      });
      if (!this.valid()) return;
      if (r.operation_id !== this.change.key || r.attempt_id !== attempt || r.revision !== revision+1 ||
          r.withdrawn !== withdraw || !!r.corrected_at !== (action === "mark_corrected")) throw new Error("回执不一致，请刷新");
      this.change = null;
      if (withdraw) {
        this.setData(cleared);
        return wx.navigateBack();
      }
      const updated={...view,revision:r.revision,correction:r.corrected_at?"已订正":"尚未标记"};
      this.setData({...(past ? {"previous.observed":updated} : {}),
        ...(!past || (observed?.attempt === attempt && q.revision === row.revision) ? {observed:updated} : {}),
        notice:"已更新订正标记，复习安排保持不变。"});
    } catch (err) {
      if (!this.valid()) return;
      this.setData(err.statusCode===409 ? {...cleared,error:"作答已更新，请刷新后核对。"} : {error:err.message});
    } finally { if (this.valid()) this.setData({busy:false}); }
  },
  related(e) { open(e.currentTarget.dataset.id); },
  async showPhoto(e) {
    this.setData({ error:"" });
    try { await preview(this.data.q.child_id,e.currentTarget.dataset.id); }
    catch (err) { if (this.valid()) this.setData({ error:err.message+"，点按原图重试。" }); }
  },
  panel(e) {
    const { q, busy, canWrite } = this.data;
    const today = shanghaiDay();
    const panel = e.currentTarget.dataset.panel;
    if (!this.valid() || !q || busy || (!canWrite && panel !== "history")) return;
    this.key = api.newIdempotencyKey("notebook");
    this.command = null;
    this.setData({ ...closed, panel, today, notice:"",
      fields:{ ...(panel === "edit" ? q : {}),date:today,fragment:"" } });
    wx.pageScrollTo({scrollTop:0,duration:0});
    if (panel === "history") return this.history();
  },
  showAttempt(e) { return this.history(e.currentTarget.dataset.id); },
  async history(input) {
    if (!this.valid() || this.data.busy || this.data.panel !== "history") return;
    const { entries,cursor,retryAttempt } = this.data;
    const id = typeof input === "string" ? input : retryAttempt;
    if (!id && cursor === null) return;
    this.setData({ busy:true, error:"", retryAttempt:"" });
    try {
      const active = ()=>this.valid() && this.data.panel === "history";
      if (id) {
        const previous = await this.past(id,active);
        if (active()) this.setData({previous,panel:"attempt"});
      } else {
        const r = await api.request(this.path+"/attempts?limit=20"+(cursor ? "&cursor="+encodeURIComponent(cursor) : ""));
        if (active()) this.setData({ entries:(entries.length >= 100 ? [] : entries).concat(r.items.map(show)), cursor:r.next_cursor });
      }
    } catch (err) { if (this.valid()) this.setData({ error:err.message, retryAttempt:id }); }
    finally { if (this.valid()) this.setData({ busy:false }); }
  },
  field(e) {
    if (this.data.busy) return;
    this.key = api.newIdempotencyKey("notebook");
    this.command = null;
    this.setData({ ["fields."+e.currentTarget.dataset.field]:e.detail.value });
  },
  close() {
    if (this.data.busy) return;
    if (this.data.observed || this.data.previous?.observed || this.data.latest) {
      this.attempt=null;
      return this.load();
    }
    this.setData(closed);
  },
  async save(e) {
    const { panel,q,fields,latest } = this.data;
    if (!this.valid() || !q || !this.data.canWrite || this.data.busy) return;
    const action = e.currentTarget.dataset.action || panel;
    if (latest && action !== "reapply") return;
    const key = this.key || api.newIdempotencyKey("notebook");
    this.setData({ busy:true, error:"", notice:"" });
    try {
      let path=this.path, method="PATCH", body={ expected_revision:(latest || q).revision };
      if (action === "remove") {
        if (!await confirm("删除这道错题？","将删除本题、历次作答和专用题图。已单独确认的学习和复习安排会保留。")) return;
        if (!this.valid()) return;
        await write(path+"?confirmed=true",{},key,"DELETE");
        if (this.valid()) wx.navigateBack();
        return;
      }
      if (action === "organize") body.state = q.state === "organized" ? "pending" : "organized";
      else if (panel === "learn") {
        if (!q.links.length || !await confirm("确认已学习？","将按所选日期和下列知识点生成独立学习记录，并安排复习。")) return;
        method="POST";
        path+="/learning-command";
        body={ ...body, attempt_id:q.attempt_id, concept_ids:[...new Set(q.links.map(l => l.concept_id))], confirmed:true, occurred_at:occurred(fields.date) };
      } else if (panel === "again") {
        method="POST";
        path+="/attempts";
        body={ subject_id:q.subject_id,question:q.question,answer:fields.answer || null,occurred_at:occurred(fields.date),
          confirmed_wrong:true,record_another_event:true };
      } else if (panel === "edit") {
        if (!fields.question.trim()) throw new Error("请保留原题");
        for (const { key:k } of form) if (k !== "fragment" && q[k] !== fields[k]) body[k] = fields[k] || null;
        if (fields.fragment.trim()) body.evidence = fields.fragment.split(/\n/).map(s => s.trim()).filter(Boolean);
        if (Object.keys(body).length === 1) { this.setData({ panel:"" }); return; }
      } else return;
      if (!this.valid()) return;
      if (!this.command || action === "reapply" || action === "organize") {
        this.command = { body, key:action === "reapply" || action === "organize" ? api.newIdempotencyKey("notebook") : key };
      }
      const result = await write(path,this.command.body,this.command.key,method);
      if (!this.valid()) return;
      this.command=null;
      if (panel === "again" || (panel !== "learn" && result.attempt_id !== q.attempt_id)) {
        this.attempt = result.attempt_id;
        this.change = null;
        this.setData({busy:false,notice:"已保存"});
        return this.load();
      }
      this.setData({ q:panel === "learn" ? q : show(result), panel:"", fields:{}, latest:null,
        notice:panel === "learn" ? "已记录本次学习，可到今日查看复习安排。" : "已保存" });
    } catch (err) {
      if (!this.valid()) return;
      this.setData({ error:err.message });
      if (err.statusCode === 409 && panel === "edit") {
        try {
          const next = await api.request(this.path);
          if (this.valid() && next.revision !== (latest || q).revision) this.setData({ latest:show(next) });
        } catch { if (this.valid()) this.setData({ error:"无法读取最新版本，本地输入已保留。" }); }
      }
    } finally { if (this.valid()) this.setData({ busy:false }); }
  }
}));
