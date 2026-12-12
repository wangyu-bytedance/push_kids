const api = require("../../utils/api");
const materials = require("../../utils/review-materials");
const { shanghaiDay } = require("../../utils/schedule-date");

const PAGE_SIZE = 20;
const WINDOW_SIZE = 100;

function scope(page) {
  return { identity: materials.scope(), generation: page.loadGeneration, childId: page.data.childId,
    day: page.data.dashboard?.day, clockDay: shanghaiDay() };
}

function isCurrent(page, bound) {
  return materials.isCurrent(bound.identity) && bound.generation === page.loadGeneration
    && bound.childId === page.data.childId && bound.day === page.data.dashboard?.day
    && bound.clockDay === shanghaiDay();
}

function reset(page) {
  page.pointRequests = {};
  page.activePointKnowledgeId = "";
  page.feedbackRequest = null;
  page.setData({ pointStates: {}, pendingReviewId: "", feedbackError: "" });
  if (page.reviewClockDay && page.reviewClockDay !== shanghaiDay()) {
    page.feedbackRetryKeys = {};
    page.setData({ dashboard: null, todoCards: [], reviewReturn: null, reviewGroupId: "" });
  }
  page.reviewClockDay = shanghaiDay();
}

async function observedPoints(event) {
  const { reviewId, knowledgeId, action } = event.detail || {};
  if (!knowledgeId || !this.data.todoCards.some((group) => group.items.some((item) => item.review_id === reviewId && item.knowledge_id === knowledgeId))) return;
  const bound = scope(this);
  if (!materials.isCurrent(bound.identity) || bound.childId !== getApp().globalData.selectedChildId) return;
  const state = this.data.pointStates[knowledgeId] || { rows: [], total: null, cursor: "", offset: 0 };
  // A page owns one bounded expanded knowledge window, rather than one history cache per card.
  if (this.activePointKnowledgeId !== knowledgeId) {
    this.pointRequests = {};
    this.activePointKnowledgeId = knowledgeId;
  }
  const update = (next) => this.setData({ pointStates: { [knowledgeId]: next } });
  if (action === "collapse") {
    if (this.pointRequests) delete this.pointRequests[knowledgeId];
    update({ ...state, expanded: false, loading: false });
    return;
  }
  if (state.loading) return;
  if (action === "expand" && state.rows.length && !state.restart) {
    update({ ...state, expanded: true });
    return;
  }
  const cursor = action === "more" && !state.restart ? state.cursor : "";
  if (action === "more" && !cursor) return;
  const token = {};
  this.pointRequests = this.pointRequests || {};
  this.pointRequests[knowledgeId] = token;
  update({ ...state, expanded: true, loading: true, error: "", forbidden: false });
  const current = () => this.pointRequests?.[knowledgeId] === token && isCurrent(this, bound);
  try {
    const path = `/children/${encodeURIComponent(bound.childId)}/knowledge/${encodeURIComponent(knowledgeId)}/observed-points`;
    const response = await api.request(`${path}?limit=${PAGE_SIZE}${cursor ? `&cursor=${encodeURIComponent(cursor)}` : ""}`);
    if (!current()) return;
    if (response.knowledge_id !== knowledgeId || !Array.isArray(response.items)
        || !Number.isInteger(response.exact_total) || response.exact_total < 0) throw new Error("考点读取失败，请重试");
    if (cursor && state.revision !== response.revision) throw Object.assign(new Error("考点已更新，请重新加载"), { statusCode: 409 });
    const ids = new Set(cursor ? state.rows.map((point) => point.id) : []);
    const incoming = response.items.slice(0, PAGE_SIZE).filter((point) => {
      if (!point.id || !point.name || ids.has(point.id)) return false;
      ids.add(point.id);
      return true;
    }).map(({ id, name, rule, source_count }) => ({ id, name, rule: rule || "", source_count }));
    const replace = cursor && state.rows.length + incoming.length > WINDOW_SIZE;
    update({ rows: cursor && !replace ? state.rows.concat(incoming) : incoming,
      total: response.exact_total, revision: response.revision, expanded: true, loading: false,
      offset: cursor ? state.offset + (replace ? state.rows.length : 0) : 0,
      cursor: response.next_cursor === cursor ? "" : response.next_cursor || "", error: "", restart: false });
  } catch (error) {
    if (!current()) return;
    update({ ...state, expanded: true, loading: false,
      error: materials.isForbidden(error) ? "暂时无法查看考点" : error.statusCode === 409 ? "考点已更新，请重新加载" : "考点读取失败，请重试",
      forbidden: materials.isForbidden(error), restart: error.statusCode === 409 });
  } finally {
    if (this.pointRequests?.[knowledgeId] === token) delete this.pointRequests[knowledgeId];
  }
}

module.exports = { scope, isCurrent, reset, observedPoints };
