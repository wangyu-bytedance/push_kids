const api = require("../../utils/api");
const { photoContext } = require("../learning-photo-crop/selection");

function resultTitle(view) {
  if (!view?.input_revision) return "已提交，整理后需确认";
  const saved = view.saved_count && view.commit_receipts?.some(r => r.commit_id);
  if (saved && view.save_state === "saved") return `已保存 · 新增 ${view.new_count} 个知识点，补充 ${view.reused_count} 个已有知识点`;
  if (view.save_state === "save_failed") return "尚未保存，可重试保存";
  const left = [view.unresolved_count && `${view.unresolved_count} 项待补充`, view.remaining_count && `${view.remaining_count} 项待继续处理`].filter(Boolean).join("，");
  if (left) return (saved ? `已保存 ${view.saved_count} 项，` : "") + left;
  if (view.save_state === "failed") return "识别失败，可重试或手动录入";
  if (view.save_state === "cancelled") return "已取消";
  return { uploading: "照片待传完", analyzing: "正在识别内容", resolving: "正在匹配知识点", saving: "正在保存结果" }[view.processing_phase]
    || (view.save_state === "processing" ? "正在识别内容" : "请查看保存结果");
}

function authorization(data) {
  if (!data.autoEnabled) return {};
  const command = { save_mode: "auto", save_intent: true, input_revision: 1, intake_mode: "learning" };
  if (data.photos.length) command.expected_media_count = data.photos.length;
  if (data.anotherEvent) command.record_another_event = true;
  return command;
}

const blank = { educationId:"", progressEnabled:false, autoEnabled: false, resultTitle: "", submittedId: "", anotherEvent: false, submitError: "" };
const methods = {
  clearIntake() { this.learningBatch = null; this.setData(blank); },
  async loadIntake(generation) {
    if (!this.data.childId) return this.clearIntake();
    const viewer = !this.data.canWrite;
    if (viewer) this.clearIntake();
    const {familyId,localActorId,currentMember} = getApp().globalData;
    const scope = viewer ? ()=>{
      const g = getApp().globalData;
      return g.familyId===familyId && g.localActorId===localActorId && g.selectedChildId===child &&
        g.currentMember?.id===currentMember?.id && g.currentMember?.role==="viewer";
    } : photoContext();
    const child = this.data.childId;
    const current = () => generation === this.loadId && !this.hidden && child === this.data.childId && scope();
    let cap;
    try { cap = await api.request(`/children/${child}/learning-intake`); }
    catch (error) {
      if (current() && [401, 403].includes(error.statusCode)) this.clearIntake();
      return;
    }
    if (!current()) return;
    this.setData({ autoEnabled: !viewer && cap?.automatic_intake_enabled === true });
    const id = this.learningBatch?.sent ? this.learningBatch.id : this.data.submittedId || cap?.latest_submission_id;
    this.setData({ educationId:"", progressEnabled:false });
    if (api.education) {
      try {
        const flags = await api.education(child, "/capabilities");
        if (!current()) return;
        this.setData({ progressEnabled:flags.progress === true });
        if (id && id !== this.dismissedResult && flags.learning && flags.contract_revision === "EDU-CONTRACTS-03") {
          const batch = await api.education(child, "/batches/" + encodeURIComponent(id));
          if (!current()) return;
          if (batch.batch_id === id && batch.intake_kind === "learning" && id !== this.dismissedResult) {
            this.setData({ educationId:id, submittedId:id, resultTitle:"核对学习内容" });
            return;
          }
        }
      } catch (error) {
        if (!current()) return;
        if ([401,403].includes(error.statusCode)) return this.clearIntake();
      }
    }
    if (viewer || !id || id === this.dismissedResult) return;
    try {
      const view = await api.request(`/submissions/${id}`);
      if (current() && view?.child_id === child && view.id === id && id !== this.dismissedResult) {
        this.setData({ submittedId: id, resultTitle: resultTitle(view) });
      }
    } catch (error) {
      if (current() && [401, 403, 404].includes(error.statusCode)) this.clearIntake();
    }
  },
  openResult(event) {
    const { childId, educationId, submittedId, progressEnabled, saving } = this.data;
    if (saving || this.hidden || childId !== getApp().globalData.selectedChildId) return;
    const progress = progressEnabled && event?.currentTarget.dataset.progress;
    if (!progress && (!educationId || submittedId !== educationId)) return this.openSubmitted();
    wx.navigateTo({url:"/pages/submission/confirm?child=" + encodeURIComponent(childId) +
      (progress ? "&education=progress" : "&education=learning&id=" + encodeURIComponent(educationId))});
  },
  async manualEntry() {
    const { canWrite, saving, childId, submitError, submittedId, text } = this.data;
    if (!canWrite || saving || this.manualRecovering || !childId || (!submitError && !submittedId)) return;
    if (submittedId && !submitError) return this.openResult();
    const scope = photoContext(), batch = this.learningBatch;
    if (batch?.sent) {
      this.manualRecovering = true;
      try {
        const original = await this.save({ recover: true });
        if (!original?.id || this.photoPageDisposed || !scope() || childId !== this.data.childId) return;
        if (original.saved_count || ["confirmed", "cancelled"].includes(original.state)) return this.openSubmitted();
        getApp().globalData.manualLearningIntent = { childId, scope, text, targetSubmissionId: original.id };
        wx.navigateTo({ url: `/pages/submission/confirm?id=${encodeURIComponent(original.id)}&manual=1` });
      } finally { this.manualRecovering = false; }
      return;
    }
    getApp().globalData.manualLearningIntent = { childId, scope, text, occurredAt: batch?.occurredAt || new Date().toISOString() };
    wx.navigateTo({ url: `/pages/record-detail/index?manual=1&child=${encodeURIComponent(childId)}&current=1` });
  },
  newLearning() {
    if (this.data.saving) return;
    this.dismissedResult = this.data.submittedId;
    this.setData({ submittedId: "", resultTitle: "", anotherEvent: false });
  },
  changeEvent(event) {
    if (!this.data.saving) this.setData({ anotherEvent: !!event.detail.value, submissionKey: api.newIdempotencyKey("record-entry") });
  }
};

module.exports = { methods, blank, authorization, resultTitle };
