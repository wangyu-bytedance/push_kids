const day = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
const plan = "22222222-2222-4222-8222-222222222222";
const child = { id: "11111111-1111-4111-8111-111111111111", name: "合成孩子", active: true, grade: "小学三年级", daily_budget_minutes: 15 };
const questions = [
  { id: "math", subject_name: "数学", knowledge_name: "同分母分数大小比较", kind: "short_answer",
    prompt: "一块蛋糕平均切成 8 份，小安吃了其中的 3/8，另一位同学吃了 5/8。谁吃得多？请用完整的一句话说明为什么。",
    answer: "吃了 5/8 的同学吃得更多。", explanation: "两份蛋糕的总量相同，同样分成了 8 份，每份一样大。比较拿到的份数，5 份比 3 份多。",
    source: { title: "小学数学同分母分数比较的练习题型参考（合成测试资料）", domain: "example.org", url: "https://example.org/math/fractions" } },
  { id: "chinese", subject_name: "语文", knowledge_name: "部首查字法", kind: "oral",
    prompt: "用部首查字法查‘桥’。先说部首，再数除去部首还剩多少画。", answer: "木部，6 画。", explanation: "‘桥’左边是木，查字时只数右边‘乔’的笔画。", source: null },
  { id: "english", subject_name: "英语", knowledge_name: "名词变复数", kind: "fill_blank",
    prompt: "把括号里的单词填入句子：There are two ___ on the table. (box)", answer: "boxes", explanation: "box 的词尾是 x，加 -es。", source: null }
];
const item = { review_id: "review-fraction", knowledge_id: "knowledge-fraction", knowledge_name: questions[0].knowledge_name,
  due_date: day, selection_kind: "due", estimated_minutes: 3, review_method: "用一道题回顾", state: "pending",
  source_submission_id: "submission-fraction", source_summary: "已确认合成学习内容" };

let scene = "today-ready", calls = [], finishLoading;
const finished = () => ["today-complete", "today-complete-open"].includes(scene);
const emptyToday = () => scene === "today-empty";
const role = () => ["readonly", "role-revoked"].includes(scene) ? "viewer" : "manager";
const pending = () => ["today-pending", "pending", "waiting"].includes(scene);
const failed = () => ["today-failed", "failed", "terminal"].includes(scene);
const apiError = (statusCode, code) => Object.assign(Error(code), { statusCode, code });

async function request(url, options = {}) {
  const method = options.method || "GET";
  if (url === "/me") return { state: "bound", family: { id: "worksheet-fixture" }, member: { id: "worksheet-caregiver", role: role() }, children: [child] };
  if (url === "/children") return [child];
  if (url === "/children/grade-confirmations") return { items: [], can_confirm: false };
  if (url.includes("/notifications/")) return { supported: false, templates: [] };
  if (url.endsWith("/subjects")) return [];
  if (url.endsWith("/current")) return { eligibility: "recent_new", task: null, proposal: null };
  if (url.endsWith("/dashboard")) {
    const count = finished() || emptyToday() ? 0 : 3;
    const sessions = count ? [{ id: "session-fraction", subject_id: "math", subject_name: "数学",
      title: "数学复习", estimated_minutes: 9, items: [item] }] : [];
    return { day, todo_count: count, required_todo_count: count, estimated_minutes: count ? 9 : 0,
      review_worksheet_enabled: true, todo_groups: [],
      review_selection: { day, plan_id: plan, selected_count: count, planned_count: emptyToday() ? 0 : 3,
        selected_minutes: count ? 9 : 0, today_feedback_count: finished() ? 3 : 0, sessions },
      daily_tasks: { day, items: [], total_count: 0, remaining_count: 0 }, daily_summary: { record_count: 0, subjects: [] },
      activity_suggestions: [], schedule_items: [], activity_remaining_count: 0, next_review: day };
  }
  if (url.includes("/review-worksheets/today")) {
    calls.push({ method, url, payload: options.data });
    if (scene === "loading" && url.includes("include_questions=true")) {
      return new Promise((resolve) => {
        finishLoading = () => resolve({ day, plan_id: plan, state: "empty", question_count: 0,
          eligible_count: 0, available_retry: false, search_status: "not_requested", questions: [] });
      });
    }
    if (scene === "unavailable") throw apiError(409, "review_worksheet_day_changed");
    if (scene === "unauthenticated") throw apiError(401, "unauthenticated");
    if (scene === "read-error") throw apiError(503, "unavailable");
    const state = pending() ? "running" : failed() ? "failed" : scene === "empty" ? "empty" : "succeeded";
    const search = scene === "no-search" ? "unavailable" : "used";
    const details = state === "succeeded" && url.includes("include_questions=true");
    return { day, plan_id: plan, state, question_count: state === "succeeded" ? 3 : 0,
      eligible_count: state === "empty" ? 0 : 5, available_retry: failed() && scene !== "terminal",
      failed_attempt: failed() ? 2 : null, search_status: state === "succeeded" ? search : "not_requested",
      questions: details ? questions.map((question) => ({ ...question, source: search === "used" ? question.source : null })) : [] };
  }
  throw apiError(404, "fixture_route_unmatched");
}

module.exports = { request, newIdempotencyKey: () => "synthetic-worksheet", removePreview() {},
  worksheetScene(next) { if (finishLoading) finishLoading(); finishLoading = null; scene = next; calls = []; return { child, day, plan, role: role() }; },
  worksheetCalls: () => calls };
