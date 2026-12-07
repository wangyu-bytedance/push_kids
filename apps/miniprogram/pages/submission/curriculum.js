const STATUS_LABELS = new Map([
  ["textbook", "已匹配教材"], ["grade_reference", "同年级参考"],
  ["general_reference", "通用参考"], ["unverified", "教材待核对"]
]);
const FIELDS = [
  { key: "summary", label: "知识点总结", limit: 120 },
  { key: "extension", label: "拓展", limit: 200 },
  { key: "prompt", label: "接着可以", limit: 75 }
];
const SOURCE_SUPPORT = { summary: "知识点总结", extension: "拓展", both: "知识点总结与拓展" };

function noteView(note, targetName) {
  const statusLabel = STATUS_LABELS.get(note.status);
  if (!statusLabel || !note.id) return undefined;
  const available = note.status !== "unverified";
  return {
    id: note.id, statusLabel, targetName, available, open: false,
    hidden: false, removed: false, edited: !!note.edited, changed: false, editFields: null,
    fields: available ? FIELDS.map((field) => ({ ...field, value: note[field.key] || "" })) : [],
    hasSources: available && !!note.sources?.length,
    sources: available ? (note.sources || []).map((source) => ({
      title: source.title,
      url: source.url,
      kind: source.kind === "textbook" ? "教材" : "参考",
      metadata: [source.book, source.edition, source.volume, source.unit, SOURCE_SUPPORT[source.support]]
        .filter(Boolean).join(" · ")
    })) : [],
    sourceHeading: note.status === "textbook" ? "教材出处" : "参考出处"
  };
}

function normalizedName(value) {
  // Keep matching aligned with knowledge.normalization.normalize_knowledge_name on the server.
  const compact = value.normalize("NFKC").trim().toLowerCase().replace(/[\s\u001c-\u001f\u0085，。！？、；：,.!?;:（）()[\]]+/g, "");
  return Array.from(compact).slice(0, 140).join("");
}

function pointIdentity(point) {
  return [normalizedName(point.name || ""), (point.subject_name || "").trim(),
    (point.category || "").trim(), point.display_kind || point.kind || "new", point.existing_knowledge_id || ""];
}

function attachPointNotes(points, notes) {
  const byIndex = new Map(notes.map((note) => [note.knowledge_index, note]));
  points.forEach((point, index) => {
    const note = byIndex.get(index);
    const curriculum = note && noteView(note, point.name);
    if (curriculum) point.curriculum = { ...curriculum, identity: pointIdentity(point) };
  });
}

function attachReviewNotes(matches, notes) {
  const byReview = new Map(notes.filter((note) => note.review_id).map((note) => [note.review_id, note]));
  const byKnowledge = new Map(notes.filter((note) => note.knowledge_id && !note.review_id && !Number.isInteger(note.knowledge_index))
    .map((note) => [note.knowledge_id, note]));
  matches.forEach((match) => {
    const note = match.review_id ? byReview.get(match.review_id) : byKnowledge.get(match.knowledge_id);
    const curriculum = note && noteView(note, match.knowledge_name);
    if (curriculum) match.curriculum = curriculum;
  });
}

function refreshPointNote(point) {
  const note = point.curriculum;
  if (note) {
    const hidden = pointIdentity(point).some((value, index) => value !== note.identity[index]);
    if (hidden !== note.hidden || point.name !== note.targetName) {
      point.curriculum = { ...note, hidden, targetName: point.name };
    }
  }
  return point;
}

function curriculumChanges(rows) {
  return rows.flatMap(({ curriculum: note }) => {
    if (!note || note.hidden) return [];
    if (note.removed) return [{ id: note.id, action: "remove" }];
    const preview = note.editFields ? finish(note) : note;
    if (!preview.changed) return [];
    const values = Object.fromEntries(preview.fields.map(({ key, value }) => [key, value]));
    return [{ id: note.id, action: "edit", ...values }];
  });
}

function expand(note) {
  return note.available && !note.removed ? { open: !note.open } : null;
}

function edit(note) {
  return note.available && note.open && !note.removed ? { editFields: note.fields } : null;
}

function editInput(note, { field }, value) {
  if (!note.editFields) return null;
  return { editFields: note.editFields.map((item) => item.key === field
    ? { ...item, value: Array.from(value).slice(0, item.limit).join("") } : item) };
}

function finish(note) {
  if (!note.editFields) return null;
  const fields = note.editFields.map((item) => ({ ...item, value: item.value.trim() }));
  const changed = note.changed || fields.some((item, index) => item.value !== note.fields[index].value);
  return { fields, edited: note.edited || changed, changed, editFields: null };
}

// Notes stay on their displayed row. Find the live path from the server ID at gesture time,
// so queued events after removing a point cannot modify a different point at its old index.
function findNote(page, id) {
  const { editing, proposal, detailView } = page.data;
  const sections = editing && proposal
    ? [["proposal.knowledge_points", proposal.knowledge_points], ["proposal.todo_matches", proposal.todo_matches]]
    : detailView && page.data.submission && page.data.submission.state === "confirmed"
      ? [["detailView.knowledge", detailView.knowledge], ["detailView.curriculumReviews", detailView.curriculumReviews]] : [];
  for (const [path, rows] of sections) {
    const index = rows.findIndex(({ curriculum }) => curriculum && !curriculum.hidden && curriculum.id === id);
    if (index !== -1) return { path: `${path}[${index}]`, row: rows[index], note: rows[index].curriculum };
  }
  return null;
}

function updateNote(page, event, update, write = false) {
  if (write && (!page.data.editing || page.data.saving)) return;
  const dataset = event.currentTarget.dataset;
  const target = findNote(page, dataset.id);
  if (!target) return;
  const changes = update(target.note, dataset, event.detail && event.detail.value);
  if (changes) page.setData({ [target.path]: { ...target.row, curriculum: { ...target.note, ...changes } } });
}

const methods = {
  toggleCurriculum(event) { updateNote(this, event, expand); },
  editCurriculum(event) { updateNote(this, event, edit, true); },
  inputCurriculum(event) { updateNote(this, event, editInput, true); },
  finishCurriculum(event) { updateNote(this, event, finish, true); },
  cancelCurriculum(event) { updateNote(this, event, () => ({ editFields: null }), true); },
  removeCurriculum(event) {
    updateNote(this, event, (note) => note.editFields ? { removed: true, editFields: null } : null, true);
  },
  restoreCurriculum(event) {
    updateNote(this, event, (note) => note.removed ? { removed: false, open: true } : null, true);
  },
  copyCurriculumSource(event) {
    const { id, source } = event.currentTarget.dataset;
    const target = findNote(this, id);
    const citation = target && target.note.open && !target.note.removed && target.note.sources[Number(source)];
    if (!citation || !/^https:\/\//i.test(citation.url)) return;
    const fallback = () => updateNote(this, event, () => ({ copyFallback: citation.url }));
    if (typeof wx.setClipboardData !== "function") return fallback();
    wx.setClipboardData({ data: citation.url, showToast: false, fail: fallback,
      success: () => wx.showToast({ title: "已复制链接", icon: "success" }) });
  }
};

module.exports = { noteView, attachPointNotes, attachReviewNotes, refreshPointNote, curriculumChanges, methods };
