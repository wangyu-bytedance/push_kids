// Offline native presentation fixtures. Synthetic facts; no API, storage or image generation.
// The runner injects the current registry theme, then synchronizes settings overlay visibility.
const child = { id: "synthetic-child", name: "小满", label: "小满", avatar: "满",
  active: true, grade: "小学一年级", gradeLabel: "小学一年级", daily_budget_minutes: 15 };
const subjects = ["语文", "数学", "英语"].map((name, index) => ({
  id: `synthetic-subject-${index}`, name, kind: "learning", active: true
}));
const custom = { id: "synthetic-custom", name: "自然观察", kind: "learning", active: true,
  custom: true, canRemove: true, curriculumSummary: "未设置教材 · 上学期" };
const options = ["人教版", "苏教版"].map((label, index) => ({
  option_id: String(index + 1).repeat(64), label, subject: "数学", edition_name: label,
  explicit_revision: null, starting_grade: null, available_volumes: ["上册", "下册"],
  source_edition_ids: [`synthetic-${index}-upper`, `synthetic-${index}-lower`]
}));
const academic = { school_year: 2026, term: "上学期", default_volume: "上册",
  policy_revision: "shanghai-term-20261212-01", as_of: "2026-12-12" };
const base = {
  loading: false, error: "", children: [child], childId: child.id, childIndex: 0,
  multiChild: false, archivedChildren: [], canWrite: true, isManager: true,
  subjects: [...subjects, custom],
  baseLearning: subjects.map(subject => ({ name: subject.name, subject, selected: true,
    curriculumSummary: `${subject.name === "数学" ? "人教版" : "未设置教材"} · 上学期${subject.name === "数学" ? " · 上册" : ""}` })),
  addedLearning: [custom], addedActivities: [], dailyTasks: [], travelArrangements: [],
  gradeConfirmation: null, gradeConfirmationVisible: false, showThemePicker: false,
  showChildSheet: false, showDailyTaskForm: false, showDailyTaskCatalog: false,
  showCatalog: false, showSchedule: false, showTravelEditor: false,
  showSubjectManager: false, managedSubject: null, subjectBusy: false,
  subjectConfirming: false, subjectError: "",
  curriculumOpen: false, curriculumLoading: false, curriculumSaving: false,
  curriculumError: "", curriculumNotice: "", curriculumConflict: false,
  curriculumLoaded: false, curriculumRevision: 4, curriculumSubject: null,
  curriculumOptions: [], curriculumSelected: -1, curriculumDraftLabel: "",
  curriculumCatalogRevision: "", curriculumCatalogReady: false, curriculumStatus: "",
  curriculumSaved: "", curriculumLegacy: false,
  curriculumAcademic: academic, curriculumAcademicText: "2026—2027学年 · 上学期",
  curriculumSummaryError: ""
};
const book = {
  curriculumOpen: true, curriculumLoaded: true, curriculumSubject: { id: subjects[1].id, name: "数学" },
  curriculumOptions: options, curriculumSelected: 0, curriculumDraftLabel: options[0].label,
  curriculumCatalogRevision: "synthetic-catalog-20261212", curriculumCatalogReady: true,
  curriculumStatus: "ok", curriculumSaved: "人教版"
};
const manager = {
  showSubjectManager: true, managedSubject: { id: subjects[1].id, name: "数学", selected: true,
    childId: child.id, origin: "#subject-base-1" }
};
const longLabel = "用于原生换行验收的较长教材版本名称 · 2024年出版修订 · 配套课程实验教材";
const variants = {
  "settings-empty-writer": { children: [], childId: "", subjects: [], baseLearning: [], addedLearning: [] },
  "settings-empty-viewer": { children: [], childId: "", subjects: [], baseLearning: [], addedLearning: [], canWrite: false, isManager: false },
  "settings-empty-archived": { children: [], childId: "", subjects: [], baseLearning: [], addedLearning: [], archivedChildren: [{ ...child, active: false }] },
  "settings-empty-recovery": { children: [], childId: "", subjects: [], baseLearning: [], addedLearning: [],
    error: "设置暂时没有完整加载，请稍后重试。", themePersistFailed: true,
    archivedChildren: [{ ...child, label: "用于原生长文案换行验收的已归档学习档案名称与历史记录" }] },
  "settings-empty-loading": { children: [], childId: "", subjects: [], baseLearning: [], addedLearning: [], loading: true },
  "settings-configured": {},
  "settings-unconfigured": { baseLearning: base.baseLearning.map(item => ({ ...item,
    curriculumSummary: "未设置教材 · 上学期" })) },
  "settings-long-version": { baseLearning: base.baseLearning.map(item => item.name === "数学"
    ? { ...item, curriculumSummary: `${longLabel} · 上学期 · 当前册待核对` } : item) },
  "settings-book-ready": book,
  "settings-book-loading": { ...book, curriculumLoading: true, curriculumLoaded: false,
    curriculumOptions: [], curriculumSelected: -1, curriculumDraftLabel: "",
    curriculumCatalogReady: false, curriculumCatalogRevision: "", curriculumStatus: "" },
  "settings-book-empty": { ...book, curriculumOptions: [], curriculumSelected: -1,
    curriculumDraftLabel: "", curriculumSaved: "" },
  "settings-book-legacy": { ...book, curriculumSelected: -1, curriculumDraftLabel: "",
    curriculumSaved: "家长自编教材 · 旧版 · 一年级 · 旧册 · 原学期", curriculumLegacy: true },
  "settings-book-error": { ...book, curriculumOptions: [], curriculumSelected: -1,
    curriculumDraftLabel: "", curriculumCatalogReady: false, curriculumCatalogRevision: "",
    curriculumStatus: "error", curriculumLegacy: true, curriculumError: "教材目录暂时不可用，请重试。" },
  "settings-book-conflict": { ...book, curriculumConflict: true,
    curriculumSaved: "家人更新的教材版本", curriculumError: "配置已更新，请查看最新配置后再保存。" },
  "settings-book-viewer": { ...book, canWrite: false, isManager: false },
  "settings-book-saving": { ...book, curriculumSaving: true },
  "settings-manager-ready": manager,
  "settings-manager-long": { ...manager, managedSubject: { ...manager.managedSubject,
    name: "用于原生换行验收的较长科目名称与自然观察综合探索课程" } },
  "settings-manager-error": { ...manager, subjectError: "暂时没能移出，请重试。" },
  // Only the underlying sheet is represented. The OS confirmation is not a WXML node.
  "settings-manager-confirming": { ...manager, subjectConfirming: true },
  "settings-manager-add": { ...manager, managedSubject: { ...manager.managedSubject,
    id: subjects[2].id, name: "英语", selected: false, origin: "#subject-base-2" },
    subjects: base.subjects.map(subject => subject.id === subjects[2].id ? { ...subject, active: false } : subject),
    baseLearning: base.baseLearning.map(item => item.name === "英语"
      ? { ...item, selected: false, subject: { ...item.subject, active: false }, curriculumSummary: "未加入" } : item) }
};
const scenes = Object.keys(variants);

