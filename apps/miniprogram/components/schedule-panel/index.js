const { themeState } = require("../../presentation/theme/state");
const { withThemeComponent } = require("../../presentation/theme/adapters");
const api = require("../../utils/api");
const ui = require("../../utils/ui");
const { shanghaiDay, validDay } = require("../../utils/schedule-date");

const WEEK_LABELS = ["一", "二", "三", "四", "五", "六", "日"];
const WEEKDAY_FULL = ["星期日", "星期一", "星期二", "星期三", "星期四", "星期五", "星期六"];
const KIND_LABELS = { class: "课外活动", activity: "自主活动", other: "其他安排", travel: "出行" };

// Both hosts share the request budget; obsolete queued reads never reach the API.
let running = 0;
const reads = [];
function drain() {
  while (running < 3 && reads.length) {
    const job = reads.shift();
    if (!job.current()) { job.resolve(null); continue; }
    running += 1;
    Promise.resolve().then(() => api.request(job.path)).then(job.resolve, job.reject).finally(() => { running -= 1; drain(); });
  }
}
function readSchedule(path, current) {
  return new Promise((resolve, reject) => { reads.push({ path, current, resolve, reject }); drain(); });
}
function dateKey(date) {
  return `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, "0")}-${String(date.getUTCDate()).padStart(2, "0")}`;
}
function weekFor(day, marks, todayKey) {
  const current = new Date(`${day}T12:00:00Z`);
  const selectedMonth = current.getUTCMonth();
  current.setUTCDate(current.getUTCDate() - (current.getUTCDay() + 6) % 7);
  return Array.from({ length: 7 }, (_, index) => {
    const value = new Date(current); value.setUTCDate(current.getUTCDate() + index);
    const key = dateKey(value);
    return { key, day: value.getUTCDate(), weekday: WEEK_LABELS[index], marked: !!marks[key], today: key === todayKey, dim: value.getUTCMonth() !== selectedMonth };
  });
}
function authority(childId, canWrite) {
  const state = getApp().globalData;
  return JSON.stringify([state.familyId, state.localActorId, state.currentMember && state.currentMember.id,
    state.currentMember && state.currentMember.role, childId, canWrite]);
}
function decorateItem(item, day, today, canWrite, completed) {
  const conflicts = item.conflicts || [];
  const recorded = completed.some((entry) => entry.id === item.id && entry.source === item.source && entry.day === day && entry.completed);
  return { ...item, occurrence_key: JSON.stringify([item.source, item.id, item.day || day]), completed: recorded, kind_label: KIND_LABELS[item.kind] || "其他安排",
    time_text: `${item.start_time}–${item.end_time}${item.workday_only ? " · 工作日" : item.repeat_weekly ? " · 每周重复" : " · 不重复"}`,
    action_text: recorded ? "查看或补充记录" : day < today ? "补记这次练习" : "记录这次练习",
    can_practice: !!(canWrite && item.subject_id && item.source !== "travel_arrangement" && day <= today),
    has_conflict: Boolean(item.has_conflict && conflicts.length),
    conflict_summary: conflicts.length > 1 ? `与 ${conflicts.length} 项安排时间重叠` : "",
    conflict_lines: conflicts.map((conflict) => `与「${conflict.name}」${conflict.start_time}–${conflict.end_time} 重叠 ${conflict.overlap_minutes} 分钟`)
  };
}

