/* Server-owned intake state, shared by the current detail page and old deep links. */
const api = require("../../utils/api");
const { friendlyTime } = require("../../utils/date");

const PHASES = {
  uploading: "等待上传照片", analyzing: "正在识别", resolving: "正在匹配知识点",
  saving: "正在保存", needs_input: "需要补充归属", save_failed: "尚未保存",
  failed: "识别未完成", saved: "学习已保存", cancelled: "未保存内容已取消"
};
const KINDS = ["hanzi", "word", "sentence", "math", "concept"];

function intakeView(value) {
  const saved = Number(value.saved_count || 0);
  const state = value.save_state || value.processing_phase;
  let label = PHASES[value.processing_phase] || PHASES[state] || "正在处理";
  if (state === "partial") label = "部分已保存";
  if (state === "saved" && !saved) label = "未保存学习内容";
  return {
    label, saved, unresolved: Number(value.unresolved_count || 0),
    remaining: Number(value.remaining_count || 0), cancelled: Number(value.cancelled_count || 0),
    busy: ["uploading", "analyzing", "resolving", "saving"].includes(value.processing_phase),
    actions: value.available_actions || [],
    resolutions: (value.resolutions || []).slice(0, 20).map(slot => ({ ...slot,
      candidates: (slot.candidates || []).slice(0, 20), selected: "" })),
    receipts: (value.commit_receipts || []).slice(0, 20)
  };
}

function privateIdentity(kind, object, sense, boundary) {
  if (kind === "hanzi") return { character: object.trim() };
  if (kind === "word") return { lemma: object.trim(), sense: sense.trim() };
  const key = { sentence: "frame_code", math: "method_code", concept: "concept_code" }[kind];
  return { [key]: `parent-${kind}`, boundary: `${object.trim()}：${boundary.trim()}` };
}

const data = {
  newIntake: false, intakeView: null, intakeBusy: false, intakeError: "",
  intakeSubjects: [], intakeSubjectIndex: -1, intakeSubjectName: "请选择科目",
  intakeManual: false, intakeChild: "", intakeDate: "", intakeText: "", intakeTextKind: 0,
  intakeSupplement: null, intakeKindNames: ["汉字", "英语单词", "英语句式", "数学题型", "其他概念"],
  intakeCorrectionOpen: false, intakeCorrectionNote: "", intakeCommitIndex: 0
};

