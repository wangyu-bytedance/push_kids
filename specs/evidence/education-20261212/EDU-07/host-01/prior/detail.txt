const { themeState } = require("../../presentation/theme/state");
const api = require("../../utils/api");
const cloudMedia = require("../../utils/cloud-media");
const ui = require("../../utils/ui");
const { friendlyTime } = require("../../utils/date");
const curriculum = require("./curriculum");
const reviewMaterial = require("./review-material");
const { PHOTO_LIMIT, chooseLearningPhotos, discardCrops, photoContext, assertPhotosAvailable } = require("../learning-photo-crop/selection");

/* 四种反馈都是家长的主观标记，文案里不含任何评分或掌握度含义。 */
const actions = { complete: "已完成本次复习", partial: "部分完成", reinforce: "需要加强", defer: "稍后复习" };

function shortDay(iso) { return String(iso || "").slice(5); }

function formatReview(item) {
  const feedback = item.feedback.map((f) => ({ ...f, label: actions[f.action] || f.action, time: friendlyTime(f.occurred_at) }));
  return {
    ...item,
    feedback,
    /* 复习日期来自后端确定性策略，这里只做措辞，不暗示是模型排的。 */
    statusText: !item.active ? "本轮计划已结束" : (item.is_due ? "已到复习时间" : `下次 ${shortDay(item.due_date)}`),
    statusTone: item.active && item.is_due ? "att" : "neutral",
    feedbackText: feedback.map((f) => `${f.time} · ${f.label}`).join("　·　")
  };
}

/* 证据只说明「这条草稿是从哪来的」，不是对孩子的判断，所以永远带免责句。 */
function evidenceText(list) {
  return (list || [])
    .map((item) => {
      const where = item.source === "image" ? `照片 ${item.image_index || 1}` : "家长文字";
      return item.detail ? `${where}：${item.detail}` : where;
    })
    .join("　·　");
}

/* WXML 不支持方法调用，所有派生展示字段都在这里算好。 */
function buildDetailView(detail, submission) {
  if (!detail) return null;
  const record = detail.record || null;
  const knowledge = detail.knowledge || [];
  const media = detail.media || [];
  const subjectName = record ? record.subject_name : "";
  const notes = submission?.state === "confirmed" ? (detail.curriculum_notes || []) : [];
  const knowledgeNotes = new Map(notes.filter((note) => note.record_id && note.knowledge_id)
    .map((note) => [note.knowledge_id, note]));
  const curriculumReviews = notes.filter((note) => note.review_id && !note.record_id && note.name)
    .map((note) => ({ key: note.id, reviewId: note.review_id, name: note.name, subjectName: note.subject_name, curriculum: curriculum.noteView(note, note.name) }))
    .filter((item) => item.curriculum);
  return {
    hasRecord: !!record,
    subjectName,
    subjectClass: ui.subjectClass(subjectName, record ? record.subject_kind : ""),
    subjectMark: ui.subjectMark(subjectName),
    isActivity: !!record && record.subject_kind === "activity",
    summary: record ? record.summary : "",
    mediaCount: media.length,
    knowledgeCount: knowledge.length,
    curriculumReviews,
    hasCurriculumReviews: curriculumReviews.length > 0,
    knowledge: knowledge.map((item) => {
      const conf = ui.confidence(item.confidence);
      const note = knowledgeNotes.get(item.id);
      return {
        id: item.id,
        name: item.name,
        category: item.category || "知识点",
        confLabel: conf ? conf.label : "",
        confTone: conf ? conf.tone : "",
        confLevel: conf ? conf.level : 0,
        evidence: evidenceText(item.evidence),
        ...(item.review_material ? { historicalMaterial: item.review_material } : {}),
        ...(note ? { curriculum: curriculum.noteView(note, item.name) } : {})
      };
    }),
    learnedText: submission ? `学习于 ${friendlyTime(submission.occurred_at)}` : "",
    submittedText: submission && submission.created_at ? `提交于 ${friendlyTime(submission.created_at)}` : ""
  };
}