Component(withThemeComponent({
  options: { styleIsolation: "shared" },
  properties: { context: { type: Object, value: null } },
  observers: { context(value) { this.updateContext(value); } },
  data: {
    loading: true, error: "", childId: "", canWrite: false, todayKey: "", selectedDay: "", monthLabel: "", weekKicker: "", dayTitle: "",
    itemCount: 0, countKnown: false, expanded: false, summary: "正在加载", conflictCount: 0, weekEmpty: false, week: [], items: [], suggestions: [], workdayWarning: "",
    showEditor: false, editingId: "", eventName: "", eventKind: "class", eventDate: "", startTime: "18:00", endTime: "19:00",
    repeatWeekly: true, workdayOnly: false, saving: false, eventKey: "", endError: "", eventError: "", editorNotice: ""
  },
  lifetimes: {
    attached() { this.cache = this.cache || {}; if (this.data.context) this.updateContext(this.data.context); },
    detached() { this.active = false; this.loadGeneration = (this.loadGeneration || 0) + 1; }
  },
  pageLifetimes: {
    hide() { this.active = false; this.loadGeneration = (this.loadGeneration || 0) + 1; this.overlay(false); }
  },
  methods: {
    async updateContext(context) {
      if (!context || !context.active || !context.childId) {
        this.intentKey = ""; this.pendingIntent = null;
        this.active = false; this.loadGeneration = (this.loadGeneration || 0) + 1; this.overlay(false); return;
      }
      const identity = authority(context.childId, context.canWrite === true);
      const changed = identity !== this.identity;
      const resumed = !this.active;
      const today = validDay(context.today) ? context.today : shanghaiDay();
      const dayChanged = !!this.data.todayKey && today !== this.data.todayKey;
      if (changed || resumed || dayChanged || context.revision !== this.revision) this.foldOverride = null;
      let refresh = changed || resumed || context.revision !== this.revision;
      const correctDefault = dayChanged && !refresh && !this.explicitDay && !this.data.showEditor;
      this.active = true; this.identity = identity; this.revision = context.revision;
      this.hostContext = context;
      if (changed) {
        this.cache = {}; this.intentKey = ""; this.pendingIntent = null; this.explicitDay = false;
        this.editorVersion = (this.editorVersion || 0) + 1;
        this.setData({ selectedDay: today, items: [], itemCount: 0, countKnown: false, expanded: false, conflictCount: 0, workdayWarning: "", showEditor: false,
          editingId: "", eventName: "", eventError: "", editorNotice: "", saving: false });
      } else if (dayChanged) {
        if (correctDefault || (refresh && this.data.selectedDay === this.data.todayKey)) {
          this.setData({ selectedDay: today });
          this.explicitDay = false;
        }
        if (this.data.showEditor) this.setData({ editorNotice: "日期已跨日，请核对安排日期后保存。" });
      }
      this.setData({ childId: context.childId, canWrite: context.canWrite === true, todayKey: today });
      const intent = context.intent;
      if (intent && JSON.stringify(intent) !== this.intentKey) {
        this.intentKey = JSON.stringify(intent); this.pendingIntent = intent;
        this.foldOverride = true; this.setData({ expanded: true });
        this.explicitDay = validDay(intent.day);
        if (validDay(intent.day) && intent.day !== this.data.selectedDay) { this.setData({ selectedDay: intent.day }); refresh = true; }
      }
      this.overlay(this.data.showEditor);
      if (refresh) { this.cache = {}; return this.load(); }
      // Correct clock skew without re-reading a day already in this week's cache.
      if (correctDefault) return this.load({ reuse: true });
      if (dayChanged) {
        this.renderDay(this.data.selectedDay);
        this.publishWeek(this.data.selectedDay);
      }
      this.publishItems(this.rawItems || []);
      this.consumeIntent();
    },
    current(generation) { return this.active && generation === this.loadGeneration && this.identity === authority(this.data.childId, this.data.canWrite); },
    overlay(open) { this.triggerEvent("overlay", { open: !!open }); },
    resetCache() { this.cache = {}; },
    toggleExpanded() {
      if (!this.active || this.data.showEditor || this.data.saving) return;
      this.foldOverride = !this.data.expanded;
      this.setData({ expanded: this.foldOverride });
    },
    updateSummary() {
      const day = this.data.selectedDay === this.data.todayKey ? "今天" : ui.monthDay(this.data.selectedDay);
      const count = this.data.countKnown ? `${this.data.itemCount} 项${this.data.error ? " · 更新失败" : ""}`
        : this.data.loading ? "加载中" : this.data.error ? "加载失败" : "待加载";
      this.setData({ summary: `${day} ${count}` });
    },
    renderDay(selectedDay) {
      const week = weekFor(selectedDay, {}, this.data.todayKey);
      const keys = week.map((day) => day.key);
      this.cache = Object.fromEntries(Object.entries(this.cache || {}).filter(([key]) => keys.includes(key)));
      const [year, month] = selectedDay.split("-");
      const range = `${ui.monthDay(keys[0])} – ${ui.monthDay(keys[6])}`;
      this.setData({ selectedDay, week, weekEmpty: false,
        monthLabel: `${year} 年 ${Number(month)} 月`, weekKicker: keys.includes(this.data.todayKey) ? `本周 · ${range}` : range,
        dayTitle: `${ui.monthDay(selectedDay)} · ${WEEKDAY_FULL[new Date(`${selectedDay}T12:00:00Z`).getUTCDay()]}${selectedDay === this.data.todayKey ? " · 今天" : ""}` });
      this.triggerEvent("week", { kicker: this.data.weekKicker });
    },
    async load(options = {}) {
      if (!this.active || !this.data.childId) return;
      const generation = (this.loadGeneration || 0) + 1; this.loadGeneration = generation;
      const selectedDay = validDay(this.data.selectedDay) ? this.data.selectedDay : this.data.todayKey;
      this.renderDay(selectedDay);
      const cached = this.cache[selectedDay];
      this.setData({ loading: !options.silent && !(options.reuse && cached), error: "" });
      if (cached) this.publishItems(cached.items, cached.warning, true);
      else this.publishItems([], "", false);
      if (options.reuse && cached) {
        this.publishWeek(selectedDay);
        this.consumeIntent();
        return this.fillWeek(this.data.childId, selectedDay, generation);
      }
      try {
        const schedule = await readSchedule(`/children/${encodeURIComponent(this.data.childId)}/schedule?day=${selectedDay}`, () => this.current(generation));
        if (!schedule || !this.current(generation)) return;
        this.remember(selectedDay, schedule);
        this.publishItems(this.cache[selectedDay].items, this.cache[selectedDay].warning, true);
        this.setData({ loading: false });
        this.updateSummary();
        this.publishWeek(selectedDay);
        this.consumeIntent();
        this.fillWeek(this.data.childId, selectedDay, generation);
      } catch (error) {
        if (this.current(generation)) { this.setData({ loading: false, error: error.message }); this.updateSummary(); }
      }
    },
    remember(day, schedule) {
      const seen = new Set();
      const items = (schedule.items || []).filter((item) => {
        const key = JSON.stringify([item.id, item.source, item.day || day]);
        if (seen.has(key)) return false; seen.add(key); return true;
      }).sort((left, right) => left.start_time.localeCompare(right.start_time) || String(left.id).localeCompare(String(right.id)) || String(left.source).localeCompare(String(right.source)));
      this.cache[day] = { items, warning: schedule.workday_calendar_warning ? "工作日安排待更新" : "" };
    },
    publishItems(items, warning = this.data.workdayWarning, known = this.data.countKnown) {
      this.rawItems = items;
      const context = this.hostContext || {};
      const decorated = items.map((item) => decorateItem(item, this.data.selectedDay, this.data.todayKey, this.data.canWrite, context.completed || []));
      const scheduled = new Set(items.map((item) => item.subject_id).filter(Boolean));
      const suggestions = this.data.canWrite && this.data.selectedDay === this.data.todayKey
        ? (context.suggestions || []).filter((item) => item.subject_id && !scheduled.has(item.subject_id)) : [];
      const expanded = this.data.showEditor ? this.data.expanded : this.foldOverride === null
        ? (known ? decorated.length > 0 : this.data.expanded) : this.foldOverride;
      this.setData({ items: decorated, itemCount: decorated.length, countKnown: known, expanded, conflictCount: decorated.filter((item) => item.has_conflict).length,
        workdayWarning: warning, suggestions });
      this.updateSummary();
    },
    async fillWeek(childId, selectedDay, generation) {
      const pending = this.data.week.map((day) => day.key).filter((key) => !this.cache[key]);
      await Promise.all(pending.map(async (key) => {
        try {
          const schedule = await readSchedule(`/children/${encodeURIComponent(childId)}/schedule?day=${key}`, () => this.current(generation));
          if (!schedule || !this.current(generation)) return;
          this.remember(key, schedule); this.publishWeek(selectedDay);
        } catch { /* Unknown day markers stay unknown; they never establish an empty week. */ }
      }));
      if (this.current(generation)) this.publishWeek(selectedDay);
    },
    publishWeek(selectedDay) {
      const marks = {}; Object.entries(this.cache).forEach(([key, entry]) => { marks[key] = entry.items.length > 0; });
      const week = weekFor(selectedDay, marks, this.data.todayKey);
      const empty = week.every((day) => this.cache[day.key] && !this.cache[day.key].items.length && !this.cache[day.key].warning);
      this.setData({ week, weekEmpty: empty });
    },
    consumeIntent() {
      const intent = this.pendingIntent; if (!intent || this.data.loading || this.data.error) return;
      this.pendingIntent = null;
      if (intent.create) this.openCreate();
      else if (intent.eventId) this.openEvent({ currentTarget: { dataset: { id: intent.eventId, source: intent.source } } });
    },
    chooseDay(event) {
      const day = event.currentTarget.dataset.day;
      if (!this.active || this.data.showEditor || !validDay(day)) return;
      this.foldOverride = true; this.setData({ expanded: true });
      if (day === this.data.selectedDay) return;
      this.explicitDay = day !== this.data.todayKey;
      this.pendingIntent = null;
      this.setData({ selectedDay: day }); return this.load({ silent: !!this.cache[day] });
    },
    chooseDate(event) { return this.chooseDay({ currentTarget: { dataset: { day: event.detail.value } } }); },
    backToday() { return this.chooseDay({ currentTarget: { dataset: { day: this.data.todayKey } } }); },
    shiftWeek(event) { this.shiftWeekBy(Number(event.currentTarget.dataset.offset)); },
    shiftWeekBy(offset) {
      if (offset !== 7 && offset !== -7) return;
      const date = new Date(`${this.data.selectedDay}T12:00:00Z`); date.setUTCDate(date.getUTCDate() + offset);
      return this.chooseDay({ currentTarget: { dataset: { day: dateKey(date) } } });
    },
    weekTouchStart(event) { const touch = event.touches[0]; this.swipe = touch ? { x: touch.clientX, y: touch.clientY } : null; },
    weekTouchEnd(event) {
      const touch = event.changedTouches[0]; if (!this.swipe || !touch) return;
      const x = touch.clientX - this.swipe.x, y = touch.clientY - this.swipe.y; this.swipe = null;
      if (Math.abs(x) >= 60 && Math.abs(x) > Math.abs(y)) this.shiftWeekBy(x < 0 ? 7 : -7);
    },
    openCreate() {
      if (!this.active || !this.data.canWrite || this.data.showEditor) return;
      this.editorVersion = (this.editorVersion || 0) + 1;
      this.setData({ showEditor: true, editingId: "", eventName: "", eventKind: "class", eventDate: this.data.selectedDay,
        startTime: "18:00", endTime: "19:00", repeatWeekly: true, workdayOnly: false, endError: "", eventError: "", editorNotice: "", eventKey: api.newIdempotencyKey("calendar") });
      this.overlay(true);
    },
    openEvent(event) {
      if (!this.active || this.data.showEditor) return;
      const { id, source } = event.currentTarget.dataset;
      const item = this.data.items.find((row) => row.id === id && (!source || row.source === source)); if (!item) return;
      if (item.source === "activity_schedule") { getApp().globalData.openActivitySubjectId = item.subject_id; return this.openSettings(); }
      if (item.source === "travel_arrangement") { getApp().globalData.openTravelArrangementId = item.id; return this.openSettings(); }
      this.editorVersion = (this.editorVersion || 0) + 1;
      this.setData({ showEditor: true, editingId: item.id, eventName: item.name, eventKind: item.kind,
        eventDate: item.event_date || item.day || this.data.selectedDay, startTime: item.start_time, endTime: item.end_time,
        repeatWeekly: Boolean(item.repeat_weekly), workdayOnly: Boolean(item.workday_only), endError: "", eventError: "", editorNotice: "", eventKey: "" });
      this.overlay(true);
    },
    closeEditor() { if (this.data.saving) return; this.editorVersion = (this.editorVersion || 0) + 1; this.setData({ showEditor: false }); this.overlay(false); },
    contain() {},
    setField(event) {
      if (!this.active || !this.data.canWrite || this.data.saving) return;
      const field = event.currentTarget.dataset.field; const value = event.detail.value;
      if (!["eventName", "eventDate", "startTime", "endTime"].includes(field)) return;
      const updates = { [field]: value };
      if (field === "startTime" || field === "endTime") {
        const start = field === "startTime" ? value : this.data.startTime, end = field === "endTime" ? value : this.data.endTime;
        updates.endError = end <= start ? "结束时间要晚于开始时间" : "";
      }
      this.setData(updates);
    },
    chooseKind(event) { const kind = event.currentTarget.dataset.kind; if (this.active && this.data.canWrite && !this.data.saving && ["class", "activity", "other"].includes(kind)) this.setData({ eventKind: kind }); },
    chooseRepeatMode(event) {
      if (!this.active || !this.data.canWrite || this.data.saving) return;
      const mode = event.currentTarget.dataset.mode; if (!["once", "weekly", "workday"].includes(mode)) return;
      this.setData({ repeatWeekly: mode === "weekly", workdayOnly: mode === "workday", eventError: "" });
    },
    openSettings() { if (this.active) wx.switchTab({ url: "/pages/settings/index" }); },
    openActivity(event) {
      if (!this.active || !this.data.canWrite || this.data.selectedDay > this.data.todayKey || this.data.showEditor) return;
      const { id, source, subjectId } = event.currentTarget.dataset;
      const item = id ? this.data.items.find((row) => row.id === id && (!source || row.source === source)) : this.data.suggestions.find((row) => row.subject_id === subjectId);
      if (!item || !item.subject_id || item.source === "travel_arrangement") return;
      wx.navigateTo({ url: `/pages/activity/edit?subjectId=${encodeURIComponent(item.subject_id)}&childId=${encodeURIComponent(this.data.childId)}&day=${this.data.selectedDay}` });
    },
    canSave(version, identity) { return this.active && this.data.canWrite && this.data.showEditor && version === this.editorVersion && identity === this.identity && identity === authority(this.data.childId, this.data.canWrite); },
    sameEditor(version, identity) { return identity === this.identity && version === this.editorVersion && identity === authority(this.data.childId, this.data.canWrite); },
    async saveEvent() {
      const version = this.editorVersion, identity = this.identity;
      if (this.data.saving || !this.canSave(version, identity)) return;
      if (!this.data.eventName.trim()) return wx.showToast({ title: "请填写日程名称", icon: "none" });
      if (!validDay(this.data.eventDate)) return this.setData({ eventError: "请核对有效的安排日期。" });
      if (!/^\d{2}:\d{2}$/.test(this.data.startTime) || !/^\d{2}:\d{2}$/.test(this.data.endTime) || this.data.endTime <= this.data.startTime) {
        this.setData({ endError: "结束时间要晚于开始时间" }); return wx.showToast({ title: "结束时间需晚于开始时间", icon: "none" });
      }
      this.setData({ saving: true, eventError: "" });
      const payload = { name: this.data.eventName.trim(), event_date: this.data.eventDate, start_time: this.data.startTime, end_time: this.data.endTime,
        kind: this.data.eventKind, repeat_weekly: this.data.repeatWeekly, workday_only: this.data.workdayOnly };
      try {
        if (this.data.editingId) await api.request(`/calendar-events/${encodeURIComponent(this.data.editingId)}`, { method: "PATCH", data: payload });
        else await api.request("/calendar-events", { method: "POST", idempotencyKey: this.data.eventKey, data: { ...payload, child_id: this.data.childId } });
        if (!this.sameEditor(version, identity)) return;
        this.explicitDay = payload.event_date !== this.data.todayKey;
        this.setData({ showEditor: false, saving: false, selectedDay: payload.event_date }); this.overlay(false); this.resetCache();
        this.triggerEvent("changed", { childId: this.data.childId, day: payload.event_date }); await this.load();
      } catch (error) { if (this.sameEditor(version, identity)) this.setData({ saving: false, eventError: `${error.message}，已保留你的输入。` }); }
    },
    async deleteEvent() {
      const version = this.editorVersion, identity = this.identity, id = this.data.editingId;
      if (!id || this.data.saving || !this.canSave(version, identity)) return;
      const confirmed = await new Promise((resolve) => wx.showModal({ title: "删除这条日程？",
        content: "删除后它不会再出现在日程和今日；重复安排会删除整个系列，已经记录的练习不受影响。",
        confirmText: "删除", confirmColor: themeState.current().tokens["pk-native-danger"], success: (result) => resolve(result.confirm), fail: () => resolve(false) }));
      if (!confirmed || this.data.saving || !this.canSave(version, identity)) return;
      this.setData({ saving: true });
      try {
        await api.request(`/calendar-events/${encodeURIComponent(id)}`, { method: "DELETE" });
        if (!this.sameEditor(version, identity)) return;
        this.setData({ showEditor: false, saving: false }); this.overlay(false); this.resetCache();
        this.triggerEvent("changed", { childId: this.data.childId, day: this.data.selectedDay }); await this.load();
      } catch (error) { if (this.sameEditor(version, identity)) this.setData({ saving: false, eventError: `${error.message}，请重试。` }); }
    }
  }
}));
