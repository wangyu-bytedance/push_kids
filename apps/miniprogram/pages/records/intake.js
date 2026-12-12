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
  if (data.batchBook.trim()) command.curriculum_context = { edition: data.batchBook.trim() };
  return command;
}

const blank = { autoEnabled: false, manualEnabled: false, resultTitle: "", submittedId: "", batchBook: "", bookOpen: false, anotherEvent: false };
const methods = {
  clearIntake() { this.setData(blank); },
  async loadIntake(generation) {
    if (!this.data.childId || !this.data.canWrite) return this.clearIntake();
    const scope = photoContext();
    const child = this.data.childId;
    const current = () => generation === this.loadId && !this.hidden && child === this.data.childId && scope();
    let cap;
    try { cap = await api.request(`/children/${child}/learning-intake`); }
    catch (error) {
      if (current() && [401, 403].includes(error.statusCode)) this.clearIntake();
      return;
    }
    if (!current()) return;
    this.setData({ autoEnabled: cap?.automatic_intake_enabled === true, manualEnabled: cap?.manual_learning === true });
    const id = this.data.submittedId || cap?.latest_submission_id;
    if (!id || id === this.dismissedResult) return;
    try {
      const view = await api.request(`/submissions/${id}`);
      if (current() && view?.child_id === child && view.id === id && id !== this.dismissedResult) {
        this.setData({ submittedId: id, resultTitle: resultTitle(view) });
      }
    } catch (error) {
      if (current() && [401, 403, 404].includes(error.statusCode)) this.clearIntake();
    }
  },
  manualEntry() {
    const { canWrite, saving, manualEnabled, childId, date } = this.data;
    if (canWrite && manualEnabled && !saving && childId) wx.navigateTo({ url: `/pages/record-detail/index?manual=1&child=${childId}&date=${date}` });
  },
  newLearning() {
    if (this.data.saving) return;
    this.dismissedResult = this.data.submittedId;
    this.setData({ submittedId: "", resultTitle: "", anotherEvent: false });
  },
  toggleBook() { if (!this.data.saving) this.setData({ bookOpen: !this.data.bookOpen }); },
  changeEvent(event) {
    if (!this.data.saving) this.setData({ anotherEvent: !!event.detail.value, submissionKey: api.newIdempotencyKey("record-entry") });
  }
};

module.exports = { methods, blank, authorization, resultTitle };
