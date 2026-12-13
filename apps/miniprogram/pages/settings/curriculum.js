/* Server-owned textbook choices; saved facts and this sheet's draft stay separate. */
const api = require("../../utils/api");
const { watchMidnight } = require("../../utils/schedule-date");

const sheet = {
  curriculumOpen: false, curriculumLoading: false, curriculumSaving: false,
  curriculumError: "", curriculumNotice: "", curriculumConflict: false,
  curriculumLoaded: false, curriculumRevision: 0, curriculumSubject: null,
  curriculumOptions: [], curriculumSelected: -1, curriculumDraftLabel: "",
  curriculumCatalogRevision: "", curriculumCatalogReady: false, curriculumStatus: "",
  curriculumSaved: "", curriculumLegacy: false
};
const data = { ...sheet, curriculumAcademic: null, curriculumAcademicText: "", curriculumSummaryError: "" };
const savedLabel = item => item ? [item.publisher, item.edition, item.starting_grade].filter(Boolean).join(" · ") : "";
const academicLabel = item => item ? `${item.school_year}—${item.school_year + 1}学年 · ${item.term}` : "";
function context(page) {
  return { generation: page.curriculumGeneration, childId: page.data.childId,
    familyId: getApp().globalData.familyId, memberId: getApp().globalData.currentMember?.id };
}
function current(page, scope) {
  return page.data.curriculumOpen && page.curriculumGeneration === scope.generation
    && page.data.childId === scope.childId && getApp().globalData.familyId === scope.familyId
    && getApp().globalData.currentMember?.id === scope.memberId;
}

