const api = require("../../utils/api");
const { scope, isCurrent, openQuestions, isForbidden } = require("../../utils/review-materials");

const EDIT_FIELDS = { rules: [["text", 300]], exam_points: [["label", 100], ["rule", 300], ["example", 300]] };

function materialView(row) {
  if (!row) return null;
  const { id, name, knowledge_id, status, rules, exam_points, edit_version } = row;
  return { id, name, knowledge_id, status, rules, edit_version,
    exam_points: exam_points.map(({ id: pointId, label }) => ({ id: pointId, label })) };
}

function linkDraftPoint(point, index) {
  return { ...point, reviewMaterialIndex: index };
}

function unlinkDraftPoint(point) {
  return { ...point, reviewMaterialIndex: null, reviewMaterial: null };
}

function attachDraft(page, items) {
  const proposal = page.data.proposal;
  if (!page.data.editing || page.data.manual || !proposal) return;
  const byIndex = new Map(items.filter((item) => Number.isInteger(item.knowledge_index)).map((item) => [item.knowledge_index, item]));
  const byReview = new Map(items.filter((item) => item.review_key || item.review_id)
    .map((item) => [item.review_key || item.review_id, item]));
  page.setData({
    "proposal.knowledge_points": proposal.knowledge_points.map((point) => ({
      ...point, reviewMaterial: materialView(byIndex.get(point.reviewMaterialIndex))
    })),
    "proposal.todo_matches": proposal.todo_matches.map((match) => ({
      ...match, reviewMaterial: materialView(byReview.get(match.review_id || `knowledge:${match.knowledge_id}`))
    }))
  });
}

function attachConfirmed(view, items) {
  if (!view || view.isActivity) return view;
  const byKnowledge = new Map(items.filter((item) => item.knowledge_id && !item.review_id).map((item) => [item.knowledge_id, item]));
  const byReview = new Map(items.filter((item) => item.review_id).map((item) => [item.review_id, item]));
  const extraReviews = new Map(items.filter((item) => item.review_id && item.knowledge_id).map((item) => [item.review_id, item]));
  const curriculumReviews = view.curriculumReviews.filter((row) => row.curriculum).map((row) => {
    const linked = byReview.get(row.reviewId);
    if (!linked) return row;
    extraReviews.delete(row.reviewId);
    return { ...row, reviewMaterial: materialView(linked) };
  });
  for (const row of extraReviews.values()) {
    curriculumReviews.push({ key: row.id, reviewId: row.review_id, name: row.name, subjectName: row.subject_name,
      reviewMaterial: materialView(row) });
  }
  return { ...view, knowledge: view.knowledge.map((row) => ({ ...row, reviewMaterial: materialView(byKnowledge.get(row.id)) || {
    knowledge_id: row.id,
    rules: (row.historicalMaterial?.rules || []).map((text, index) => ({ id: index, text })),
    exam_points: (row.historicalMaterial?.exam_points || []).map((label, index) => ({ id: index, label }))
  } })), curriculumReviews, hasCurriculumReviews: curriculumReviews.length > 0 };
}

function linkedMaterial(page, id) {
  const attached = [...(page.data.proposal?.knowledge_points || []), ...(page.data.proposal?.todo_matches || [])]
    .find((row) => row.reviewMaterial?.id === id);
  const material = attached && page.reviewMaterials?.find((row) => row.id === id);
  return material ? { ...material, name: attached.name || attached.knowledge_name || material.name } : undefined;
}

