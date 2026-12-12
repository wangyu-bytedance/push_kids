const config = require("./config");
const { themeState } = require("./presentation/theme/state");

App({
  globalData: {
    useCloud: config.useCloud,
    cloudEnv: config.cloudEnv,
    cloudService: config.cloudService,
    apiBasePath: config.apiBasePath,
    familyId: config.localFamilyId,
    localActorId: config.localActorId,
    selectedChildId: "",
    bootstrapState: "loading",
    openCalendarCreate: false,
    currentMember: null,
    tabBadges: { records: 0 },
    apiBaseUrl: config.localApiBaseUrl
  },
  onLaunch(options = {}) {
    this.theme = themeState;
    themeState.initialize();
    this.gradeConfirmation = require("./utils/grade-confirmation").createController(
      this, require("./utils/api"), () => getCurrentPages().slice(-1)[0]
    );
    if (config.useCloud) wx.cloud.init({ env: config.cloudEnv });
    this.globalData.selectedChildId = wx.getStorageSync("selectedChildId") || "";
    const isFamilyEntryLaunch = [
      "pages/family-onboarding/index",
      "pages/family-join/index"
    ].includes(options.path);
    if ((!config.useCloud || wx.cloud.callContainer) && !isFamilyEntryLaunch) {
      this.bootstrapReady = this.refreshBootstrap(true).then(() => {}, () => {});
    }
  },
  onShow() {
    if (this.gradeConfirmation) this.gradeConfirmation.foreground();
  },
  onHide() {
    if (this.gradeConfirmation) this.gradeConfirmation.background();
  },
  async refreshBootstrap(redirect = false) {
    const api = require("./utils/api");
    const childContext = require("./utils/child-context");
    try {
      const result = await api.request("/me", { actorOnly: true });
      this.globalData.bootstrapState = result.state;
      this.globalData.currentMember = result.member || null;
      this.globalData.familyId = result.family ? result.family.id : "";
      /* 档案可能已被别的家长归档或删档，这里统一回落，避免各页面读到失效的 childId。 */
      childContext.syncSelection(this, result.children || []);
      this.notifyVisibleFamilyScopeChanged();
      if (this.gradeConfirmation) this.gradeConfirmation.bootstrapChanged(result.children || []);
      if (redirect && result.state !== "bound" && wx.reLaunch) {
        wx.reLaunch({ url: "/pages/family-onboarding/index" });
      }
      return result;
    } catch (error) {
      this.globalData.bootstrapState = "error";
      if (this.gradeConfirmation) this.gradeConfirmation.bootstrapChanged();
      throw error;
    }
  },
  selectChild(childId) {
    this.globalData.selectedChildId = childId;
    wx.setStorageSync("selectedChildId", childId);
    this.notifyVisibleFamilyScopeChanged();
  },
  notifyVisibleFamilyScopeChanged() {
    const visible = getCurrentPages().slice(-1)[0];
    if (visible && typeof visible.onFamilyScopeChanged === "function") visible.onFamilyScopeChanged();
  },
  setTabBadge(key, count) {
    const value = Number(count) > 0 ? Number(count) : 0;
    if (this.globalData.tabBadges[key] === value) return;
    this.globalData.tabBadges[key] = value;
    const pages = getCurrentPages();
    const current = pages[pages.length - 1];
    const bar = current && current.getTabBar && current.getTabBar();
    if (bar && bar.syncBadges) bar.syncBadges();
  }
});
