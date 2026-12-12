/* Versioned textbook context belongs to the current child; no catalog match is implied. */
const api = require("../../utils/api");

const FIELDS = [
  { key: "publisher", label: "出版社 / 版本", placeholder: "其他教材：填写出版社或版本", maxlength: 80 },
  { key: "edition", label: "出版修订 / 课程体系", placeholder: "按教材填写，不确定可留空", maxlength: 80 },
  { key: "starting_grade", label: "英语起始年级", placeholder: "例如：三年级起始（选填）", maxlength: 20 },
  { key: "grade", label: "年级", placeholder: "按本册教材填写", maxlength: 20 },
  { key: "volume", label: "册次", placeholder: "例如：上册、下册（选填）", maxlength: 30 },
  { key: "term", label: "生效范围", placeholder: "例如：本学期（选填）", maxlength: 50 }
];

const data = {
  curriculumOpen: false, curriculumLoading: false, curriculumSaving: false,
  curriculumError: "", curriculumNotice: "", curriculumConflict: false,
  curriculumLoaded: false,
  curriculumRevision: 0, curriculumSubject: null, curriculumFields: [], curriculumLatest: ""
};

function context(page) {
  return { generation: page.curriculumGeneration, childId: page.data.childId,
    familyId: getApp().globalData.familyId };
}

function current(page, scope) {
  return page.data.curriculumOpen && page.curriculumGeneration === scope.generation
    && page.data.childId === scope.childId && getApp().globalData.familyId === scope.familyId;
}

const methods = {
  resetCurriculum() {
    this.curriculumGeneration = (this.curriculumGeneration || 0) + 1;
    this.curriculumRequestKey = "";
    this.setData({ ...data, curriculumFields: [] });
  },
  async openCurriculum(event) {
    if (this.data.loading || !this.data.childId || this.data.curriculumSaving) return;
    const subject = this.data.subjects.find((item) => item.id === event.currentTarget.dataset.id
      && item.kind === "learning" && item.active);
    if (!subject) return;
    this.resetCurriculum();
    const child = this.data.children.find((item) => item.id === this.data.childId);
    const fields = FIELDS.filter((field) => field.key !== "starting_grade" || subject.name === "英语")
      .map((field) => ({ ...field, value: field.key === "grade" ? (child && child.grade) || "" : "" }));
    this.setData({ curriculumOpen: true, curriculumLoading: true,
      curriculumSubject: { id: subject.id, name: subject.name }, curriculumFields: fields });
    await this.readCurriculum(false);
  },
  closeCurriculum() {
    if (!this.data.curriculumSaving) this.resetCurriculum();
  },
  async readCurriculum(preserveDraft) {
    if (!this.data.curriculumOpen || this.data.curriculumSaving) return;
    const scope = context(this);
    this.setData({ curriculumLoading: true, curriculumError: "" });
    try {
      const result = await api.request(`/children/${scope.childId}/curriculum-preferences`);
      if (!current(this, scope)) return;
      const saved = result.items.find((item) => item.subject_id === this.data.curriculumSubject.id);
      const fields = preserveDraft ? this.data.curriculumFields : this.data.curriculumFields.map((field) => ({
        ...field, value: saved ? saved[field.key] || "" : field.value
      }));
      this.curriculumRequestKey = api.newIdempotencyKey("curriculum");
      this.setData({ curriculumLoading: false, curriculumLoaded: true, curriculumRevision: result.revision,
        curriculumFields: fields, curriculumConflict: false,
        curriculumLatest: preserveDraft ? (saved ? FIELDS.map((field) => saved[field.key]).filter(Boolean).join(" · ") : "未配置") : "",
        curriculumNotice: preserveDraft ? "已读取最新配置，刚才填写的内容仍保留。核对后可以再保存。" : "" });
    } catch (error) {
      if (!current(this, scope)) return;
      this.setData({ curriculumLoading: false, curriculumError: error.message || "教材配置暂时读不到，请重试。" });
    }
  },
  reloadCurriculum() {
    if (this.data.curriculumLoading || this.data.curriculumSaving) return;
    return this.readCurriculum(true);
  },
  setCurriculumField(event) {
    if (!this.data.canWrite || !this.data.curriculumLoaded || this.data.curriculumSaving || this.data.curriculumLoading) return;
    const key = event.currentTarget.dataset.key;
    if (!FIELDS.some((field) => field.key === key)) return;
    this.curriculumRequestKey = api.newIdempotencyKey("curriculum");
    this.setData({ curriculumFields: this.data.curriculumFields.map((field) => field.key === key
      ? { ...field, value: event.detail.value } : field), curriculumError: "" });
  },
  async saveCurriculum() {
    const member = getApp().globalData.currentMember;
    if (!this.data.canWrite || (member && member.role === "viewer") || !this.data.curriculumOpen
      || this.data.curriculumLoading || this.data.curriculumSaving || this.data.curriculumConflict
      || !this.curriculumRequestKey) return;
    const scope = context(this);
    const payload = { subject_id: this.data.curriculumSubject.id,
      expected_revision: this.data.curriculumRevision };
    for (const field of this.data.curriculumFields) payload[field.key] = field.value.trim() || null;
    this.setData({ curriculumSaving: true, curriculumError: "" });
    try {
      await api.request(`/children/${scope.childId}/curriculum-preferences`, {
        method: "PUT", data: payload, idempotencyKey: this.curriculumRequestKey
      });
      if (!current(this, scope)) return;
      this.resetCurriculum();
      wx.showToast({ title: "教材已保存", icon: "success" });
    } catch (error) {
      if (!current(this, scope)) return;
      this.setData({ curriculumSaving: false, curriculumConflict: error.statusCode === 409,
        curriculumError: error.message || "暂时没能保存，填写内容仍在，可以重试。" });
    }
  }
};

module.exports = { data, methods };