const data = { readOnlyMaterials: [], materialError: "", materialLoading: false, materialEditor: null };
const methods = {
  async loadReviewMaterials() {
    const submission = this.data.submission;
    if (submission?.review_materials_enabled !== true || this.data.manual
        || !["pending_confirmation", "confirmed"].includes(submission.state)) {
      if (this.materialScope) this.clearReviewMaterials();
      return;
    }
    if (!this.materialPageScope) this.materialPageScope = scope();
    if (!isCurrent(this.materialPageScope)) return this.clearReviewMaterials();
    const bound = this.materialScope = this.materialPageScope;
    const generation = this.loadRequest;
    const request = this.materialRequest = (this.materialRequest || 0) + 1;
    const current = () => !this.hidden && generation === this.loadRequest && request === this.materialRequest && isCurrent(bound);
    this.setData({ materialError: "", materialLoading: !this.reviewMaterials?.length });
    try {
      const payload = await api.request(`/submissions/${encodeURIComponent(submission.id)}/review-materials`);
      if (!current()) return;
      const items = payload.items || [];
      this.materialsLoaded = true;
      this.reviewMaterials = items;
      this.setData({ readOnlyMaterials: !this.data.editing && submission.state === "pending_confirmation"
        ? items.map(materialView) : [] });
      attachDraft(this, items);
      if (submission.state === "confirmed" && this.data.detailView) {
        this.setData({ detailView: attachConfirmed(this.data.detailView, items) });
      }
    } catch (error) {
      if (!current()) return;
      if (isForbidden(error)) this.clearReviewMaterials();
      this.setData({ materialError: isForbidden(error) ? "暂时无法查看要点和考点" : "要点与考点读取失败", materialLoading: false });
    } finally {
      if (current()) this.setData({ materialLoading: false });
    }
  },
  clearReviewMaterials() {
    this.materialsLoaded = false;
    this.materialRequest = (this.materialRequest || 0) + 1;
    this.materialScope = null;
    this.reviewMaterials = [];
    this.setData({ readOnlyMaterials: [], materialEditor: null, materialLoading: false });
    attachDraft(this, []);
    if (this.data.detailView && this.data.detail) {
      // A stale view cannot retain a child’s question links across a scope change.
      const view = this.data.detailView;
      const knowledge = view.knowledge.map(({ reviewMaterial: _material, historicalMaterial: _history, ...row }) => row);
      const curriculumReviews = view.curriculumReviews.filter((row) => row.curriculum)
        .map(({ reviewMaterial: _material, ...row }) => row);
      this.setData({ detailView: { ...view, knowledge, curriculumReviews, hasCurriculumReviews: !!curriculumReviews.length } });
    }
  },
  onFamilyScopeChanged() {
    if (this.materialScope && !isCurrent(this.materialScope)) this.clearReviewMaterials();
  },
  pauseReviewMaterials() {
    if (this.data.materialEditor?.saving) {
      this.setData({ "materialEditor.saving": false, "materialEditor.needsReload": true,
        "materialEditor.error": "请关闭后重新读取要点与考点，核对保存结果。" });
    }
  },
  resumeReviewMaterials() {
    if (this.materialScope && !isCurrent(this.materialScope)) this.clearReviewMaterials();
    if (this.data.editing && this.data.submission?.review_materials_enabled === true && !this.data.materialEditor) {
      return this.loadReviewMaterials();
    }
  },
  reattachLatestReviewMaterials() {
    if (this.reviewMaterials && isCurrent(this.materialScope) && !this.data.materialError) attachDraft(this, this.reviewMaterials);
  },
  openMaterialQuestions(event) {
    if (!isCurrent(this.materialScope) || this.data.saving || this.data.materialEditor) return;
    const { materialId, knowledgeId } = event.currentTarget.dataset;
    if (this.data.submission?.state === "confirmed") {
      if (this.reviewMaterials?.some((item) => item.knowledge_id === knowledgeId)
          || this.data.detailView?.knowledge.some((item) => item.id === knowledgeId)) {
        openQuestions("knowledgeId", knowledgeId);
      }
    } else if (linkedMaterial(this, materialId) || (!this.data.editing && this.data.readOnlyMaterials.some((item) => item.id === materialId))) {
      openQuestions("materialId", materialId);
    }
  },
  openMaterialEditor(event) {
    if (!this.data.editing || this.data.saving || this.data.materialEditor || !isCurrent(this.materialScope)) return;
    const { id, group } = event.currentTarget.dataset;
    const row = linkedMaterial(this, id);
    if (!row || !EDIT_FIELDS[group]) return;
    this.setData({ materialEditor: { id, name: row.name, group, revision: row.revision,
      rules: row.rules.map((rule) => ({ ...rule })),
      exam_points: row.exam_points.map((point) => ({ ...point, rule_ids: [...point.rule_ids] })),
      saving: false, error: "", invalidId: "" } });
  },
  editMaterialText(event) {
    const editor = this.data.materialEditor;
    if (!editor || editor.saving) return;
    const { group, index, field } = event.currentTarget.dataset;
    const limit = group === editor.group && EDIT_FIELDS[group].find(([key]) => key === field)?.[1];
    if (!limit || !editor[group][index]) return;
    this.setData({ [`materialEditor.${group}[${index}].${field}`]: Array.from(event.detail.value).slice(0, limit).join(""),
      "materialEditor.error": "", "materialEditor.invalidId": "" });
  },
  removeMaterialRow(event) {
    const editor = this.data.materialEditor;
    const { group, index } = event.currentTarget.dataset;
    if (!editor || editor.saving || group !== editor.group || !editor[group][index]) return;
    const remaining = editor[group].filter((_, position) => position !== Number(index));
    this.setData({ [`materialEditor.${group}`]: remaining, "materialEditor.error": "", "materialEditor.invalidId": "" });
  },
  closeMaterialEditor() {
    const editor = this.data.materialEditor;
    if (!editor || editor.saving) return;
    this.setData({ materialEditor: null });
    if (editor.needsReload) return this.loadReviewMaterials();
  },
  async saveMaterialEdit() {
    const editor = this.data.materialEditor;
    if (!editor || editor.saving || editor.needsReload || !this.data.editing || this.data.saving || !isCurrent(this.materialScope)) return;
    if (!linkedMaterial(this, editor.id)) return;
    const rules = editor.rules.map(({ id, text }) => ({ id, text: text.trim() }));
    const retained = new Set(rules.map((rule) => rule.id));
    const examPoints = editor.exam_points.map(({ id, label, rule, example, rule_ids }) => ({ id,
      label: label.trim(), rule: rule.trim(), example: example?.trim() || "", rule_ids: rule_ids.filter((link) => retained.has(link)) }))
      .filter((point) => point.rule_ids.length);
    const missing = editor.group === "rules" ? rules.find((row) => !row.text) : examPoints.find((row) => !row.label || !row.rule);
    if (missing) {
      this.setData({ "materialEditor.error": "请填写必填内容，或移除这一条。", "materialEditor.invalidId": missing.id });
      return;
    }
    const bound = this.materialScope;
    const generation = this.loadRequest;
    const current = () => !this.hidden && this.loadRequest === generation && isCurrent(bound)
      && this.data.materialEditor?.id === editor.id;
    this.setData({ "materialEditor.saving": true, "materialEditor.error": "" });
    try {
      const updated = await api.request(`/submissions/${encodeURIComponent(this.data.id)}/review-materials/${encodeURIComponent(editor.id)}`,
        { method: "PATCH", data: { revision: editor.revision, rules, exam_points: examPoints } });
      if (!current()) return;
      this.reviewMaterials = this.reviewMaterials.map((row) => row.id === updated.id ? updated : row);
      this.setData({ materialEditor: null });
      attachDraft(this, this.reviewMaterials);
    } catch (error) {
      if (!current()) return;
      if (isForbidden(error)) {
        this.clearReviewMaterials();
        this.setData({ materialError: "暂时无法修改要点和考点" });
        return;
      }
      this.setData({ "materialEditor.saving": false, "materialEditor.needsReload": error.statusCode === 409, "materialEditor.error": error.statusCode === 409
        ? "内容已更新。关闭后重新读取要点与考点，再编辑。" : (error.message || "未能保存，请重试") });
    }
  }
};

module.exports = { data, methods, linkDraftPoint, unlinkDraftPoint, attachConfirmed };
