const { withThemePage } = require("../../presentation/theme/adapters");
const api = require("../../utils/api");
const { dayLabel } = require("../../utils/date");

const POLL_LIMIT = 10;
const DAY_MS = 24 * 60 * 60 * 1000;
const MAX_LENGTH = { prompt: 240, answer: 120, explanation: 240 };

function scopeErrorKind(error) {
  if ([401, 403, 404].includes(error.statusCode)) return "unavailable";
  if ([409, 410].includes(error.statusCode)) return "expired";
  return "";
}

function canWrite() {
  const context = getApp().globalData;
  const member = context.currentMember;
  return member ? ["manager", "editor"].includes(member.role) : !context.useCloud;
}

function option(value) {
  try { return decodeURIComponent(String(value || "")); } catch { return ""; }
}

function safeSource(source) {
  if (!source || typeof source.url !== "string" || source.url.length > 2048
      || /[\u0000-\u001f\\@]/.test(source.url)) return null;
  const match = /^https:\/\/([^/?#]+)(?:[/?#]|$)/i.exec(source.url);
  const host = match && match[1].toLowerCase();
  if (!host || !/^(?:[a-z0-9-]+\.)+[a-z]{2,}$/.test(host)
      || host !== String(source.domain || "").toLowerCase()) return null;
  return { title: String(source.title || host), domain: host, url: source.url };
}

function visibleQuestion(question) {
  return { id: question.id, subject_name: question.subject_name, knowledge_name: question.knowledge_name,
    kind: question.kind, prompt: question.prompt, answer: question.answer, explanation: question.explanation,
    source: safeSource(question.source), expanded: false, edited: false };
}

function stateCopy(state, availableRetry, canEdit, stopped) {
  if (state === "queued") return { title: "正在准备复习题", detail: stopped ? "可以刷新进度。" : "已加入准备队列。" };
  if (state === "running") return { title: "正在准备复习题", detail: stopped ? "可以刷新进度。" : "整理好后会显示在这里。" };
  if (state === "failed") return { title: "这次没整理出复习题", detail: availableRetry && canEdit ? "可以再试一次。" : "请返回复习安排继续手动复习。" };
  if (state === "empty") return { title: "今天没有可用的复习题", detail: "仍可在今日查看复习安排。" };
  if (state === "cancelled") return { title: "题单已停止准备", detail: "请返回今日查看当前安排。" };
  if (state === "idle") return { title: "题单还未开始", detail: canEdit ? "可以刷新进度。" : "目前没有可查看的复习题。" };
  return { title: "", detail: "" };
}

Page(withThemePage({
  data: {
    childId: "", day: "", planId: "", dateLabel: "", canWrite: false,
    loading: true, error: "", errorKind: "", state: "idle", stateTitle: "", stateDetail: "",
    questionCount: 0, eligibleCount: 0, availableRetry: false, failedAttempt: null,
    searchStatus: "not_requested", questions: [], pollStopped: false, retrying: false,
    editingId: "", editPrompt: "", editAnswer: "", editExplanation: "", editErrors: {}, copiedId: ""
  },
  onLoad(options) {
    const childId = option(options.childId), day = option(options.day), planId = option(options.planId);
    this.bankMode = options.bank === "1";
    const shanghaiStart = /^\d{4}-\d{2}-\d{2}$/.test(day) ? Date.parse(`${day}T00:00:00+08:00`) : NaN;
    this.expiresAt = shanghaiStart + DAY_MS;
    this.setData({ childId, day, planId, dateLabel: Number.isFinite(shanghaiStart) ? dayLabel(day) : "" });
  },
  onShow() {
    this.active = true;
    this.run = (this.run || 0) + 1;
    this.pollCount = 0;
    this.ensured = false;
    const context = getApp().globalData;
    this.bound = { familyId: context.familyId, childId: this.data.childId, day: this.data.day,
      planId: this.data.planId, memberId: context.currentMember && context.currentMember.id,
      role: context.currentMember && context.currentMember.role, useCloud: context.useCloud };
    this.setData({ canWrite: canWrite(), loading: true, error: "", errorKind: "", state: "idle",
      stateTitle: "", stateDetail: "", questionCount: 0, eligibleCount: 0, availableRetry: false,
      failedAttempt: null, searchStatus: "not_requested", questions: [], editingId: "", editPrompt: "",
      editAnswer: "", editExplanation: "", editErrors: {}, copiedId: "", pollStopped: false, retrying: false });
    return this.read();
  },
  onHide() {
    this.active = false;
    this.run = (this.run || 0) + 1;
    if (this.pollTimer) clearTimeout(this.pollTimer);
    this.pollTimer = null;
    this.clearExpiry();
    this.bound = null;
    this.setData({ questions: [], editingId: "", editPrompt: "", editAnswer: "", editExplanation: "", editErrors: {},
      retrying: false, copiedId: "" });
  },
  onUnload() { this.onHide(); },
  onFamilyScopeChanged() {
    if (this.active) this.guardScope();
  },
  onPullDownRefresh() {
    this.refreshProgress();
    if (wx.stopPullDownRefresh) wx.stopPullDownRefresh();
  },
  current(run, familyId, role) {
    if (!this.active || this.run !== run || !this.guardScope()) return false;
    const context = getApp().globalData;
    return context.familyId === familyId
      && ((context.currentMember && context.currentMember.role) || "") === role;
  },
  isBoundScope() {
    const context = getApp().globalData, bound = this.bound;
    return !!(this.active && bound && context.familyId === bound.familyId
      && context.selectedChildId === bound.childId && this.data.childId === bound.childId
      && this.data.day === bound.day && this.data.planId === bound.planId
      && (context.currentMember && context.currentMember.id) === bound.memberId
      && (context.currentMember && context.currentMember.role) === bound.role
      && context.useCloud === bound.useCloud);
  },
  guardScope() {
    if (this.active && Date.now() >= this.expiresAt) {
      this.invalidateScope("expired", "今日复习安排已更新");
      return false;
    }
    if (this.isBoundScope()) return true;
    if (this.active) this.invalidateScope("unavailable", "当前无法查看题单");
    return false;
  },
  scheduleExpiry() {
    if (this.expiryTimer !== null && this.expiryTimer !== undefined) return;
    const delay = this.expiresAt - Date.now();
    if (!Number.isFinite(delay) || delay > DAY_MS) return;
    const run = this.run;
    this.expiryTimer = setTimeout(() => {
      if (this.run !== run) return;
      this.expiryTimer = null;
      if (this.guardScope()) this.scheduleExpiry();
    }, Math.max(0, delay));
  },
  clearExpiry() {
    if (this.expiryTimer !== null && this.expiryTimer !== undefined) clearTimeout(this.expiryTimer);
    this.expiryTimer = null;
  },
  invalidateScope(kind, message) {
    if (this.pollTimer) clearTimeout(this.pollTimer);
    this.pollTimer = null;
    this.clearExpiry();
    this.readSequence = (this.readSequence || 0) + 1;
    this.ensured = true;
    this.setData({ loading: false, errorKind: kind, error: message, state: "idle", stateTitle: "", stateDetail: "",
      questionCount: 0, eligibleCount: 0, availableRetry: false, failedAttempt: null,
      searchStatus: "not_requested", questions: [], pollStopped: false, retrying: false,
      editingId: "", editPrompt: "", editAnswer: "", editExplanation: "", editErrors: {}, copiedId: "" });
  },
  requestPath() {
    return `/children/${encodeURIComponent(this.data.childId)}/review-worksheets/today`;
  },
  scope() { return { day: this.data.day, plan_id: this.data.planId }; },
  async read() {
    if (!this.guardScope()) return;
    const run = this.run, context = getApp().globalData;
    const familyId = context.familyId, role = (context.currentMember && context.currentMember.role) || "";
    const sequence = (this.readSequence || 0) + 1;
    this.readSequence = sequence;
    if (!this.data.childId || !/^\d{4}-\d{2}-\d{2}$/.test(this.data.day) || !this.data.planId
        || context.selectedChildId !== this.data.childId) {
      this.invalidateScope("unavailable", "当前无法查看题单");
      return;
    }
    this.scheduleExpiry();
    const { day, plan_id: planId } = this.scope();
    try {
      const snapshot = await api.request(`${this.requestPath()}?day=${encodeURIComponent(day)}`
        + `&plan_id=${encodeURIComponent(planId)}&include_questions=true`);
      if (!this.current(run, familyId, role) || sequence !== this.readSequence) return;
      if (!this.applySnapshot(snapshot)) return;
      if (!this.bankMode && snapshot.state === "idle" && this.data.canWrite && !this.ensured) {
        this.ensured = true;
        await this.ensure(run, familyId, role, sequence);
      }
    } catch (error) {
      if (!this.current(run, familyId, role) || sequence !== this.readSequence) return;
      const kind = scopeErrorKind(error) || "read-error";
      const message = kind === "expired" ? "今日复习安排已更新" : kind === "unavailable"
        ? "当前无法查看题单" : "题单暂时没读到";
      if (kind === "read-error") this.setData({ loading: false, errorKind: kind, error: message });
      else this.invalidateScope(kind, message);
    }
  },
  async ensure(run, familyId, role, sequence) {
    if (!this.guardScope()) return;
    try {
      const snapshot = await api.request(this.requestPath(), { method: "POST", data: this.scope() });
      if (!this.current(run, familyId, role)) return;
      if (!this.matchesResponse(snapshot)) { this.invalidateScope("expired", "今日复习安排已更新"); return; }
      if (sequence !== this.readSequence) { await this.read(); return; }
      if (snapshot.state === "succeeded") await this.read();
      else this.applySnapshot(snapshot);
    } catch (error) {
      if (!this.current(run, familyId, role)) return;
      const kind = scopeErrorKind(error);
      if (kind) {
        this.invalidateScope(kind, kind === "expired" ? "今日复习安排已更新" : "当前无法查看题单");
        return;
      }
      // 传输失败无法证明 POST 已落库；下一次显式读取以服务端 idle/queued 为准决定是否重试。
      this.ensured = false;
      if (sequence !== this.readSequence) { await this.read(); return; }
      this.setData({ loading: false, errorKind: "read-error", error: "题单暂时没准备好" });
    }
  },
  matchesResponse(snapshot) {
    return !!(snapshot && snapshot.day === this.data.day && snapshot.plan_id === this.data.planId);
  },
  applySnapshot(snapshot) {
    if (!this.matchesResponse(snapshot)) {
      this.invalidateScope("expired", "今日复习安排已更新");
      return false;
    }
    if (this.pollTimer) clearTimeout(this.pollTimer);
    this.pollTimer = null;
    const existing = new Map(this.data.questions.map((item) => [item.id, item]));
    const questions = snapshot.state === "succeeded" && Array.isArray(snapshot.questions)
      ? snapshot.questions.slice(0, 6).map((row) => {
        const remote = visibleQuestion(row), local = existing.get(remote.id);
        if (local && local.edited) return { ...local, expanded: local.expanded };
        return { ...remote, expanded: !!(local && local.expanded) };
      }) : [];
    const editingId = questions.some((item) => item.id === this.data.editingId) ? this.data.editingId : "";
    const copy = stateCopy(snapshot.state, snapshot.available_retry, this.data.canWrite, this.data.pollStopped);
    this.setData({ loading: false, error: "", errorKind: "", state: snapshot.state,
      stateTitle: copy.title, stateDetail: copy.detail, questionCount: snapshot.question_count || 0,
      eligibleCount: snapshot.eligible_count || 0, availableRetry: !!snapshot.available_retry,
      failedAttempt: snapshot.failed_attempt, searchStatus: snapshot.search_status || "not_requested",
      questions, editingId, editErrors: editingId ? this.data.editErrors : {} });
    if (snapshot.state === "queued" || snapshot.state === "running") this.schedulePoll();
    return true;
  },
  schedulePoll() {
    if (!this.active || this.pollTimer || this.data.pollStopped) return;
    if (this.pollCount >= POLL_LIMIT) {
      this.setData({ pollStopped: true, stateDetail: "可以刷新进度。" });
      return;
    }
    this.pollTimer = setTimeout(() => {
      this.pollTimer = null;
      if (!this.active) return;
      this.pollCount += 1;
      this.read();
    }, 3000);
  },
  refreshProgress() {
    if (!this.guardScope()) return;
    if (this.data.retrying) return;
    if (this.pollTimer) clearTimeout(this.pollTimer);
    this.pollTimer = null;
    this.pollCount = 0;
    this.setData({ pollStopped: false, error: "", errorKind: "", loading: !this.data.questions.length });
    return this.read();
  },
  async retry() {
    if (!this.guardScope()) return;
    if (!this.data.canWrite || !canWrite() || !this.active || this.data.state !== "failed" || !this.data.availableRetry
        || !Number.isInteger(this.data.failedAttempt) || this.data.retrying) return;
    const run = this.run, context = getApp().globalData;
    const familyId = context.familyId, role = (context.currentMember && context.currentMember.role) || "";
    const sequence = this.readSequence;
    this.setData({ retrying: true, error: "" });
    try {
      const snapshot = await api.request(`${this.requestPath()}/retry`, { method: "POST",
        data: { ...this.scope(), failed_attempt: this.data.failedAttempt } });
      if (!this.current(run, familyId, role)) return;
      if (!this.matchesResponse(snapshot)) { this.invalidateScope("expired", "今日复习安排已更新"); return; }
      if (sequence !== this.readSequence) { this.setData({ retrying: false }); await this.read(); return; }
      this.setData({ retrying: false, pollStopped: false });
      this.pollCount = 0;
      if (snapshot.state === "succeeded") await this.read();
      else this.applySnapshot(snapshot);
    } catch (error) {
      if (!this.current(run, familyId, role)) return;
      const kind = scopeErrorKind(error);
      if (error.statusCode === 409) {
        this.invalidateScope("expired", "题单状态已更新");
        this.setData({ loading: true });
        await this.read();
      } else if (kind) {
        this.invalidateScope(kind, kind === "expired" ? "今日复习安排已更新" : "当前无法查看题单");
      } else if (sequence !== this.readSequence) {
        this.setData({ retrying: false });
        await this.read();
      } else this.setData({ retrying: false, error: "这次未能重试，请稍后再试" });
    }
  },
  toggleAnswer(event) {
    if (!this.guardScope()) return;
    const id = event.currentTarget.dataset.id;
    this.setData({ questions: this.data.questions.map((item) => item.id === id
      ? { ...item, expanded: !item.expanded } : item), copiedId: "" });
    if (this.data.editingId === id) this.cancelEdit();
  },
  startEdit(event) {
    if (!this.guardScope()) return;
    if (!this.data.canWrite || !canWrite() || !this.active || this.data.state !== "succeeded") return;
    const item = this.data.questions.find((row) => row.id === event.currentTarget.dataset.id && row.expanded);
    if (!item) return;
    this.setData({ editingId: item.id, editPrompt: item.prompt, editAnswer: item.answer,
      editExplanation: item.explanation, editErrors: {} });
  },
  editField(event) {
    if (!this.guardScope()) return;
    const name = event.currentTarget.dataset.field;
    const key = { prompt: "editPrompt", answer: "editAnswer", explanation: "editExplanation" }[name];
    if (!this.data.editingId || !key) return;
    this.setData({ [key]: event.detail.value, editErrors: { ...this.data.editErrors, [name]: "" } });
  },
  cancelEdit() {
    if (!this.guardScope()) return;
    this.setData({ editingId: "", editPrompt: "", editAnswer: "", editExplanation: "", editErrors: {} });
  },
  applyEdit() {
    if (!this.guardScope()) return;
    if (!this.data.canWrite || !canWrite() || !this.active || !this.data.editingId) return;
    const values = { prompt: String(this.data.editPrompt || "").trim(),
      answer: String(this.data.editAnswer || "").trim(), explanation: String(this.data.editExplanation || "").trim() };
    const names = { prompt: "题干", answer: "参考答案", explanation: "解析" };
    const errors = {};
    for (const key of Object.keys(values)) {
      if (!values[key]) errors[key] = `请输入${names[key]}`;
      else if (Array.from(values[key]).length > MAX_LENGTH[key]) errors[key] = `${names[key]}不能超过 ${MAX_LENGTH[key]} 字`;
    }
    if (Object.keys(errors).length) { this.setData({ editErrors: errors }); return; }
    const id = this.data.editingId;
    this.setData({ questions: this.data.questions.map((item) => item.id === id
      ? { ...item, ...values, source: null, expanded: true, edited: true } : item),
    editingId: "", editPrompt: "", editAnswer: "", editExplanation: "", editErrors: {}, copiedId: "" });
  },
  copySource(event) {
    if (!this.guardScope()) return;
    const item = this.data.questions.find((row) => row.id === event.currentTarget.dataset.id && row.expanded);
    if (!item || !item.source || !wx.setClipboardData) return;
    const run = this.run, context = getApp().globalData;
    const familyId = context.familyId, role = (context.currentMember && context.currentMember.role) || "";
    const url = item.source.url;
    wx.setClipboardData({ data: url,
      success: () => {
        if (this.current(run, familyId, role)
            && this.data.questions.some((row) => row.id === item.id && row.source && row.source.url === url)) {
          this.setData({ copiedId: item.id });
        }
      },
      fail: () => {
        if (this.current(run, familyId, role)) wx.showToast({ title: "复制失败，请重试", icon: "none" });
      } });
  },
  backToday() { wx.navigateBack({ delta: 1 }); }
}));
