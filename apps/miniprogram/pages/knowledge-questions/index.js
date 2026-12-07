const { withThemePage } = require("../../presentation/theme/adapters");
const api = require("../../utils/api");
const { scope, isCurrent, isForbidden } = require("../../utils/review-materials");

const PAGE_SIZE = 10;
const WINDOW_SIZE = 40;
const POLL_LIMIT = 10;
const pending = (status) => status === "queued" || status === "running";
const statusText = (status, count) => ({ queued: "正在准备建议题", running: "正在准备建议题",
  failed: count ? "有些建议题未能生成" : "这次没能生成建议题", needs_confirmation: "待补充" })[status] || (count ? "" : "暂无建议题");

function canWrite() {
  const { currentMember, useCloud } = getApp().globalData;
  return currentMember ? ["manager", "editor"].includes(currentMember.role) : !useCloud;
}

Page(withThemePage({
  data: { name: "", subjectName: "", status: "", statusText: "", nextCursor: "", offset: 0,
    questions: [], retryId: "", readOnly: false, loading: true, loadingMore: false, retrying: false,
    error: "", errorKind: "", pollStopped: false },
  onLoad(options) {
    this.boundScope = scope();
    const { materialId, knowledgeId } = options || {};
    if (materialId && !knowledgeId) this.path = `/review-materials/${encodeURIComponent(materialId)}/questions`;
    if (knowledgeId && !materialId) this.path = `/knowledge/${encodeURIComponent(knowledgeId)}/review-materials/questions`;
  },
  onShow() {
    this.visible = true;
    this.pollCount = 0;
    this.setData({ readOnly: !canWrite() });
    if (!this.path || !isCurrent(this.boundScope)) return this.unavailable();
    return this.readQuestions();
  },
  stopPoll() {
    if (this.pollTimer) clearTimeout(this.pollTimer);
    this.pollTimer = null;
  },
  onHide() {
    this.visible = false;
    this.stopPoll();
    this.sequence = (this.sequence || 0) + 1;
    this.setData({ questions: [], nextCursor: "", retryId: "", loading: false, loadingMore: false, retrying: false });
  },
  onUnload() { this.onHide(); },
  onFamilyScopeChanged() { if (!isCurrent(this.boundScope)) this.unavailable(); },
  unavailable() {
    this.onHide();
    this.setData({ questions: [], name: "", subjectName: "", status: "", statusText: "", nextCursor: "",
      retryId: "", offset: 0, errorKind: "unavailable", error: "暂时无法查看建议题", pollStopped: false });
  },
  isActive(sequence) { return this.visible && this.sequence === sequence && isCurrent(this.boundScope); },
  async onPullDownRefresh() {
    await this.refreshQuestions();
    if (wx.stopPullDownRefresh) wx.stopPullDownRefresh();
  },
  refreshQuestions() {
    if (this.data.retrying || this.data.loading || this.data.loadingMore) return;
    this.pollCount = 0;
    return this.readQuestions();
  },
  loadMore() {
    if (!this.data.nextCursor || this.data.loadingMore || this.data.loading || this.data.retrying) return;
    return this.readQuestions(this.data.nextCursor);
  },
  async readQuestions(cursor, silent = false) {
    if (!this.visible || !this.path || !isCurrent(this.boundScope)) return this.unavailable();
    const run = this.sequence = (this.sequence || 0) + 1;
    this.stopPoll();
    const mark = cursor ? { loadingMore: true } : { loading: !silent };
    this.setData({ ...mark, error: "", errorKind: "" });
    try {
      const query = `?limit=${PAGE_SIZE}${cursor ? `&cursor=${encodeURIComponent(cursor)}` : ""}`;
      const response = await api.request(this.path + query);
      if (!this.isActive(run)) return;
      this.applyQuestions(response, cursor);
      if (pending(response.status) && !cursor && this.pollCount < POLL_LIMIT) {
        this.pollTimer = setTimeout(() => {
          this.pollTimer = null;
          if (!this.isActive(run)) return;
          this.pollCount += 1;
          this.readQuestions(undefined, true);
        }, 3000);
      }
    } catch (error) {
      if (!this.isActive(run)) return;
      if (isForbidden(error)) return this.unavailable();
      // A version conflict may invalidate titles, answers and the cursor together.
      this.setData({ loading: false, loadingMore: false, pollStopped: true,
        ...(error.statusCode === 409 ? { questions: [], nextCursor: "", retryId: "", offset: 0 } : {}),
        errorKind: cursor && error.statusCode !== 409 ? "more" : "read", error: cursor ? "未能加载更多题目" : "建议题读取失败" });
    }
  },
  applyQuestions(response, cursor) {
    const previous = this.data.questions;
    const open = new Set(previous.filter((row) => row.expanded).map((row) => row.id));
    const existing = new Set(cursor ? previous.map((row) => row.id) : []);
    const incoming = [];
    for (const { id, exam_point_label, prompt, answer, explanation } of response.questions.slice(0, PAGE_SIZE)) {
      if (existing.has(id)) continue;
      existing.add(id);
      incoming.push({ id, topic: exam_point_label, prompt, answer, explanation, expanded: open.has(id) });
    }
    const replace = cursor && previous.length + incoming.length > WINDOW_SIZE;
    const questions = cursor && !replace ? previous.concat(incoming) : incoming;
    const offset = cursor ? this.data.offset + (replace ? previous.length : 0) : 0;
    this.setData({ questions, offset, name: response.name, subjectName: response.subject_name,
      status: response.status, statusText: statusText(response.status, questions.length),
      readOnly: response.read_only === true || !canWrite(),
      retryId: response.retry_material_id || "", nextCursor: response.next_cursor === cursor ? "" : response.next_cursor || "",
      loading: false, loadingMore: false, pollStopped: pending(response.status) && (!!cursor || this.pollCount >= POLL_LIMIT) });
    if (replace && wx.pageScrollTo) wx.pageScrollTo({ selector: "#suggested-questions", duration: 0 });
  },
  async retryQuestions() {
    const { retryId, retrying, loading, loadingMore, readOnly } = this.data;
    if (!this.visible || readOnly || !canWrite() || !retryId || retrying || loading || loadingMore || !isCurrent(this.boundScope)) return;
    const run = this.sequence = (this.sequence || 0) + 1;
    this.stopPoll();
    this.setData({ retrying: true, error: "", errorKind: "" });
    try {
      await api.request(`/review-materials/${encodeURIComponent(retryId)}/retry`, { method: "POST" });
      if (!this.isActive(run)) return;
      this.pollCount = 0;
      this.setData({ retrying: false });
      await this.readQuestions();
    } catch (error) {
      if (!this.isActive(run)) return;
      if (isForbidden(error)) return this.unavailable();
      if (error.statusCode === 409) {
        this.setData({ retrying: false });
        await this.readQuestions();
        return;
      }
      this.setData({ retrying: false, errorKind: "retry", error: "未能重新准备建议题，请重试。" });
    }
  },
  toggleAnswer(event) {
    if (!isCurrent(this.boundScope)) return this.unavailable();
    const index = this.data.questions.findIndex((row) => row.id === event.currentTarget.dataset.id);
    if (index < 0) return;
    this.setData({ [`questions[${index}].expanded`]: !this.data.questions[index].expanded });
  },
  back() { wx.navigateBack({ delta: 1 }); }
}));
