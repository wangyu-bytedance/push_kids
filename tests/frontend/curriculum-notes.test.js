const test = require("node:test");
const assert = require("node:assert/strict");
const { loadPage } = require("./harness");

const source = {
  title: "小学语文拼音单元修订研究", url: "https://www.pep.com.cn/textbook.pdf", kind: "textbook",
  book: "统编教材语文", edition: null, volume: "上册", unit: "汉语拼音", support: "summary"
};
const note = (id, extra) => ({
  id, status: "textbook", summary: "辨读 ai、ei、ui。", extension: "对照声母与韵母。", prompt: "读一读。", sources: [source], ...extra
});
const point = (name) => ({ name, category: "拼音", subject_name: "语文" });
const action = (dataset, value) => ({ currentTarget: { dataset }, detail: { value } });

function pending(notes) {
  return {
    id: "sid", child_id: "child", state: "pending_confirmation", source: "text",
    occurred_at: "2026-11-14T10:00:00Z", curriculum_notes: notes,
    proposal: {
      summary: "练习韵母辨读", subject_name: "语文", subject_kind: "learning",
      knowledge_points: [point("第一项"), point("复韵母 ai、ei、ui")],
      todo_matches: [{ knowledge_id: "known", knowledge_name: "韵母对照", subject_name: "语文", match_kind: "history_item" }]
    }
  };
}

function fixture(entry, submission, options = {}) {
  const writes = [];
  const loaded = loadPage(entry, async (path, requestOptions) => {
    if (path.endsWith("/subjects")) return [
      { id: "chn", name: "语文", kind: "learning" }, { id: "math", name: "数学", kind: "learning" }
    ];
    if (path.endsWith("/confirm")) {
      writes.push(JSON.parse(JSON.stringify(requestOptions.data)));
      return options.confirm?.(writes.length);
    }
    if (path.endsWith("/reviews")) return { items: [] };
    if (path.includes("/history/")) return options.history || { record: null, knowledge: [] };
    return submission;
  }, options);
  loaded.page.data.id = "sid";
  return { ...loaded, writes };
}

test("both editable hosts preserve note identity through draft row removal and do not submit view metadata", async () => {
  for (const entry of ["pages/submission/confirm.js", "pages/record-detail/index.js"]) {
    const { page, writes } = fixture(entry, pending([
      note("first", { knowledge_index: 0 }), note("target", { knowledge_index: 1 }),
      note("review", { knowledge_id: "known", status: "unverified", summary: null, sources: null })
    ]));
    await page.load();
    assert.equal(page.data.proposal.knowledge_points[1].curriculum?.id, "target");
    assert.equal(page.data.hasReviewMatches, true);
    assert.equal(page.data.proposal.todo_matches[0].curriculum?.statusLabel, "教材待核对");
    page.toggleCurriculum(action({ id: "target" }));
    assert.equal(page.data.proposal.knowledge_points[1].curriculum.open, true);
    assert.equal(page.data.proposal.knowledge_points[0].curriculum.open, false);
    page.removePoint(action({ index: 0 }));
    page.editCurriculum(action({ id: "target" }));
    page.inputCurriculum(action({ id: "target", field: "summary" }, "家长补充了读音。"));
    page.finishCurriculum(action({ id: "target" }));
    await page.confirmDraft();
    assert.deepEqual(writes[0].curriculum_changes, [{
      id: "target", action: "edit", summary: "家长补充了读音。", extension: "对照声母与韵母。", prompt: "读一读。"
    }]);
    assert.equal(writes[0].proposal.knowledge_points[0].name, "复韵母 ai、ei、ui");
    assert.equal("curriculum" in writes[0].proposal.knowledge_points[0], false);
    assert.equal("curriculum" in writes[0].proposal.todo_matches[0], false);
  }
});

