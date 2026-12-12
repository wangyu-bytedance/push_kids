const { withThemePage } = require("../../presentation/theme/adapters");
const { shanghaiDay, validDay } = require("../../utils/schedule-date");

// Kept for delivered notification links. Today owns all schedule reads and edits.
Page(withThemePage({
  data: { error:"" },
  onLoad(query = {}) { this.link = query; },
  async onShow() {
    this.hidden = false;
    const app = getApp();
    if (app.globalData.bootstrapState === "loading" && app.bootstrapReady) await app.bootstrapReady;
    if (this.hidden || this.forwarded) return;
    this.forwarded = true;
    const g = app.globalData, q = this.link || {};
    const create = q.create === "1" || q.create === "true" || g.openCalendarCreate;
    g.openCalendarCreate = false;
    delete g.scheduleIntent;
    const day = q.day || shanghaiDay(), eventId = q.event_id || q.eventId || "";
    const sources = ["calendar", "calendar_event", "activity_schedule", "travel_arrangement"];
    const childId = q.child_id || q.childId || g.selectedChildId;
    const invalid = !validDay(day) || typeof eventId !== "string" || eventId.length > 128 ||
      (childId && (typeof childId !== "string" || childId.length > 128)) ||
      (q.source && !sources.includes(q.source)) || (q.family_id && q.family_id !== g.familyId);
    if (!invalid) g.scheduleIntent = { day, eventId, source:q.source || "", create:!!create,
      childId, familyId:g.familyId };
    wx.switchTab({ url:"/pages/today/index", success:() => {
      this.link = null;
      if (invalid) wx.showToast({ title:"日程链接已失效",icon:"none" });
    }, fail:() => { delete g.scheduleIntent; this.forwarded = false; this.setData({error:"日程暂时无法打开，请重试"}); } });
  },
  onHide() { this.hidden = true; },
  onUnload() { this.hidden = true; }
}));
