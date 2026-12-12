const { withThemePage } = require("../../presentation/theme/adapters");
const api = require("../../utils/api");
const ui = require("../../utils/ui");
const { shanghaiClock, validDay } = require("../../utils/schedule-date");
const childContext = require("../../utils/child-context");

const DURATION_MIN = 5;
const DURATION_MAX = 180;

function practiceScope() {
  const { familyId, localActorId, currentMember, selectedChildId } = getApp().globalData;
  return JSON.stringify([familyId, localActorId, currentMember?.id, currentMember?.role, selectedChildId]);
}

Page(withThemePage({
  data: {
    loading: true, error: "", saveError: "", canWrite: true,
    childId: "", childName: "", kicker: "课外活动",
    subjects: [], subjectIndex: 0, subjectId: "", subjectName: "", iconClass: ui.activityIcon("", "pri"),
    date: "", time: "", today: "", duration: 45, durationText: "45 分钟",
    durationMin: DURATION_MIN, durationMax: DURATION_MAX,
    note: "", noteCount: 0, saving: false
  },
  onLoad(options = {}) {
    const now = shanghaiClock();
    this.targetChild = options.childId;
    this.targetSubject = options.subjectId;
    this.setData({ date: options.day ?? now.date, time: now.time, today: now.date, subjectId: options.subjectId || "" });
    return this.load();
  },
  async load() {
    this.setData({ loading: true, error: "" });
    try {
      if (!validDay(this.data.date) || this.data.date > shanghaiClock().date)
        throw new Error("练习日期无效，请返回日程重新选择。");
      const scope = practiceScope();
      const profiles = await api.request("/children");
      if (scope !== practiceScope()) throw new Error("档案已变更，请从日程重新打开。");
      const selection = childContext.syncSelection(getApp(), profiles.filter(item => item.active !== false));
      const childId = selection.childId;
      if (this.targetChild && this.targetChild !== childId) throw new Error("档案已变更，请从日程重新打开。");
      if (!childId) throw new Error("请先建立学习档案");
      const child = selection.children[selection.childIndex];
      const member = getApp().globalData.currentMember;
      const bound = practiceScope();
      const all = await api.request(`/children/${childId}/subjects`);
      if (bound !== practiceScope()) throw new Error("档案已变更，请从日程重新打开。");
      const subjects = all.filter((item) => item.kind === "activity" && item.active !== false);
      if (this.targetSubject && !subjects.some(item => item.id === this.targetSubject))
        throw new Error("该活动已不可用，请从日程重新打开。");
      this.bound = bound;
      const subjectIndex = Math.max(0, subjects.findIndex((item) => item.id === this.data.subjectId));
      const subjectName = subjects.length ? subjects[subjectIndex].name : "";
      this.setData({
        loading: false, childId,
        childName: child ? child.name : "",
        kicker: child ? `课外活动 · ${child.name}` : "课外活动",
        canWrite: member ? ["manager", "editor"].includes(member.role) : !getApp().globalData.useCloud,
        subjects, subjectIndex,
        subjectId: subjects.length ? subjects[subjectIndex].id : "",
        subjectName,
        iconClass: ui.activityIcon(subjectName, "pri")
      });
    } catch (error) {
      this.bound = null;
      this.setData({ loading: false, error: error.message, subjects: [], subjectId: "" });
    }
  },
  setField(event) {
    const field = event.currentTarget.dataset.field;
    const value = event.detail.value;
    const update = { [field]: value, saveError: "" };
    if (field === "duration") update.durationText = `${Number(value) || 0} 分钟`;
    if (field === "note") update.noteCount = String(value).length;
    this.setData(update);
  },
  changeSubject(event) {
    const subjectIndex = Number(event.detail.value);
    const subject = this.data.subjects[subjectIndex];
    this.setData({ subjectIndex, subjectId: subject.id, subjectName: subject.name,
      iconClass: ui.activityIcon(subject.name, "pri"), saveError: "" });
  },
  openSettings() { wx.switchTab({ url: "/pages/settings/index" }); },
  async save() {
    if (this.data.loading || this.data.error || this.data.saving) return;
    if (this.bound !== practiceScope()) return this.setData({ saveError: "档案已变更，请从日程重新打开。" });
    if (!this.data.canWrite) return wx.showToast({ title: "你是只读成员，改动请找管理员", icon: "none" });
    if (!this.data.subjectId) return this.setData({ saveError: "先在设置里添加一项课外活动。" });
    const now = shanghaiClock();
    if (!validDay(this.data.date) || !/^([01]\d|2[0-3]):[0-5]\d$/.test(this.data.time)
        || this.data.date > now.date || (this.data.date === now.date && this.data.time > now.time)) {
      return this.setData({ today: now.date, saveError: "请选择已经发生的练习时间。" });
    }
    this.setData({ saving: true, saveError: "" });
    try {
      await api.request("/activity-records", { method: "POST", data: {
        child_id: this.data.childId,
        subject_id: this.data.subjectId,
        occurred_at: new Date(`${this.data.date}T${this.data.time}:00+08:00`).toISOString(),
        duration_minutes: Number(this.data.duration) || null,
        note: this.data.note || null
      } });
      wx.showToast({ title: "已记录", icon: "success" });
      setTimeout(() => wx.navigateBack(), 400);
    } catch (error) {
      /* 失败时表单原样保留，只在吸底按钮上方给出可重试的说明。 */
      this.setData({ saving: false, saveError: `${error.message}，这次练习还没保存，可以再试一次。` });
    }
  }
}));