const methods = {
  clearIntakePrivate() {
    this.intakeDeferred = null;
    this.intakePending = null;
    this.setData({ canWrite: false, submission: null, intakeView: null, intakeText: "",
      intakeSubjects: [], intakeSupplement: null, intakeCorrectionNote: "", intakeBusy: false });
  },
  resumeIntake() {
    if (this.intakeCurrentScope && !this.intakeCurrentScope()) {
      this.clearIntakePrivate();
      this.setData({ loading:false, intakeError:"档案已变化，请返回记录页" });
      return true;
    }
    if (this.intakeDeferred) {
      this.setData({ id: this.intakeDeferred.id, intakeBusy: false });
      this.applyIntake(this.intakeDeferred);
      this.intakeDeferred = null;
      if (this.data.intakeView.busy) this.scheduleIntakePoll();
      return true;
    }
    if (this.data.newIntake && this.data.intakeManual) {
      this.setData({ intakeBusy: false });
      if (!this.data.intakeSubjects.length) this.loadIntakeSubjects(this.data.submission ? this.data.submission.child_id : this.data.intakeChild);
      return true;
    }
    return false;
  },
  applyIntake(submission) {
    this.setData({ newIntake: true, submission: { ...submission, time_label: friendlyTime(submission.occurred_at) }, intakeView: intakeView(submission),
      editing: false, loading: false, proposal: null, groups: [],
      intakeManual: false, intakeSupplement: null, intakeError: "" });
    if (wx.setNavigationBarTitle) wx.setNavigationBarTitle({ title: "学习结果" });
  },
  async loadIntakeSubjects(childId) {
    const generation = this.loadRequest;
    try {
      const result = await api.request(`/children/${encodeURIComponent(childId)}/subjects`);
      if (this.hidden || generation !== this.loadRequest) return;
      if (this.intakeCurrentScope && !this.intakeCurrentScope()) return this.clearIntakePrivate();
      const subjects = (Array.isArray(result) ? result : result.items || [])
        .filter(item => item.kind === "learning").slice(0, 50);
      const current = this.data.intakeSubjects[this.data.intakeSubjectIndex];
      const index = subjects.findIndex(item => item.id === (current && current.id));
      const selected = index >= 0 ? index : subjects.length === 1 ? 0 : -1;
      this.setData({ intakeSubjects: subjects, intakeSubjectIndex: selected,
        intakeSubjectName: selected >= 0 ? subjects[selected].name : "请选择科目" });
    } catch (error) {
      if (!this.hidden && generation === this.loadRequest) {
        if ([401, 403, 404].includes(error.statusCode)) this.clearIntakePrivate();
        this.setData({ intakeError: error.message });
      }
    }
  },
  async initManualIntake(options) {
    const member = typeof getApp === "function" && getApp().globalData.currentMember;
    const today = new Date();
    const date = options.date || `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
    const global = getApp().globalData;
    const intent = options.current === "1" ? global.manualLearningIntent : null;
    if (options.current === "1") delete global.manualLearningIntent;
    const validIntent = intent && !intent.targetSubmissionId && intent.childId === options.child && typeof intent.scope === "function" && intent.scope();
    if (options.current === "1" && !validIntent) {
      this.setData({ loading: false, canWrite: false, intakeError: "档案已变化，请返回记录页重新操作" });
      return;
    }
    this.intakeCurrentTime = validIntent ? intent.occurredAt : "";
    this.intakeCurrentScope = validIntent ? intent.scope : null;
    this.setData({ newIntake: true, intakeManual: true, loading: false,
      intakeChild: options.child || "", intakeDate: date,
      intakeCurrent: !!validIntent, intakeText: validIntent ? intent.text : "",
      canWrite: !member || member.role !== "viewer" });
    if (wx.setNavigationBarTitle) wx.setNavigationBarTitle({ title: "手动录入" });
    if (!options.child) { this.setData({ intakeError: "请先选择孩子" }); return; }
    await this.loadIntakeSubjects(options.child);
  },
  intakeField(event) {
    const field = event.currentTarget.dataset.field;
    if (!["intakeText", "intakeDate", "intakeCorrectionNote", "intakeTextKind"].includes(field) || this.data.intakeBusy) return;
    this.setData({ [field]: field === "intakeTextKind" ? Number(event.detail.value) : event.detail.value });
  },
  intakeSubject(event) {
    if (this.data.intakeBusy) return;
    const index = Number(event.detail.value), selected = this.data.intakeSubjects[index];
    if (selected) this.setData({ intakeSubjectIndex: index, intakeSubjectName: selected.name });
  },
  intakePick(event) {
    if (this.data.intakeBusy) return;
    const { slot, candidate } = event.currentTarget.dataset;
    this.setData({ "intakeView.resolutions": this.data.intakeView.resolutions.map(item =>
      item.slot_id === slot && item.candidates.some(value => value.id === candidate)
        ? { ...item, selected: candidate } : item) });
  },
  async intakePost(path, payload) {
    if (this.intakeCurrentScope && !this.intakeCurrentScope()) { this.clearIntakePrivate(); return null; }
    if (!this.data.canWrite || this.data.intakeBusy) return null;
    const generation = this.loadRequest, signature = JSON.stringify({ path, payload });
    if (!this.intakePending || this.intakePending.signature !== signature) {
      this.intakePending = { signature, key: api.newIdempotencyKey("intake") };
    }
    this.setData({ intakeBusy: true, intakeError: "" });
    try {
      const result = await api.request(path, { method: "POST", data: payload,
        idempotencyKey: this.intakePending.key });
      if (this.intakeCurrentScope && !this.intakeCurrentScope()) { this.clearIntakePrivate(); return null; }
      if (generation !== this.loadRequest || this.hidden) { this.intakeDeferred = result; return null; }
      this.intakePending = null;
      return result;
    } catch (error) {
      if (generation !== this.loadRequest || this.hidden) return null;
      if ([401, 403, 404].includes(error.statusCode)) {
        this.clearIntakePrivate();
      }
      if (error.statusCode === 409 && this.data.id) {
        this.intakePending = null;
        await this.load();
      }
      this.setData({ intakeError: error.statusCode === 409 ? "记录已更新，请核对最新内容后再提交" : error.message });
      return null;
    } finally {
      if (generation === this.loadRequest && !this.hidden) this.setData({ intakeBusy: false });
    }
  },
  intakeRevision() {
    const value = this.data.submission;
    return { expected_input_revision: value.input_revision, resolution_id: value.resolution_id };
  },
  async intakeResolve(event) {
    const slot = this.data.intakeView.resolutions.find(value => value.slot_id === event.currentTarget.dataset.slot);
    if (!slot || !slot.selected) return;
    const subject = this.data.intakeSubjects[this.data.intakeSubjectIndex];
    const result = await this.intakePost(`/submissions/${this.data.id}/knowledge-resolutions`, {
      ...this.intakeRevision(), slot_id: slot.slot_id, candidate_id: slot.selected,
      subject_id: slot.subject_id || (subject && subject.id) || null
    });
    if (result) this.applyIntake(result);
  },
  async intakeRetry(event) {
    const action = event.currentTarget.dataset.action;
    if (!["retry", "save-retry", "continue"].includes(action) || !this.data.intakeView.actions.includes(action)) return;
    const result = await this.intakePost(`/submissions/${this.data.id}/${action === "continue" ? "save-retry" : action}`, this.intakeRevision());
    if (result) { this.applyIntake(result); if (this.data.intakeView.busy) this.scheduleIntakePoll(); }
  },
  scheduleIntakePoll() {
    if (this.timer) clearTimeout(this.timer);
    if (!this.hidden) this.timer = setTimeout(() => this.load(), 3500);
  },
  async intakeCancel() {
    if (!this.data.canWrite || this.data.intakeBusy) return;
    const answer = await new Promise(resolve => wx.showModal({ title: "取消未保存内容？",
      content: "已经保存的学习记录会保留。", confirmText: "取消未保存", success: resolve, fail: () => resolve({ confirm: false }) }));
    if (!answer.confirm || this.hidden) return;
    const result = await this.intakePost(`/submissions/${this.data.id}/cancel`, this.intakeRevision());
    if (result) this.applyIntake(result);
  },
  async intakeStartManual() {
    if (!this.data.canWrite || this.data.intakeBusy) return;
    const sub = this.data.submission;
    const global = getApp().globalData, intent = global.manualLearningIntent;
    let text = sub ? sub.input_text || "" : this.data.intakeText;
    if (sub && intent?.targetSubmissionId === sub.id) {
      delete global.manualLearningIntent;
      if (intent.childId !== sub.child_id || typeof intent.scope !== "function" || !intent.scope()) return this.clearIntakePrivate();
      this.intakeCurrentScope = intent.scope;
      text = intent.text;
    }
    this.setData({ intakeManual: true, intakeText: text,
      intakeSupplement: null, intakeError: "" });
    if (sub) await this.loadIntakeSubjects(sub.child_id);
  },
  intakeBack() { if (!this.data.intakeBusy) this.setData({ intakeManual: false, intakeSupplement: null, intakeError: "" }); },
  async intakeSaveManual() {
    const subject = this.data.intakeSubjects[this.data.intakeSubjectIndex], text = this.data.intakeText.trim();
    if (!subject || !text) { this.setData({ intakeError: !subject ? "请选择科目" : "请填写本次学习内容" }); return; }
    const sub = this.data.submission;
    const payload = sub ? { ...this.intakeRevision(), subject_id: subject.id, input_text: text }
      : { child_id: this.data.intakeChild, occurred_at: this.intakeCurrentTime || `${this.data.intakeDate}T12:00:00+08:00`, subject_id: subject.id, input_text: text };
    if (this.data.intakeTextKind === 1 && subject.name === "语文") payload.kind = "hanzi";
    const result = await this.intakePost(sub ? `/submissions/${this.data.id}/manual-learning` : "/submissions/manual-learning", payload);
    if (result) { this.setData({ id: result.id }); this.applyIntake(result); }
  },
  async intakeOpenSupplement(event) {
    if (!this.data.canWrite || this.data.intakeBusy) return;
    const slot = this.data.intakeView.resolutions.find(value => value.slot_id === event.currentTarget.dataset.slot);
    if (!slot) return;
    this.setData({ intakeSupplement: { slot_id: slot.slot_id, kindIndex: 0, name: slot.name || "",
      object: "", sense: "", boundary: "", evidence: (slot.evidence || "").slice(0, 200), independent_from: "", confirmed: false } });
    await this.loadIntakeSubjects(this.data.submission.child_id);
  },
  intakeSupplementField(event) {
    if (this.data.intakeBusy) return;
    const field = event.currentTarget.dataset.field;
    if (!["kindIndex", "name", "object", "sense", "boundary", "evidence", "independent_from", "confirmed"].includes(field)) return;
    let value = event.detail.value;
    if (field === "kindIndex") value = Number(value);
    if (field === "confirmed") value = Array.isArray(value) && value.includes("confirmed");
    this.setData({ [`intakeSupplement.${field}`]: value });
  },
  async intakeSaveSupplement() {
    const form = this.data.intakeSupplement, kind = KINDS[form.kindIndex];
    const subject = this.data.intakeSubjects[this.data.intakeSubjectIndex];
    const valid = form.confirmed && form.name.trim() && form.object.trim() && form.evidence.trim()
      && form.independent_from.trim() && (kind !== "word" || form.sense.trim())
      && (["hanzi", "word"].includes(kind) || form.boundary.trim());
    if (!valid || !subject) { this.setData({ intakeError: !subject ? "请选择科目" : "请补全具体对象、材料依据和区别，并确认家庭私有知识" }); return; }
    const supplement = { kind, name: form.name.trim(), evidence: form.evidence.trim(),
      structured_identity: privateIdentity(kind, form.object, form.sense, form.boundary),
      independent_from: form.independent_from.trim(), confirmed: true };
    const result = await this.intakePost(`/submissions/${this.data.id}/knowledge-resolutions`, {
      ...this.intakeRevision(), slot_id: form.slot_id, subject_id: subject.id, supplement
    });
    if (result) this.applyIntake(result);
  },
  intakeShowCorrection() { this.setData({ intakeCorrectionOpen: !this.data.intakeCorrectionOpen }); },
  intakeSelectCommit(event) { this.setData({ intakeCommitIndex: Number(event.detail.value) }); },
  async intakeSaveCorrection() {
    const note = this.data.intakeCorrectionNote.trim();
    const receipt = this.data.intakeView.receipts[this.data.intakeCommitIndex];
    if (!note || !receipt) { this.setData({ intakeError: "请填写补充说明并选择保存结果" }); return; }
    const result = await this.intakePost(`/submissions/${this.data.id}/corrections`, { note, commit_id: receipt.commit_id });
    if (result) {
      this.setData({ intakeCorrectionOpen: false, intakeCorrectionNote: "" });
      if (Number.isInteger(result.input_revision)) this.applyIntake(result);
      if (wx.showToast) wx.showToast({ title: "说明已追加", icon: "none" });
    }
  }
};

module.exports = { data, methods, intakeView, privateIdentity };
