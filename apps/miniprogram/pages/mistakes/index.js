const { withThemePage } = require("../../presentation/theme/adapters");
const { syncSelection } = require("../../utils/child-context");
const api = require("../../utils/api");
const { owner, open, labels, preview, day } = require("./actions");
const { mistakeAccess } = require("./detail.observation");
const { mistakeBook } = require("./index.groups");

const none = { subject:"", concept:"", state:"" };
const empty = { children:[], childId:"", rows:[], filters:[], selected:none, total:0, cursor:"",
  after:"", filtered:false, stale:false, education:false, groupBy:"knowledge", canWrite:false };
const reviews = { recorded:"录入", pending_review:"待复习" };
const unmatched = {id:"!",name:"未匹配"};
function filterSelection(f, selected) {
  const id = selected[f.key];
  const items = f.items.filter(i=>!i.pinned);
  let index = items.findIndex(i=>i.id===id);
  const name = selected.labels?.[1] || selected.conceptName;
  if (f.key === "concept" && id && name && index < 0) {
    index = items.push({id,name,pinned:true})-1;
  }
  return {...f,items,index:Math.max(index,0),label:items[index]?.name || f.name};
}
function card(r, subjects) {
  return { id:r.mistake_id, key:(r.group_id || "")+"/"+r.mistake_id, attempt:r.attempt_id,
    date:day(r.occurred_at),
    subject:subjects.find(s=>s.id===r.subject_id)?.name || "未配置科目", text:r.summary,
    heading:r.heading, count:r.group_count, status:reviews[r.review_state],
    correction:r.corrected?"已订正":"尚未标记" };
}
const row = item => ({ id:item.id, key:item.id, text:item.question, date:day(item.occurred_at), subject:item.subject_name,
  status:labels[item.state], tag:item.links[0], attempts:item.attempt_count, photo:item.thumbnail_id });
