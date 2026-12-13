const { withThemePage } = require("../../presentation/theme/adapters");
const api = require("../../utils/api");
const { localParts } = require("../../utils/date");
const { evidence, decide, confirm, owner, labels, day, occurred, preview, open, write } = require("./actions");

const form = [
  ["question","原题",8000], ["answer","孩子作答",4000], ["reference_answer","参考答案",4000],
  ["reason","家长记录的错因",2000], ["note","家长备注",2000], ["fragment","知识点依据（摘录原题，多个用换行分开）",2500]
].map(([key,label,max]) => ({key,label,max}));
const show = q => ({ ...q, date:day(q.occurred_at), status:labels[q.state],
  evidence:evidence(q.basis) });

Page(withThemePage({
  data:{ loading:true, q:null, latest:null, busy:false, panel:"", error:"", notice:"", form, entries:[], cursor:"", fields:{} },
  onLoad(params) {
    this.path = "/mistakes/"+encodeURIComponent(params.id);
    this.scope = owner();
    this.attempt=params.attempt;
    return this.load();
  },
  valid() { return !this.disposed && this.scope === owner(); },
  onShow() {
    if (this.scope && !this.valid()) {
      this.setData({ q:null, latest:null, fields:{}, entries:[], panel:"", loading:false, error:"档案已切换，请返回错题集" });
      wx.navigateBack();
    }
  },
  onUnload() { this.disposed=true; },
  async load() {
    if (!this.valid()) return;
    this.setData({ loading:true, error:"" });
    try {
      const q = await api.request(this.path);
      if (!this.valid()) return;
      const g = getApp().globalData;
      if (q.child_id !== g.selectedChildId) throw new Error("请切换到对应的学习档案");
      if(this.attempt && this.attempt!==q.attempt_id) {
        const previous=await api.request(this.path+"?attempt="+encodeURIComponent(this.attempt));
        if(!this.valid()) return;
        this.setData({previous:show(previous),panel:"attempt"});
      }
      this.setData({ q:show(q), loading:false, canWrite:g.currentMember?.role !== "viewer", today:localParts().date });
    } catch (err) { if (this.valid()) this.setData({ loading:false, error:err.message }); }
  },
  async correctAttempt() {
    const {panel,q,previous,busy,canWrite}=this.data;
    const row=panel==="attempt"?previous:q;
    if (!this.valid() || !canWrite || busy || !row?.can_decide) return;
    this.setData({busy:true,error:""});
    try {
      if(!await confirm("这次答对了？","只移除这次错题记录，其他作答和已确认的学习不受影响。") || !this.valid()) return;
      if (this.correctId!==row.attempt_id || !this.correction) this.correction=api.newIdempotencyKey("correct");
      this.correctId=row.attempt_id;
      await decide(row.input_id,row.expected_revision,row.item_id,"correct",this.correction);
      if(this.valid()) wx.navigateBack();
    } catch(err) {
      if(!this.valid()) return;
      if(err.statusCode===409) {
        this.correction=null;
        this.setData({q:null,previous:null,panel:"",error:"结果已更新，请刷新后再核对。"});
      } else this.setData({error:err.message});
    } finally { if(this.valid()) this.setData({busy:false}); }
  },
  related(e) { open(e.currentTarget.dataset.id); },
  async showPhoto(e) {
    this.setData({ error:"" });
    try { await preview(this.data.q.child_id,e.currentTarget.dataset.id); }
    catch (err) { if (this.valid()) this.setData({ error:err.message+"，点按原图重试。" }); }
  },
  panel(e) {
    const { q, busy, canWrite, today } = this.data;
    const panel = e.currentTarget.dataset.panel;
    if (!this.valid() || busy || (!canWrite && panel !== "history")) return;
    this.key = api.newIdempotencyKey("notebook");
    this.command = null;
    this.setData({ panel, latest:null, entries:[],cursor:"",error:"",notice:"",
      fields:{ ...(panel === "edit" ? q : {}),date:today,fragment:"" } });
    wx.pageScrollTo({scrollTop:0,duration:0});
    if (panel === "history") return this.history();
  },
  async history() {
    if (!this.valid() || this.data.busy) return;
    const { entries,cursor } = this.data;
    this.setData({ busy:true, error:"" });
    try {
      const r = await api.request(this.path+"/attempts?limit=20"+(cursor ? "&cursor="+encodeURIComponent(cursor) : ""));
      if (!this.valid()) return;
      const items = r.items.map(a => ({ ...a,date:day(a.occurred_at), evidence:evidence(a.basis) }));
      this.setData({ entries:(entries.length >= 100 ? [] : entries).concat(items), cursor:r.next_cursor });
    } catch (err) { if (this.valid()) this.setData({ error:err.message }); }
    finally { if (this.valid()) this.setData({ busy:false }); }
  },
  async showAttempt(e) {
    if (this.data.busy || !this.valid()) return;
    try {
      const q = await api.request(this.path+"?attempt="+encodeURIComponent(e.currentTarget.dataset.id));
      if (this.valid() && this.data.panel === "history") this.setData({ previous:show(q), panel:"attempt" });
    } catch (err) { if (this.valid()) this.setData({ error:err.message }); }
  },
  field(e) {
    if (this.data.busy) return;
    this.key = api.newIdempotencyKey("notebook");
    this.command = null;
    this.setData({ ["fields."+e.currentTarget.dataset.field]:e.detail.value });
  },
  close() {
    if (this.data.busy) return;
    this.setData({ panel:"", q:this.data.latest || this.data.q, latest:null, previous:null, fields:{}, error:"", entries:[] });
  },
  async save(e) {
    const { panel,q,fields,latest } = this.data;
    if (!this.valid() || !this.data.canWrite || this.data.busy) return;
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