function fixture(name) {
  if (!Object.hasOwn(variants, name)) throw new RangeError(`Unknown settings interaction fixture: ${name}`);
  const data = { ...base, ...variants[name] };
  const expected = {
    ".subject-list .act-row": data.baseLearning.length + data.addedLearning.length,
    ".curriculum-entry": data.baseLearning.filter(item => item.selected).length + data.addedLearning.length
  };
  if (name.startsWith("settings-empty-")) {
    Object.assign(expected, { ".subject-list .act-row": 0, ".curriculum-entry": 0,
      ".settings-start": Number(!data.loading), ".settings-start-action": Number(!data.loading && data.canWrite),
      ".settings-empty-links .rowitem": data.loading ? 0 : 3 + data.archivedChildren.length,
      ".settings-archived": Number(!data.loading && data.archivedChildren.length > 0),
      ".diary-entry": Number(!data.loading),
      ".theme-preference-notice": Number(Boolean(data.themePersistFailed)),
      ".pk-empty": 0 });
  }
  if (data.curriculumOpen) {
    Object.assign(expected, { ".curriculum-sheet": 1, ".curriculum-close": 1,
      ".curriculum-picker": Number(data.curriculumCatalogReady && data.curriculumOptions.length > 0),
      ".curriculum-foot .curriculum-action": data.canWrite ? 2 : 1,
      ".curriculum-sheet .curriculum-action": 1 + Number(data.canWrite) + Number(Boolean(data.curriculumConflict || data.curriculumError)) });
  }
  if (data.showSubjectManager) {
    Object.assign(expected, { ".subject-sheet": 1, ".subject-close": 1,
      ".subject-foot .btn": 2, ".subject-sheet .subject-change": 2 });
    if (data.managedSubject.selected) expected[".subject-foot .danger"] = 1;
  }
  return JSON.parse(JSON.stringify({ name, route: "pages/settings/index", category: "interaction", data, expected }));
}

module.exports = { scenes, fixture };