test("a packed twenty-target confirmation fits the 100 KB body budget with edits and evidence intact", async (context) => {
  const submission = pending([]);
  const evidence = Array.from({ length: 9 }, (_, index) => ({
    source: "image", image_index: index + 1, detail: `图${index + 1}`.padEnd(92, "学")
  }));
  submission.proposal.knowledge_points = Array.from({ length: 20 }, (_, index) => ({
    ...point(`课堂知识 ${index + 1}`), direct_evidence: evidence, review_method: "主动回忆", estimated_minutes: 3,
    confidence: "high", context_used: []
  }));
  submission.proposal.todo_matches = [];
  submission.curriculum_notes = submission.proposal.knowledge_points.map((_, index) => note(`note-${index}`, { knowledge_index: index }));

  const { page, writes } = fixture("pages/submission/confirm.js", submission);
  await page.load();
  for (const { id } of submission.curriculum_notes) {
    page.toggleCurriculum(action({ id }));
    page.editCurriculum(action({ id }));
    for (const [field, limit] of [["summary", 120], ["extension", 200], ["prompt", 75]]) {
      page.inputCurriculum(action({ id, field }, "𠮷".repeat(limit)));
    }
    page.finishCurriculum(action({ id }));
  }
  await page.confirmDraft();

  const request = writes[0];
  const bytes = Buffer.byteLength(JSON.stringify(request), "utf8");
  assert.ok(bytes <= 100_000, `confirmation body is ${bytes} bytes`);
  context.diagnostic(`confirmation body: ${bytes} bytes`);
  assert.equal(request.curriculum_changes.length, 20);
  assert.equal(request.proposal.knowledge_points.length, 20);
  assert.deepEqual(request.proposal.knowledge_points[19].direct_evidence, evidence);
  for (const row of request.proposal.knowledge_points) {
    assert.equal("evidence_labels" in row || "evidence_text" in row || "curriculum" in row, false);
  }
});

test("failed save preserves collapse state and Unicode edits; remove can be undone before submitting", async () => {
  const { page, writes } = fixture("pages/submission/confirm.js", pending([note("target", { knowledge_index: 1 })]), {
    confirm(attempt) {
      if (attempt > 1) return;
      throw Object.assign(new Error("复习冲突，请重试"), { statusCode: 409 });
    }
  });
  await page.load();
  page.toggleCurriculum(action({ id: "target" }));
  page.editCurriculum(action({ id: "target" }));
  page.inputCurriculum(action({ id: "target", field: "summary" }, "𠮷".repeat(121)));
  page.inputCurriculum(action({ id: "target", field: "sources" }, "改写来源"));
  page.finishCurriculum(action({ id: "target" }));
  page.editCurriculum(action({ id: "target" }));
  page.removeCurriculum(action({ id: "target" }));
  page.restoreCurriculum(action({ id: "target" }));
  await page.confirmDraft();
  const draftNote = page.data.proposal.knowledge_points[1].curriculum;
  assert.equal(draftNote.open, true);
  assert.equal(draftNote.sources[0].title, source.title);
  assert.equal(draftNote.sources[0].metadata, "统编教材语文 · 上册 · 汉语拼音 · 知识点总结");
  assert.match(page.data.saveError, /重试/);
  assert.equal(writes[0].curriculum_changes[0].summary, "𠮷".repeat(120));
  await page.confirmDraft();
  assert.deepEqual(writes[0], writes[1]);
});

test("subject or type changes and review unlink do not carry over associated notes; explicit removal writes its ID", async () => {
  const { page, writes } = fixture("pages/submission/confirm.js", pending([
    note("subject", { knowledge_index: 0 }), note("type", { knowledge_index: 1 }),
    note("review", { knowledge_id: "known" })
  ]));
  await page.load();
  await page.movePointSubject(action({ index: 0 }, 1));
  page.setPoint(action({ index: 1, field: "category" }, "复习"));
  page.unlinkReviewMatch(action({ index: 0 }));
  assert.ok(page.data.proposal.knowledge_points.every((row) => !row.curriculum || row.curriculum.hidden));
  await page.confirmDraft();
  assert.equal("curriculum_changes" in writes[0], false);

  const fresh = fixture("pages/submission/confirm.js", pending([note("target", { knowledge_index: 1 })]));
  await fresh.page.load();
  fresh.page.toggleCurriculum(action({ id: "target" }));
  fresh.page.editCurriculum(action({ id: "target" }));
  fresh.page.removeCurriculum(action({ id: "target" }));
  await fresh.page.confirmDraft();
  assert.deepEqual(fresh.writes[0].curriculum_changes, [{ id: "target", action: "remove" }]);
});

