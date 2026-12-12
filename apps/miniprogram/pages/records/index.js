const { withThemePage } = require("../../presentation/theme/adapters");
const api = require("../../utils/api");
const cloudMedia = require("../../utils/cloud-media");
const { localParts, toIso } = require("../../utils/date");
const childContext = require("../../utils/child-context");
const mistakes = require("./mistakes");
const { owner: mistakeOwner } = require("../mistakes/actions");
const history = require("./history");
const intake = require("./intake");
const diary = require("../footprints/navigation");
const { createVoiceInputController } = require("./voice-input");
const { PHOTO_LIMIT, chooseLearningPhotos, discardCrops, photoContext, assertPhotosAvailable } = require("../learning-photo-crop/selection");

function shortDate(value) {
  const parts = value.split("-");
  return `${parts[1]}月${parts[2]}日`;
}

Page(withThemePage({
  onGradeConfirmation(event) {
    const flow = getApp().gradeConfirmation;
    if (flow) return flow.handle(this, event.detail);
  },
  data: {
    gradeConfirmation: null, gradeConfirmationVisible: false,
    mistakeMode:false, m:mistakes.blank(),
    ...history.data,
    ...intake.blank,
    loading: true, error: "", children: [], childIndex: 0, childId: "",
    date: "", dateLabel: "", time: "", text: "", hasText: false, photos: [], saving: false, uploadProgress: 0,
    submissionKey: "", canWrite: true, today: "", backfill: false, timeOpen: false,
    voiceState: "idle", voiceBusy: false, voiceOverflowText: "", voiceOverflowOpen: false,
    uploadArtFailed: false
  },
  onIllustrationError(event) {
    const art = event.currentTarget.dataset.art;
    if (art === "upload") this.setData({ uploadArtFailed: true });
  },
  onLoad(options = {}) {
    if (options.type === "travel" || options.recordType === "travel") {
      this.diaryLink = { child_id: options.child_id, family_id: options.family_id };
    }
    try {
      if (wx.getStorageSync("recordType") === "travel") wx.removeStorageSync("recordType");
    } catch {
      // The learning form never depends on a legacy local preference.
    }
    const now = localParts();
    let windowWidth = 375;
    if (typeof wx.getSystemInfoSync === "function") {
      const system = wx.getSystemInfoSync();
      windowWidth = system.windowWidth || windowWidth;
    }
    this.voiceCancelThreshold = 80 * windowWidth / 750;
    this.voiceController = createVoiceInputController({
      wxApi: wx,
      getContextKey: () => this.data.childId,
      onState: ({ state, busy }) => this.setData({ voiceState: state, voiceBusy: busy }),
      onResult: ({ text, contextKey }) => this.appendVoiceResult(text, contextKey),
      onNotice: (notice) => this.showVoiceNotice(notice)
    });
    this.setData({ date: now.date, dateLabel: shortDate(now.date), time: now.time, today: now.date, submissionKey: api.newIdempotencyKey("record-entry") });
  },
  ...mistakes.methods,
  ...history.methods,
  ...intake.methods,
  onPageScroll(event) { this.recordScroll = event.scrollTop; },
  async consumeRecordIntent() {
    const app = getApp();
    const intent = app.globalData.recordIntent;
    if (intent?.view==="new" && this.data.mistakeMode && intent.childId===this.data.childId) {
      delete app.globalData.recordIntent;
      const scope=mistakeOwner(), m=this.data.m;
      if (!this.data.canWrite || this.hidden || m.busy || this.photoSelection) return;
      if (this.hasMistakeDraft() && !await new Promise(resolve=>wx.showModal({
        title:"切换记录",content:"当前错题尚未提交，是否切换到学习内容？已填内容会保留。",
        success:r=>resolve(r.confirm),fail:()=>resolve(false)
      }))) return;
      if (this.hidden || scope!==mistakeOwner() || this.data.m.busy || this.photoSelection) return;
      this.setData({mistakeMode:false,historyExpanded:false});
      this.recordScroll=0;
      wx.pageScrollTo({scrollTop:0,duration:0});
      return;
    }
    if (intent && intent.view === "history") {
      delete app.globalData.recordIntent;
      app.globalData.historyIntent = intent;
      wx.switchTab({ url: "/pages/reports/index" });
      return;
    }
    return history.methods.consumeRecordIntent.call(this);
  },
  openHistoryPending() {
    getApp().globalData.historyIntent = { childId: this.data.childId, view: "history", status: "pending" };
    wx.switchTab({ url: "/pages/reports/index" });
  },
  openHistoryInReports() {
    getApp().globalData.historyIntent = { childId: this.data.childId, view: "history", status: "confirmed" };
    wx.switchTab({ url: "/pages/reports/index" });
  },
  async onShow() {
    const tabBar = this.getTabBar && this.getTabBar();
    if (tabBar?.syncSelected) tabBar.syncSelected();
    this.hidden = false;
    const state = getApp().globalData;
    const mistakeIntent = state.recordIntent?.type === "mistake" ? state.recordIntent : null;
    if (mistakeIntent) delete state.recordIntent;
    const intent = state.recordIntent?.type === "travel" ? state.recordIntent : this.diaryLink;
    this.diaryLink = null;
    if (intent) {
      if (intent === state.recordIntent) delete state.recordIntent;
      return diary.viaSettings(this, intent);
    }
    await this.load();
    if (mistakeIntent && !this.hidden && this.data.canWrite && mistakeIntent.childId === this.data.childId &&
        mistakeIntent.familyId === state.familyId && mistakeIntent.scope === mistakeOwner() && mistakeIntent.expiresAt > Date.now() &&
        !this.data.saving && !this.data.voiceBusy && !this.data.m.busy && !this.photoSelection) {
      const accepted = this.data.mistakeMode || !this.hasRecordDraft() || await new Promise(resolve => wx.showModal({
        title:"切换记录", content:"当前内容尚未提交，是否切换到错题录入？已填内容会保留。",
        success:r => resolve(r.confirm), fail:() => resolve(false) }));
      if (accepted && !this.hidden && mistakeIntent.scope === mistakeOwner() && mistakeIntent.expiresAt > Date.now()) {
        this.setData({mistakeMode:true});
        if (!this.mScope) await this.newMistake();
      } else if (!accepted && !this.hidden && mistakeIntent.scope === mistakeOwner()) wx.switchTab({url:"/pages/mistakes/index"});
    }
    if (!this.hidden && this.recordScroll && wx.pageScrollTo) wx.pageScrollTo({ scrollTop:this.recordScroll,duration:0 });
  },
  async onPullDownRefresh() {
    await this.load();
    if (wx.stopPullDownRefresh) wx.stopPullDownRefresh();
  },
  toggleTime() { if (!this.data.saving) this.setData({ timeOpen: !this.data.timeOpen }); },
  onHide() {
    this.hidden = true;
    clearTimeout(this.mTimer);
    this.loadId = (this.loadId || 0) + 1;
    this.historyRequest = (this.historyRequest || 0) + 1;
    this.voiceGestureActive = false;
    if (this.voiceController) this.voiceController.cancel();
    if (this.timer) clearTimeout(this.timer);
  },
  onUnload() {
    this.photoPageDisposed = true;
    this.resetMistake();
    if (!this.data.saving) this.clearCroppedPhotos();
    this.onHide();
    if (this.voiceController) this.voiceController.dispose();
  },
  schedulePoll() {
    if (this.timer) clearTimeout(this.timer);
    if (!this.hidden && (!this.data.historyExpanded || this.data.historyView !== "confirmed") && this.data.pendingProcessing) this.timer = setTimeout(() => this.load(), 3500);
  },
  async load() {
    const loadId = (this.loadId || 0) + 1;
    this.loadId = loadId;
    if (this.timer) clearTimeout(this.timer);
    this.setData({ loading: true, error: "" });
    try {
      const global = getApp().globalData;
      const owner = [global.familyId, global.localActorId, global.currentMember?.id].join("/");
      if (this.recordOwner && this.recordOwner !== owner) {
        this.resetMistake();
        this.clearCroppedPhotos();
        this.clearIntake();
        this.clearHistory();
        this.setData({ text: "", hasText: false, photos: [], childId: "", children: [], voiceOverflowText: "", voiceOverflowOpen: false, submissionKey: api.newIdempotencyKey("record-entry") });
      }
      this.recordOwner = owner;
      const profiles = await api.request("/children");
      if (loadId !== this.loadId) return;
      /* 这一页有未提交内容的确认流程，所以先解析、等家长决定后再落回全局态。 */
      const selection = childContext.resolveSelection(profiles, getApp().globalData.selectedChildId);
      const children = selection.children;
      if (!children.length) {
        if (this.voiceController) this.voiceController.cancel();
        this.clearHistory();
        this.resetMistake();
        getApp().selectChild("");
        return this.setData({ loading: false, children, childId: "" });
      }
      let childIndex = selection.childIndex;
      let childId = selection.childId;
      if (this.data.childId && childId !== this.data.childId && this.hasRecordDraft()) {
        const discard = !this.data.saving && await new Promise((resolve) => wx.showModal({ title: "切换孩子", content: "有尚未提交的内容，切换会放弃这些内容。是否继续？", success: (r) => resolve(r.confirm), fail: () => resolve(false) }));
        if (loadId !== this.loadId) return;
        if (discard) {
          this.clearCroppedPhotos();
          this.setData({ text: "", hasText: false, photos: [], voiceOverflowText: "", voiceOverflowOpen: false, submissionKey: api.newIdempotencyKey("record-entry") });
        }
        else { childIndex = children.findIndex((c) => c.id === this.data.childId); if (childIndex < 0) throw new Error("当前学习档案已不可访问"); childId = this.data.childId; }
      }
      if (this.data.childId && childId !== this.data.childId && this.voiceController) this.voiceController.cancel();
      if (childId !== this.data.childId && this.clearHistory) { this.clearHistory(); this.clearIntake(); this.restoreFilters(childId); }
      if (this.data.childId !== childId && this.mScope) this.resetMistake();
      getApp().selectChild(childId);
      const member = getApp().globalData.currentMember;
      const canWrite = !member || member.role !== "viewer";
      if (!canWrite && this.voiceController) this.voiceController.cancel();
      this.setData({ canWrite, historyExpanded: false });
      if (loadId !== this.loadId) return;
      this.setData({ loading: false, children, childIndex, childId });
      if (!canWrite && this.mScope) this.resetMistake();
      if (canWrite && this.data.mistakeMode && !this.mScope) await this.newMistake();
      else if (this.data.m.receipt?.phase === "processing" || (this.data.m.receipt?.entries?.length && !this.data.m.busy && !this.data.m.focus)) this.pollMistake();
      await Promise.all([this.refreshHistory?.(), this.loadIntake(loadId)]);
      if (loadId !== this.loadId) return;
      this.schedulePoll();
    } catch (error) {
      if (loadId !== this.loadId) return;
      if ([401, 403, 404].includes(error.statusCode)) { this.clearHistory(); this.setData({ children: [], childId: "" }); }
      this.setData({ loading: false, error: error.message });
    }
  },
  hasRecordDraft() {
    const { text, photos, voiceOverflowText } = this.data;
    return text || photos.length || voiceOverflowText || this.hasMistakeDraft();
  },
  hasMistakeDraft() {
    const m=this.data.m;
    return m.receipt?.phase !== "saved" && (m.photos.length || m.question || m.answer || m.note || m.numbers);
  },
  async changeChild(event) {
    if (this.photoSelection || this.data.m.busy) return;
    if (this.data.saving) return wx.showToast({ title: "请等待本次上传结束", icon: "none" });
    const childIndex = Number(event.detail.value);
    if (childIndex === this.data.childIndex) return;
    if (this.hasRecordDraft()) {
      const discard = await new Promise((resolve) => wx.showModal({ title: "切换孩子", content: "当前填写内容尚未提交。切换会放弃这些内容，是否继续？", success: (result) => resolve(result.confirm), fail: () => resolve(false) }));
      if (!discard) return;
      this.resetMistake();
      this.clearCroppedPhotos();
      this.setData({ text: "", hasText: false, photos: [], voiceOverflowText: "", voiceOverflowOpen: false, submissionKey: api.newIdempotencyKey("record-entry") });
    }
    this.voiceGestureActive = false;
    if (this.voiceController) this.voiceController.cancel();
    getApp().selectChild(this.data.children[childIndex].id);
    await this.load();
  },
  setField(event) {
    if (this.data.saving) return;
    const field = event.currentTarget.dataset.field;
    const value = event.detail.value;
    const next = { [field]: value, submissionKey: api.newIdempotencyKey(this.data.photos.length ? "photo-batch" : "manual") };
    if (field === "text") next.hasText = Boolean(value.trim());
    if (field === "date") { next.dateLabel = shortDate(value); next.backfill = value < this.data.today; }
    this.setData(next);
  },
  async addPhotos() {
    if (this.data.saving || this.photoSelection || !this.data.canWrite) return;
    const remaining = PHOTO_LIMIT - this.data.photos.length;
    if (remaining <= 0) return wx.showToast({ title: "最多 9 张", icon: "none" });
    const child = this.data.childId;
    const scope = photoContext();
    const isCurrent = () => !this.photoPageDisposed && this.data.childId === child
      && this.data.canWrite && scope();
    this.photoSelection = true;
    try {
      const batch = await chooseLearningPhotos(remaining, "add", isCurrent);
      if (!batch) return;
      if (!isCurrent()) return discardCrops(batch.owned);
      this.croppedPhotos = (this.croppedPhotos || []).concat(batch.owned);
      this.setData({ photos: this.data.photos.concat(batch.paths), submissionKey: api.newIdempotencyKey("photo-batch") });
    } catch (error) {
      if (isCurrent()) wx.showToast({ title: error.message, icon: "none" });
    } finally {
      this.photoSelection = false;
    }
  },
  clearCroppedPhotos() {
    discardCrops(this.croppedPhotos);
    this.croppedPhotos = [];
  },
  removePhoto(event) {
    if (this.data.saving || this.photoSelection) return;
    const index = Number(event.currentTarget.dataset.index);
    if (!Number.isInteger(index) || index < 0 || index >= this.data.photos.length) return;
    const photos = this.data.photos.slice();
    const [removed] = photos.splice(index, 1);
    if (this.croppedPhotos?.includes(removed)) {
      discardCrops([removed]);
      this.croppedPhotos = this.croppedPhotos.filter((path) => path !== removed);
    }
    this.setData({ photos, submissionKey: api.newIdempotencyKey(photos.length ? "photo-batch" : "manual") });
  },
  voiceTouchStart(event) {
    if (this.data.saving || !this.data.canWrite || !this.voiceController) return;
    const touch = event.touches && event.touches[0];
    this.voiceStartY = touch ? touch.clientY : 0;
    this.voiceGestureActive = true;
    this.voiceController.begin({
      contextKey: this.data.childId,
      isGestureActive: () => this.voiceGestureActive
    });
  },
  voiceTouchMove(event) {
    if (!this.voiceGestureActive || !this.voiceController) return;
    const touch = event.touches && event.touches[0];
    if (!touch) return;
    this.voiceController.setCancelArmed(this.voiceStartY - touch.clientY >= this.voiceCancelThreshold);
  },
  voiceTouchEnd() {
    if (!this.voiceGestureActive || !this.voiceController) return;
    this.voiceGestureActive = false;
    this.voiceController.finish();
  },
  voiceTouchCancel() {
    this.voiceGestureActive = false;
    if (this.voiceController) this.voiceController.cancel();
  },
  showVoiceNotice({ code, message }) {
    if (code !== "permission_denied") {
      wx.showToast({ title: message, icon: "none", duration: 2400 });
      return;
    }
    wx.showModal({
      title: "需要麦克风权限",
      content: "允许麦克风后才能使用语音输入，也可以继续手动填写。",
      confirmText: "去设置",
      cancelText: "继续手填",
      success: ({ confirm }) => {
        if (confirm && typeof wx.openSetting === "function") wx.openSetting({});
      }
    });
  },
  appendVoiceResult(result, contextKey) {
    if (!result || contextKey !== this.data.childId) return;
    const next = this.data.text ? `${this.data.text}\n${result}` : result;
    if (next.length > 4000) {
      this.setData({ voiceOverflowText: result, voiceOverflowOpen: true });
      wx.showToast({ title: "内容超过 4000 字，请先精简", icon: "none" });
      return;
    }
    this.setData({
      text: next,
      hasText: Boolean(next.trim()),
      submissionKey: api.newIdempotencyKey(this.data.photos.length ? "photo-batch" : "manual")
    });
    wx.showToast({ title: "已转成文字，请检查", icon: "none" });
  },
  setVoiceOverflow(event) {
    this.setData({ voiceOverflowText: event.detail.value });
  },
  applyVoiceOverflow() {
    const result = this.data.voiceOverflowText.trim();
    const next = this.data.text && result ? `${this.data.text}\n${result}` : (result || this.data.text);
    if (!result) return wx.showToast({ title: "请先编辑待加入文字", icon: "none" });
    if (next.length > 4000) return wx.showToast({ title: "仍超过 4000 字，请继续精简", icon: "none" });
    this.setData({
      text: next,
      hasText: Boolean(next.trim()),
      voiceOverflowText: "",
      voiceOverflowOpen: false,
      submissionKey: api.newIdempotencyKey(this.data.photos.length ? "photo-batch" : "manual")
    });
  },
  discardVoiceOverflow() {
    this.setData({ voiceOverflowText: "", voiceOverflowOpen: false });
  },
  async save() {
    if (!this.data.childId || this.data.saving || this.photoSelection) return;
    if (!this.data.canWrite) return;
    if (this.data.voiceBusy || (this.voiceController && this.voiceController.isBusy())) return wx.showToast({ title: "请先结束本次语音输入", icon: "none" });
    if (this.data.voiceOverflowOpen) return wx.showToast({ title: "请先处理待加入的语音文字", icon: "none" });
    const inputText = this.data.text.trim();
    const hasPhotos = this.data.photos.length > 0;
    if (!hasPhotos && !inputText) return wx.showToast({ title: "请添加学习照片或填写学习内容", icon: "none" });
    const scope = photoContext();
    this.setData({ saving: true, uploadProgress: 0 });
    try {
      if (this.croppedPhotos?.length) {
        await assertPhotosAvailable(this.croppedPhotos);
        if (this.photoPageDisposed || !scope()) {
          if (!this.photoPageDisposed) this.setData({ saving: false });
          return;
        }
      }
      const occurredAt = toIso(this.data.date, this.data.time);
      const fields = { child_id: this.data.childId, occurred_at: occurredAt, input_text: inputText, ...intake.authorization(this.data) };
      let submitted;
      if (!hasPhotos) {
        submitted = await api.request("/submissions", { method: "POST", idempotencyKey: this.data.submissionKey, data: { ...fields, source: "manual" } });
      } else if (getApp().globalData.useCloud) {
        submitted = await cloudMedia.submitCloudPhotoBatch(
          this.data.photos,
          fields,
          (progress) => this.setData({ uploadProgress: progress }),
          this.data.submissionKey
        );
      } else {
        const total = this.data.photos.length;
        const first = await api.uploadSubmission(this.data.photos[0], { ...fields, ...(fields.curriculum_context ? { curriculum_context: JSON.stringify(fields.curriculum_context) } : {}), defer_analysis: "true" }, (progress) => this.setData({ uploadProgress: Math.round(progress / total) }), this.data.submissionKey);
        if (!scope()) throw new Error("当前档案已变化");
        if (first.input_revision && !first.awaiting_upload) submitted = first;
        else {
          this.setData({ uploadProgress: Math.round(first.media_count / total * 100) });
          for (let index = first.media_count; index < total; index += 1) {
            if (!scope()) throw new Error("当前档案已变化");
            await api.appendSubmissionMedia(first.id, this.data.photos[index], (progress) => this.setData({ uploadProgress: Math.round((index + progress / 100) / total * 100) }));
          }
          if (!scope()) throw new Error("当前档案已变化");
          submitted = await api.request(`/submissions/${first.id}/finalize`, { method: "POST" });
        }
      }
      this.clearCroppedPhotos();
      if (this.photoPageDisposed) return;
      const now = localParts();
      if (!scope() || (submitted?.child_id && submitted.child_id !== this.data.childId)) return this.setData({ saving: false });
      this.dismissedResult = "";
      this.setData({ submittedId: submitted?.id || "", batchBook: "", bookOpen: false, anotherEvent: false, resultTitle: intake.resultTitle(submitted) });
      this.setData({ saving: false, photos: [], text: "", hasText: false, voiceOverflowText: "", voiceOverflowOpen: false, uploadProgress: 0, date: now.date, dateLabel: shortDate(now.date), time: now.time, today: now.date, backfill: false, timeOpen: false, submissionKey: api.newIdempotencyKey("record-entry") });
      wx.showToast({ title: submitted?.input_revision ? "已收到本次提交" : "已提交，正在整理", icon: "none" });
      await this.load();
    } catch (error) {
      if (!this.photoPageDisposed) {
        this.setData({ saving: false });
        wx.showToast({ title: error.message, icon: "none", duration: 2600 });
      }
    } finally {
      if (this.photoPageDisposed) this.clearCroppedPhotos();
    }
  }
}));
