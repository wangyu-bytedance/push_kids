const { withThemePage } = require("../../presentation/theme/adapters");
const { syncSelection } = require("../../utils/child-context");
const api = require("../../utils/api");
const { owner, open, labels, day, preview } = require("./actions");

const none = { subject:"", concept:"", state:"" };
const row = item => ({ id:item.id, text:item.question, date:day(item.occurred_at), subject:item.subject_name,
  status:labels[item.state], tag:item.links[0], attempts:item.attempt_count, photo:item.thumbnail_id });
Page(withThemePage({
  data:{ gradeConfirmation:null, gradeConfirmationVisible:false,
    children:[], childId:"", rows:[], filters:[], selected:none, loading:true, total:0, error:"", cursor:"" },
  onGradeConfirmation(e) { return getApp().gradeConfirmation?.handle(this,e.detail); },
  onShow() {
    this.hidden = false;
    const bar = this.getTabBar && this.getTabBar();
    if (bar?.syncSelected) bar.syncSelected();
    return this.load();
  },
  onHide() { this.hidden = true; this.version++; },
  onFamilyScopeChanged() { if (!this.hidden && !this.syncingChild && this.scope !== owner()) return this.load(); },
  async onPullDownRefresh() { await this.load(); wx.stopPullDownRefresh(); },
  async load() {
    const v = this.version = (this.version || 0) + 1;
    const app = getApp();
    if (app.globalData.bootstrapState === "loading" && app.bootstrapReady) await app.bootstrapReady;
    if (this.hidden || v !== this.version) return;
    const before = owner();
    const same = this.scope === before;
    this.setData({ loading:true, error:"", ...(same ? {} : { rows:[], childId:"", filters:[], selected:none, total:0, cursor:"" }) });
    try {
      const children = await api.request("/children");
      if (v !== this.version || before !== owner()) return;
      this.syncingChild = true;
      let selection;
      try { selection = syncSelection(app,children); } finally { this.syncingChild = false; }
      const id = selection.childId;
      this.scope = owner();
      if (!id) return this.setData({ loading:false, childId:"", rows:[], children:[], total:0 });
      const selected = id === this.data.childId ? this.data.selected : none;
      this.setData({ ...selection, selected, canWrite:app.globalData.currentMember?.role !== "viewer" });
      const [subjects, concepts] = await Promise.all([
        api.request(`/children/${id}/subjects`), api.request(`/children/${id}/mistake-concepts`) ]);
      if (v !== this.version || this.scope !== owner()) return;
      const filters = [
        { key:"subject", name:"科目", items:subjects.filter(s => s.kind === "learning") },
        { key:"concept", name:"知识点", items:concepts.items },
        { key:"state", name:"状态", items:Object.keys(labels).map(id => ({ id,name:labels[id] })) }
      ];
      for (const f of filters) f.items = [{ id:"",name:"全部"+f.name },...f.items];
      this.setData({ filters, after:concepts.next });
      await this.read(false);
    } catch (err) { if (v === this.version) this.setData({ loading:false,error:err.message,rows:[],cursor:"" }); }
  },
  async moreConcepts() {
    const { after, childId } = this.data, v = this.version;
    if (!after || this.lookup) return;
    this.lookup = true;
    try {
      const r = await api.request(`/children/${childId}/mistake-concepts?after=${encodeURIComponent(after)}`);
      if (this.version === v && this.scope === owner()) this.setData({ "filters[1].items":[{id:"",name:"全部知识点"},...r.items], after:r.next });
    } catch (err) { if (v === this.version) wx.showToast({title:err.message,icon:"none"}); }
    finally { this.lookup=false; }
  },
  changeChild(e) {
    getApp().selectChild(this.data.children[Number(e.detail.value)].id);
    return this.load();
  },
  filter(e) {
    const f = this.data.filters[e.currentTarget.dataset.i];
    this.setData({ selected:{ ...this.data.selected, [f.key]:f.items[Number(e.detail.value)].id } });
    return this.read(false);
  },
  reset() { this.setData({ selected:none }); return this.load(); },
  async read(more) {
    const v = ++this.version, d = this.data;
    const query = ["limit=20"];
    const filters = d.filters.map(f => {
      const value = d.selected[f.key];
      if (value) query.push(f.key+"="+encodeURIComponent(value));
      return { ...f, label:f.items.find(i => i.id === value)?.name || f.name };
    });
    if (more) query.push("cursor="+encodeURIComponent(d.cursor));
    this.setData({ filters, loading:true, error:"", filtered:Object.values(d.selected).some(Boolean),
      ...(more ? {} : { rows:[],cursor:"",total:0 }) });
    try {
      const result = await api.request(`/children/${d.childId}/mistakes?${query.join("&")}`);
      if (this.version !== v || this.scope !== owner()) return;
      const prior = more && d.rows.length < 100 ? d.rows : [];
      this.setData({ rows:prior.concat(result.items.map(row)), total:result.total, cursor:result.next_cursor, loading:false });
      if (!prior.length) wx.pageScrollTo({ scrollTop:0,duration:0 });
    } catch (err) {
      if (this.version !== v || this.scope !== owner()) return;
      this.setData({ error:err.message, loading:false, stale:err.statusCode === 409 });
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
  view(e) { open(e.currentTarget.dataset.id); },
  async preview(e) {
    try { await preview(this.data.childId,e.currentTarget.dataset.id); }
    catch { wx.showToast({ title:"题图暂不可用，点按重试",icon:"none" }); }
  }
}));
