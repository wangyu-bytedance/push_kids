// Older entry points must land on Settings before pushing the independent diary.
function scope() {
  const { familyId, localActorId, currentMember } = getApp().globalData;
  return JSON.stringify([familyId, localActorId, currentMember?.id, currentMember?.role]);
}

async function viaSettings(host, intent) {
  const app = getApp(), state = app.globalData;
  if (state.bootstrapState === "loading" && app.bootstrapReady) await app.bootstrapReady;
  if (host.hidden || host.disposed) return;
  const childId = intent.childId || intent.child_id;
  const allowed = state.familyId && (!state.bootstrapState || state.bootstrapState === "bound")
    && (!intent.familyId || intent.familyId === state.familyId)
    && (!intent.family_id || intent.family_id === state.familyId)
    && typeof childId === "string" && childId.length <= 128;
  const entry = { scope: scope(), childId: allowed ? childId : "" };
  state.diaryEntry = entry;
  wx.switchTab({
    url: "/pages/settings/index",
    fail() {
      if (state.diaryEntry !== entry) return;
      delete state.diaryEntry;
      wx.showToast({ title: "请从设置打开旅行日记", icon: "none" });
    }
  });
}

function takeEntry() {
  const state = getApp().globalData;
  const entry = state.diaryEntry;
  delete state.diaryEntry;
  return entry;
}

function accessible(entry, settings) {
  return entry.scope === scope() && entry.childId && !settings.error
    && [...settings.children, ...settings.archivedChildren].some(child => child.id === entry.childId);
}

module.exports = { viaSettings, takeEntry, accessible };