module.exports = {
  data: { ...reviewMaterial.data, readOnly: false, detail: null, detailView: null, reviewsOpen: false, reviews: [], reviewsLoading: false, reviewsError: "", hasDue: false, statusLabel: "", actionError: "" },
  methods: {
    ...curriculum.methods,
    ...reviewMaterial.methods,
    async loadDetail() {
      const generation = this.loadRequest;
      const sid = this.data.id, child = this.data.submission.child_id;
      const detail = await api.request(`/children/${child}/history/${sid}`);
      if (this.hidden || generation !== this.loadRequest) return;
      const view = buildDetailView(detail, this.data.submission);
      const withMaterials = this.data.submission.state === "confirmed" && this.data.submission.review_materials_enabled === true
        && this.materialScope;
      this.setData({ detail, detailView: withMaterials ? reviewMaterial.attachConfirmed(view, this.reviewMaterials || []) : view });
    },
    async toggleReviews() {
      this.setData({ reviewsOpen: !this.data.reviewsOpen });
      if (this.data.reviewsOpen) await this.loadReviews();
    },
    async loadReviews(event) {
      if (this.data.reviewsLoading) return;
      const id = event && event.currentTarget.dataset.id;
      const current = id && this.data.reviews.find((r) => r.review_id === id);
      this.setData({ reviewsLoading: true, reviewsError: "" });
      try {
        const suffix = current ? `?review_id=${id}&before=${current.next_before}` : "";
        const result = await api.request(`/children/${this.data.submission.child_id}/history/${this.data.id}/reviews${suffix}`);
        if (this.hidden) return;
        const incoming = result.items.map(formatReview);
        // One bounded page per knowledge; earlier pages replace the displayed three feedbacks.
        const reviews = current ? this.data.reviews.map((r) => r.review_id === id ? incoming[0] : r) : incoming;
        this.setData({ reviews, hasDue: reviews.some((r) => r.is_due), reviewsLoading: false });
      } catch (error) {
        if (this.hidden) return;
        if ([401, 403, 404].includes(error.statusCode)) this.setData({ detail: null, detailView: null, reviews: [], submission: null, error: error.message });
        this.setData({ reviewsLoading: false, reviewsError: error.message });
      }
    },
    goReview() {
      const app = getApp();
      app.selectChild(this.data.submission.child_id);
      app.globalData.reviewReturn = { childId: this.data.submission.child_id, submissionId: this.data.id,
        reviewIds: this.data.reviews.filter((r) => r.is_due).map((r) => r.review_id) };
      wx.switchTab({ url: "/pages/today/index" });
    },
    async startManual() { this.setData({ manual: true }); await this.load(); },
    async runDraftAction(event) {
      if (this.data.saving) return;
      const action = event.currentTarget.dataset.action;
      if (!["retry", "finalize", "cancel"].includes(action)) return;
      if (action === "cancel") {
        const confirmed = await new Promise((resolve) => wx.showModal({ title: "取消这条提交？", content: "取消后会停止整理并删除已上传的照片，不会创建学习记录，也不能恢复。", confirmText: "取消提交", confirmColor: themeState.current().tokens["pk-native-danger"], success: (r) => resolve(r.confirm), fail: () => resolve(false) }));
        if (!confirmed) return;
      }
      this.setData({ saving: true, actionError: "" });
      try {
        await api.request(`/submissions/${this.data.id}/${action}`, { method: "POST" });
        if (action === "cancel" || action === "finalize") this.clearPhotoResume();
        await this.load();
      }
      catch (error) { this.setData({ actionError: error.message }); }
      finally {
        if (this.photoResumeDisposed) this.clearPhotoResume();
        else this.setData({ saving: false });
      }
    },
    async resumePhotos() {
      const draft = this.data.submission;
      if (this.data.saving || this.data.canWrite === false || !draft?.awaiting_upload) return;
      const scope = photoContext();
      const active = () => !this.photoResumeDisposed && this.data.canWrite !== false && scope()
        && this.data.submission?.id === draft.id && this.data.submission.child_id === draft.child_id;
      if (this.photoResume && (!this.photoResume.scope() || this.photoResume.id !== draft.id)) this.clearPhotoResume();
      this.setData({ saving: true, actionError: "" });
      try {
        let uploadDraft = draft;
        let pending = this.photoResume;
        if (pending) {
          const latest = await api.request(`/submissions/${draft.id}`);
          if (!active()) return;
          if (!latest.awaiting_upload || latest.media_count !== pending.mediaCount) {
            this.clearPhotoResume();
            await this.load();
            throw new Error("草稿的照片已变化，请核对后再补传");
          }
          uploadDraft = latest;
          try {
            await assertPhotosAvailable(pending.paths.slice(pending.next));
          } catch (error) {
            this.clearPhotoResume();
            throw error;
          }
        } else {
          const remaining = PHOTO_LIMIT - draft.media_count;
          if (remaining <= 0) throw new Error("已达到 9 张，使用「继续整理」提交");
          const currentBatch = () => active() && this.data.submission.awaiting_upload
            && this.data.submission.media_count === draft.media_count;
          const batch = await chooseLearningPhotos(remaining, "resume", currentBatch);
          if (!batch) return;
          if (!currentBatch()) return discardCrops(batch.owned);
          pending = { ...batch, id: draft.id, mediaCount: draft.media_count, next: 0, scope };
          this.photoResume = pending;
        }
        if (!active()) return;
        if (getApp().globalData.useCloud) {
          await cloudMedia.uploadDraftPhotos(uploadDraft, pending.paths, null, draft.upload_batch_key || `resume-${draft.id}`);
        } else {
          while (pending.next < pending.paths.length) {
            if (!active()) return;
            await api.appendSubmissionMedia(draft.id, pending.paths[pending.next]);
            pending.next += 1;
            pending.mediaCount += 1;
          }
          if (!active()) return;
          await api.request(`/submissions/${draft.id}/finalize`, { method: "POST" });
        }
        this.clearPhotoResume();
        if (this.photoResumeDisposed) return;
        await this.load();
      } catch (error) {
        if (!this.photoResumeDisposed) this.setData({ actionError: error.message || "上传未完成，可重试补传" });
      } finally {
        if (this.photoResumeDisposed || !scope()) this.clearPhotoResume();
        if (!this.photoResumeDisposed) this.setData({ saving: false });
      }
    },
    clearPhotoResume() {
      discardCrops(this.photoResume?.owned);
      this.photoResume = null;
    },
    disposePhotoResume() {
      this.photoResumeDisposed = true;
      if (!this.data.saving) this.clearPhotoResume();
    }
  },
  buildDetailView
};