Page(withThemePage({
  data:{ gradeConfirmation:null, gradeConfirmationVisible:false, draft:null, periods:[0,7,30],
    ...empty, loading:true, error:"" },
  onGradeConfirmation(e) { return getApp().gradeConfirmation?.handle(this,e.detail); },
  onShow() {
    this.hidden = false;
    const bar = this.getTabBar && this.getTabBar();
    if (bar?.syncSelected) bar.syncSelected();
    const resume = this.returnTo;
    this.returnTo = null;
    return this.load(resume);
  },
  onHide() { this.dismiss(); this.hidden = true; this.version++; },
  onFamilyScopeChanged() { if (!this.hidden && !this.syncingChild && this.scope !== owner()) return this.load(); },
  async onPullDownRefresh() { await this.load(); wx.stopPullDownRefresh(); },
  async load(resume) {
    this.dismiss();
    const v = this.version = (this.version || 0) + 1;
    const app = getApp();
    if (this.scope !== owner() || app.globalData.bootstrapState === "loading") {
      this.book = this.returnTo = null;
      this.setData(empty);
    }
    this.setData({loading:true,error:""});
    if (app.globalData.bootstrapState === "loading" && app.bootstrapReady) await app.bootstrapReady;
    if (this.hidden || v !== this.version) return;
    const before = owner();
    try {
      const children = await api.request("/children");
      if (v !== this.version || before !== owner()) return;
      this.syncingChild = true;
      let selection;
      try { selection = syncSelection(app,children); } finally { this.syncingChild = false; }
      const id = selection.childId;
      const same = id && id === this.data.childId && this.scope === owner();
      if (!same) this.book = this.returnTo = null;
      this.scope = owner();
      if (!id) return this.setData({ ...empty, loading:false });
      this.setData({ ...(same ? {} : empty), ...selection, canWrite:app.globalData.currentMember?.role !== "viewer" });
      const [subjects, concepts, access] = await Promise.all([
        api.request(`/children/${id}/subjects`), api.request(`/children/${id}/mistake-concepts`), mistakeAccess(id) ]);
      if (v !== this.version || this.scope !== owner()) return;
      const states = access ? reviews : labels;
      const filters = [
        { key:"subject", name:"科目", items:subjects.filter(s => s.kind === "learning") },
        { key:"concept", name:"知识点", items:access ? [unmatched,...concepts.items] : concepts.items },
        { key:"state", name:"状态", items:Object.keys(states).map(id => ({ id,name:states[id] })) }
      ];
      for (const f of filters) f.items = [{ id:"",name:"全部"+f.name },...f.items];
      this.setData({ filters, after:concepts.next || "", education:!!access,
        selected:this.data.education === !!access ? this.data.selected : none });
      await this.read(false,access && same && resume === this.book && resume);
    } catch (err) { if (v === this.version) this.setData({ loading:false,error:err.message,rows:[],cursor:"" }); }
  },
  async moreConcepts() {
    const { after, childId } = this.data, v = this.version;
    if (!after || this.lookup) return;
    this.lookup = true;
    try {
      const r = await api.request(`/children/${childId}/mistake-concepts?after=${encodeURIComponent(after)}`);
      if (this.version !== v || this.scope !== owner()) return;
      const {education,filters,draft,selected}=this.data;
      const items=[{id:"",name:"全部知识点"},...(education?[unmatched]:[]),...r.items];
      this.setData({"filters[1]":filterSelection({...filters[1],items},draft || selected),after:r.next});
    } catch (err) { if (v === this.version) wx.showToast({title:err.message,icon:"none"}); }
    finally { this.lookup=false; }
  },
  changeChild(e) {
    getApp().selectChild(this.data.children[Number(e.detail.value)].id);
    return this.load();
  },
  openFilters() {
    const {education,loading,filters,selected}=this.data;
    if (!education || loading || this.scope !== owner()) return;
    const options=filters.map(f=>filterSelection(f,selected));
    this.setData({filters:options,draft:{days:0,...selected,labels:options.map(f=>f.label)}});
    this.getTabBar?.()?.setData({recordOverlayVisible:true});
  },
  dismiss() {
    if (!this.data.draft) return;
    this.setData({draft:null});
    this.getTabBar?.()?.setData({recordOverlayVisible:false});
  },
  filter(e) {
    if (this.scope !== owner()) return;
    const {i,value}=e.currentTarget.dataset;
    const {draft,education,filters}=this.data;
    if (education && !draft) return;
    if (draft && i===3) return this.setData({"draft.days":value});
    const f=filters[i], index=Number(value ?? e.detail.value), item=f.items[index];
    if (!item) return;
    if (draft) return this.setData({["draft."+f.key]:item.id,["draft.labels["+i+"]"]:item.name,
      ["filters["+i+"].index"]:index});
    this.setData({ selected:{ ...this.data.selected, [f.key]:item.id } });
    return this.read(false);
  },
  apply() {
    if (!this.data.draft || this.scope !== owner()) return;
    const {subject,concept,state,days,labels}=this.data.draft;
    this.dismiss();
    this.setData({selected:{subject,concept,state,days,conceptName:concept && labels[1]}});
    return this.read(false);
  },
  reset() { this.dismiss(); this.setData({ selected:none }); return this.load(); },
  group(e) {
    const groupBy = e.currentTarget.dataset.group;
    if (!this.data.education || !["time","knowledge"].includes(groupBy)) return;
    this.setData({groupBy});
    return this.read(false);
  },
  async read(more,resume) {
    if (this.hidden || this.scope !== owner() || (more && !this.data.cursor)) return;
    const v = ++this.version, d = this.data;
    const filters = d.filters.map(f => filterSelection(f,d.selected));
    this.setData({ filters, loading:true, error:"", filtered:Object.values(d.selected).some(Boolean),
      ...(more || resume ? {} : { rows:[],cursor:"",total:0 }) });
    let ticket;
    try {
      if (d.education) {
        const { subject,concept,state,days } = d.selected;
        const end=Date.now()+86400000;
        if (!more) this.book = mistakeBook(d.groupBy,{subject_id:subject,review_state:state,
          ...(concept === unmatched.id ? {unmatched:true} : {concept_id:concept}),
          from:days && day(new Date(end-days*86400000).toISOString())+"T00:00:00+08:00",
          to:days && day(new Date(end).toISOString())+"T00:00:00+08:00"});
        ticket = this.book.start();
        if (!ticket) throw new Error("请刷新错题集");
      }
      const params = ticket || {...d.selected,limit:20,cursor:more && d.cursor};
      const path = "/mistakes?"+Object.keys(params).filter(k=>params[k]).map(k=>k+"="+encodeURIComponent(params[k])).join("&");
      const result = await (ticket ? api.education(d.childId,path) : api.request("/children/"+d.childId+path));
      if (v !== this.version || this.scope !== owner()) return;
      let rows, total = result.total;
      if (ticket) {
        if (resume && resume.matches(result)) {
          this.book = resume;
          return this.setData({loading:false});
        }
        if (!this.book.finish(ticket,result)) throw Object.assign(new Error("列表已更新，请刷新"),{statusCode:409});
        rows = this.book.rows.map(r=>card(r,filters[0].items));
        total = this.book.total;
      } else rows = (more && d.rows.length < 100 ? d.rows : []).concat(result.items.map(row));
      this.setData({ rows,total,cursor:result.next_cursor,loading:false,stale:false });
      if (rows.length === result.items.length) wx.pageScrollTo({ scrollTop:0,duration:0 });
    } catch (err) {
      if (this.version !== v || this.scope !== owner()) return;
      if (ticket) this.book.finish(ticket,null);
      this.setData({ error:err.message, loading:false, stale:!!resume || err.statusCode === 409 });
    }
  },
  next() { if (!this.data.loading) return this.read(true); },
  retry() { return this.data.cursor && !this.data.stale ? this.read(true) : this.load(); },
  add() {
    if (!this.data.canWrite || this.scope !== owner()) return;
    getApp().globalData.recordIntent = { type:"mistake", childId:this.data.childId,
      familyId:getApp().globalData.familyId, scope:owner(), expiresAt:Date.now()+60000 };
    wx.switchTab({ url:"/pages/records/index" });
  },
  view(e) {
    const {id,attempt} = e.currentTarget.dataset;
    if (this.scope !== owner() || !this.data.rows.some(r=>r.id === id && r.attempt === attempt)) return;
    if (attempt && !this.data.loading) this.returnTo = this.book;
    open(id,attempt);
  },
  async preview(e) {
    try { await preview(this.data.childId,e.currentTarget.dataset.id); }
    catch { wx.showToast({ title:"题图暂不可用，点按重试",icon:"none" }); }
  }
}));