const methods = {
  resetCurriculum() {
    this.curriculumGeneration = (this.curriculumGeneration || 0) + 1;
    this.curriculumRequestKey = "";
    this.curriculumScope = null;
    this.setData({ ...sheet });
    this.syncSettingsOverlay?.();
  },
  watchCurriculumDay() {
    this.stopCurriculumDay?.();
    this.stopCurriculumDay = watchMidnight(() => this.loadCurriculumSummary());
  },
  applyCurriculum(result, remember = true) {
    if (!Array.isArray(result.items) || result.items.length > 20 || !Number.isInteger(result.revision)) {
      throw new Error("教材配置暂时读不到，请重试。");
    }
    if (remember) {
      this.curriculumSummaryGeneration = (this.curriculumSummaryGeneration || 0) + 1;
      this.curriculumSnapshot = { ...context(this), result };
    }
    const academic = result.academic_context || null;
    const summary = id => {
      const saved = result.items.find(item => item.subject_id === id);
      const effective = (result.effective_items || []).find(item => item.subject_id === id);
      const term = academic ? academic.term : "";
      const volume = effective?.status === "grade_pending" ? "年级待确认"
        : saved ? (effective?.volume || "当前册待核对") : "";
      return [savedLabel(saved) || "未设置教材", term, volume].filter(Boolean).join(" · ");
    };
    this.setData({ curriculumAcademic: academic, curriculumAcademicText: academicLabel(academic),
      curriculumSummaryError: "",
      baseLearning: this.data.baseLearning.map(item => ({ ...item,
        curriculumSummary: item.selected ? summary(item.subject?.id) : "未加入" })),
      addedLearning: this.data.addedLearning.map(item => ({ ...item, curriculumSummary: summary(item.id) })) });
  },
  async loadCurriculumSummary() {
    const { childId } = this.data, family = getApp().globalData.familyId, generation = this.loadGeneration;
    const memberId = getApp().globalData.currentMember?.id;
    const read = this.curriculumSummaryGeneration = (this.curriculumSummaryGeneration || 0) + 1;
    const valid = () => childId === this.data.childId && family === getApp().globalData.familyId
      && generation === this.loadGeneration && read === this.curriculumSummaryGeneration
      && memberId === getApp().globalData.currentMember?.id;
    if (!childId) return;
    const cached = this.cachedCurriculum();
    if (cached) this.applyCurriculum(cached, false);
    else this.setData({ curriculumAcademic: null, curriculumAcademicText: "" });
    try {
      const result = await api.request(`/children/${childId}/curriculum-preferences`);
      if (!valid()) return;
      this.applyCurriculum(result);
    } catch (error) {
      if (valid()) {
        this.setData({ curriculumSummaryError: error.message || "教材配置暂时读不到，请重试。" });
      }
    }
  },
  cachedCurriculum() {
    const cache = this.curriculumSnapshot, scope = context(this);
    return cache && cache.childId === scope.childId && cache.familyId === scope.familyId
      && cache.memberId === scope.memberId ? cache.result : null;
  },
  async openCurriculum(event) {
    if (this.data.loading || !this.data.childId || this.data.curriculumSaving || this.data.showSubjectManager) return;
    const subject = this.data.subjects.find(item => item.id === event.currentTarget.dataset.id
      && item.kind === "learning" && item.active);
    if (!subject) return;
    this.resetCurriculum();
    this.setData({ curriculumOpen: true, curriculumSubject: { id: subject.id, name: subject.name } });
    this.curriculumScope = context(this);
    const cached = this.cachedCurriculum(), saved = cached?.items.find(item => item.subject_id === subject.id);
    if (!cached) this.setData({ curriculumAcademic: null, curriculumAcademicText: "" });
    if (saved) this.setData({ curriculumSaved: [savedLabel(saved), saved.grade, saved.volume, saved.term].filter(Boolean).join(" · "), curriculumLegacy: true });
    this.syncSettingsOverlay?.();
    await this.readCurriculum(false);
  },
  closeCurriculum() {
    if (this.data.curriculumSaving) return;
    const id = this.data.curriculumSubject?.id;
    this.resetCurriculum();
    if (id && wx.pageScrollTo) wx.pageScrollTo({ selector: `#curriculum-entry-${id}`, duration: 0 });
  },
  async readCurriculum(preserveDraft) {
    if (!this.data.curriculumOpen || this.data.curriculumSaving) return;
    const scope = this.curriculumScope, subject = this.data.curriculumSubject;
    if (!scope || !current(this, scope)) return;
    const chosen = preserveDraft ? this.data.curriculumOptions[this.data.curriculumSelected]?.option_id : "";
    this.setData({ curriculumLoading: true, curriculumCatalogReady: false, curriculumError: "" });
    let catalog, sourceError;
    try {
      catalog = await api.request(`/children/${scope.childId}/curriculum-options?subject_id=${encodeURIComponent(subject.id)}`);
      if (!Array.isArray(catalog.items) || catalog.items.length > 100 || !["ok", "unsupported", "grade_pending"].includes(catalog.status)) {
        throw new Error("教材目录暂时不可用，请重试。");
      }
    } catch (error) { sourceError = error; catalog = null; }
    if (!current(this, scope)) return;
    try {
      // Catalogue completion warms server evidence before its effective-volume projection.
      const result = await api.request(`/children/${scope.childId}/curriculum-preferences`);
      if (!current(this, scope)) return;
      this.applyCurriculum(result);
      const saved = result.items.find(item => item.subject_id === subject.id);
      const options = catalog ? catalog.items : (preserveDraft ? this.data.curriculumOptions : []);
      const matched = options.filter(item => item.edition_name === saved?.publisher
        && (item.explicit_revision || null) === (saved?.edition || null)
        && (item.starting_grade || null) === (saved?.starting_grade || null));
      const selected = options.findIndex(item => item.option_id === (chosen || (matched.length === 1 ? matched[0].option_id : "")));
      this.curriculumRequestKey = api.newIdempotencyKey("curriculum");
      this.setData({ curriculumLoading: false, curriculumLoaded: true, curriculumRevision: result.revision,
        curriculumOptions: options, curriculumSelected: selected,
        curriculumDraftLabel: selected >= 0 ? options[selected].label : (preserveDraft ? this.data.curriculumDraftLabel : ""),
        curriculumCatalogRevision: catalog?.source_revision || "", curriculumCatalogReady: Boolean(catalog?.status === "ok" && catalog.source_revision),
        curriculumStatus: catalog?.status || "error", curriculumSaved: [savedLabel(saved), saved?.grade, saved?.volume, saved?.term].filter(Boolean).join(" · "),
        curriculumLegacy: Boolean(savedLabel(saved) && matched.length !== 1),
        curriculumConflict: false, curriculumError: sourceError ? sourceError.message || "教材目录暂时不可用，请重试。" : "",
        curriculumNotice: preserveDraft ? (chosen && selected < 0 ? "原选择已失效，请重新选择。" : "已更新配置，请核对后保存。") : "" });
    } catch (error) {
      if (!current(this, scope)) return;
      this.setData({ curriculumLoading: false, curriculumLoaded: false,
        curriculumError: error.message || "教材配置暂时读不到，请重试。" });
    }
  },
  reloadCurriculum() {
    if (!this.data.curriculumLoading && !this.data.curriculumSaving) return this.readCurriculum(true);
  },
  chooseCurriculum(event) {
    if (!this.data.canWrite || !this.data.curriculumLoaded || !this.data.curriculumCatalogReady
      || !this.curriculumScope || !current(this, this.curriculumScope)
      || this.data.curriculumSaving || this.data.curriculumLoading || this.data.curriculumConflict) return;
    const index = Number(event.detail.value), option = this.data.curriculumOptions[index];
    if (!Number.isInteger(index) || !option) return;
    this.curriculumRequestKey = api.newIdempotencyKey("curriculum");
    this.setData({ curriculumSelected: index, curriculumDraftLabel: option.label, curriculumError: "" });
  },
  async saveCurriculum() {
    const member = getApp().globalData.currentMember, selected = this.data.curriculumOptions[this.data.curriculumSelected];
    if (!this.data.canWrite || member?.role === "viewer" || !this.data.curriculumOpen || !this.data.curriculumLoaded
      || !this.data.curriculumCatalogReady || this.data.curriculumLoading || this.data.curriculumSaving
      || this.data.curriculumConflict || !selected || !this.curriculumRequestKey) return;
    const scope = this.curriculumScope;
    if (!scope || !current(this, scope)) return;
    this.setData({ curriculumSaving: true, curriculumError: "" });
    try {
      const result = await api.request(`/children/${scope.childId}/curriculum-preferences`, {
        method: "PUT", data: { subject_id: this.data.curriculumSubject.id, expected_revision: this.data.curriculumRevision,
          catalog_option_id: selected.option_id, catalog_revision: this.data.curriculumCatalogRevision },
        idempotencyKey: this.curriculumRequestKey
      });
      if (!current(this, scope)) return;
      this.applyCurriculum(result);
      this.resetCurriculum();
      wx.showToast({ title: "教材已保存", icon: "success" });
    } catch (error) {
      if (!current(this, scope)) return;
      this.setData({ curriculumSaving: false, curriculumConflict: error.statusCode === 409,
        curriculumError: error.message || "暂时没能保存，你的选择仍在，可以重试。" });
    }
  }
};
module.exports = { data, methods };