test("normalized edits keep the association, saving guards write actions, and manual drafts ignore notes", async () => {
  let release;
  const { page, writes } = fixture("pages/submission/confirm.js", pending([note("target", { knowledge_index: 1 })]), {
    confirm() { return new Promise((resolve) => { release = resolve; }); }
  });
  await page.load();
  page.setPoint(action({ index: 1, field: "name" }, "复韵母　ＡＩ、ＥＩ、ＵＩ"));
  assert.equal(page.data.proposal.knowledge_points[1].curriculum.hidden, false);
  page.toggleCurriculum(action({ id: "target" }));
  page.editCurriculum(action({ id: "target" }));
  page.inputCurriculum(action({ id: "target", field: "prompt" }, "读完后试着比较声调。"));
  const saved = page.confirmDraft();
  assert.equal(page.data.saving, true);
  page.inputCurriculum(action({ id: "target", field: "prompt" }, "不应接受的编辑"));
  page.removePoint(action({ index: 1 }));
  page.removeCurriculum(action({ id: "target" }));
  assert.equal(page.data.proposal.knowledge_points[1].curriculum.editFields[2].value, "读完后试着比较声调。");
  assert.equal(writes[0].curriculum_changes[0].prompt, "读完后试着比较声调。");
  release();
  await saved;

  const manual = fixture("pages/submission/confirm.js", pending([note("target", { knowledge_index: 0 })]));
  manual.page.data.manual = true;
  await manual.page.load();
  assert.equal(manual.page.data.proposal.knowledge_points[0].curriculum, undefined);
  assert.equal(manual.page.data.hasReviewMatches, false);
});

test("confirmed notes attach to visible knowledge, including review-only history, and restrict copying to scoped source rows", async () => {
  const copied = [];
  const toasts = [];
  const { page } = fixture("pages/record-detail/index.js", { ...pending(null), state: "confirmed" }, {
    globalData: { currentMember: { role: "viewer" } },
    history: {
      record: { id: "record", subject_name: "语文", subject_kind: "learning" },
      knowledge: [{ ...point("原知识"), id: "knowledge" }, { ...point("旧记录"), id: "legacy" }],
      curriculum_notes: [
        note("matched", { record_id: "record", knowledge_id: "knowledge", edited: true }),
        note("missing", { record_id: "record", knowledge_id: "deleted" }),
        note("review", { knowledge_id: "known", review_id: "review-id", name: "复习韵母", subject_name: "语文" })
      ]
    },
    wx: {
      setClipboardData({ data, success }) { copied.push(data); success(); },
      showToast({ title }) { toasts.push(title); }
    }
  });
  await page.load();
  assert.equal(page.data.editing, false);
  assert.equal(page.data.detailView.knowledge[0].curriculum?.edited, true);
  assert.equal(page.data.detailView.knowledge[1].curriculum, undefined);
  assert.equal(page.data.detailView.curriculumReviews.map((row) => row.name).join(","), "复习韵母");
  page.toggleCurriculum(action({ id: "matched" }));
  page.editCurriculum(action({ id: "matched" }));
  assert.equal(page.data.detailView.knowledge[0].curriculum.editFields, null);
  page.copyCurriculumSource(action({ id: "matched", source: 0, url: "https://untrusted.invalid/" }));
  page.copyCurriculumSource(action({ id: "missing", source: 0 }));
  assert.deepEqual(copied, [source.url]);
  assert.deepEqual(toasts, ["已复制链接"]);

  const reviewOnly = fixture("pages/record-detail/index.js", { ...pending(null), state: "confirmed" }, {
    history: { record: null, knowledge: [], curriculum_notes: [
      note("review", { review_id: "review-id", name: "单独复习", subject_name: "语文" })
    ] }
  });
  await reviewOnly.page.load();
  assert.equal(reviewOnly.page.data.detailView.hasRecord, false);
  assert.equal(reviewOnly.page.data.detailView.curriculumReviews[0].name, "单独复习");
});
