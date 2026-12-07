function scope(context = getApp().globalData) {
  return [context.familyId, context.selectedChildId, context.currentMember?.id, context.currentMember?.role];
}

function isCurrent(bound, context) {
  return !!bound && scope(context).every((value, index) => value === bound[index]);
}

function openQuestions(key, id, options = {}) {
  if (id && ["materialId", "knowledgeId"].includes(key)) {
    wx.navigateTo({ url: `/pages/knowledge-questions/index?${key}=${encodeURIComponent(id)}`, ...options });
  }
}

function isForbidden(error) { return [401, 403, 404, 410].includes(error.statusCode); }

module.exports = { scope, isCurrent, openQuestions, isForbidden };
