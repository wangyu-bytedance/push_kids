const roles = {
  student_answer:"孩子原答", working:"原过程", teacher_annotation:"教师批注",
  correction:"图上订正", reference_answer:"卷面答案", ai_reference:"AI 独立参考",
  diagram:"题图", parent_note:"家长备注"
};
const absent = { student_answer:"未填写", working:"未写出", reference_answer:"未印出" };
const outcomes = { saved:"已收录", needs_review:"待核对", missing_material:"待补图", excluded:"未收录" };
const verdicts = { correct:"正确", incorrect:"有误", uncertain:"待核对", not_checked:"未单独判题", legacy_unknown:"未知" };
const basis = { parent_designated:"家长指定", teacher_marked:"老师错标", assisted:"AI 核对 · 家长已授权" };
const sourceRoles = { student_answer:"answer", teacher_annotation:"annotation", reference_answer:"reference" };

function fieldSource(field,item,refs) {
  const role = field.author === "parent" ? "parent_edit" : sourceRoles[field.role] || field.role;
  const labels = field.source_ids.map(id=>{
    const ref=refs.get(id);
    if (ref?.question_id === item.question_id && ref.role === role) {
      if (ref.coordinate_space === "text") return "文字";
      if (ref.coordinate_space === "parent_text") return "家长编辑";
      if (ref.coordinate_space === "uploaded_1000" && ref.media_id && ref.page_ordinal >= 1 && ref.page_ordinal <= 9)
        return "第 "+ref.page_ordinal+" 张";
    }
    throw new Error("题目来源已更新，请刷新");
  });
  return labels.length ? [...new Set(labels),item.display_locator].filter(Boolean).join(" · ") : "";
}

// A FieldValue has no question id. Capture the active observation before each read.
function observation(item, loads) {
  const fields = [];
  let firstError = null;
  for (const role of Object.keys(roles)) {
    if (!item.field_roles.includes(role)) continue;
    const matches = loads.filter(r=>r.owner === item && r.role === role && r.field.role === role);
    if (matches.length !== 1) continue;
    const { value, source_ids, author } = matches[0].field;
    const present = value.status === "present";
    const text = present ? value.text : value.status === "not_present" ? absent[role] || "未见" :
      value.status === "uncertain" ? "待核对" : "未知";
    fields.push({ role, label:roles[role], text, status:value.status, source:matches[0].source || "", author });
    const error = item.first_error;
    if (role === "working" && author === "material" && present && error && !item.inherited_from &&
        item.process_verdict !== "not_present" && item.question_id === error.question_id &&
        source_ids.includes(error.source_id) &&
        text.includes(error.quote)) firstError = error;
  }
  const saved = item.outcome === "saved";
  return { fields, firstError, answer:item.answer_verdict, process:item.process_verdict,
    basis:item.issue === "parent_decision" ? "家长确认" : basis[item.source_mode] || "未知",
    answerLabel:item.answer_verdict === "not_present" ? "未填写" : verdicts[item.answer_verdict] || "未知",
    processLabel:item.process_verdict === "not_present" ? "没有可核对的步骤" : verdicts[item.process_verdict] || "未知",
    correction:!saved ? null : item.corrected_at ? "已订正" : item.legacy ? "未知" : "尚未标记",
    review:saved ? ({ pending_review:"待复习", recorded:"录入" })[item.review_state] || null : null };
}

function receipt(page) {
  return {
    counts:Object.keys(outcomes).map(key=>({label:outcomes[key],count:page.counts[key]})),
    rows:page.items.map(row=>({ ...row,label:outcomes[row.outcome] }))
  };
}

function decision(page, row, choice, subject) {
  if (!page.items.includes(row)) return null;
  if (subject === undefined) subject = ["resolved","parent"].includes(row.subject_resolution) ? row.subject_id : null;
  if (choice === "wrong") {
    if (!subject || !["needs_review","excluded"].includes(row.outcome)) return null;
  } else if (choice !== "correct" || row.outcome !== "needs_review") return null;
  return { expected_revision:row.decision_revision, expected_input_revision:page.revision,
    question_id:row.question_id, decision:choice, subject_id:subject };
}

// Capture at render. A later poll must never replace the parent's preconditions.
function cancelForView(item, stamp, caps) {
  const batch = item?.batch_id;
  const eligible = (view, access)=>access?.contract_revision === "EDU-CONTRACTS-03" &&
    access.writable === true && access.mistake === true && view?.intake_kind === "mistake" &&
    view.batch_id === batch && ["uploading","queued","processing","ready","partial"].includes(view.phase);
  if (typeof stamp !== "string" || !stamp || !batch || !eligible(item,caps)) return null;
  if (item.revision < 1 || item.cancel_revision === 2147483647) return null;
  const keys = ["revision","proposal_revision","decision_revision","cancel_revision"];
  const body = {};
  for (const key of keys) {
    const n = item[key];
    if (!Number.isInteger(n) || n < 0 || n > 2147483647) return null;
    body["expected_"+key] = n;
  }
  Object.freeze(body);
  return (active,current,access)=>stamp === current && eligible(active,access) &&
    keys.every(key=>body["expected_"+key] === active[key]) ? body : null;
}

async function mistakeAccess(child) {
  const api = require("../../utils/api");
  if (!api.education) return null;
  try {
    const caps = await api.education(child,"/capabilities");
    return caps?.mistake === true ? caps : null;
  } catch (error) {
    if (error.statusCode !== 404) throw error;
    return null;
  }
}

async function readSaved(child, path, id, valid) {
  const api = require("../../utils/api");
  const [row,access] = await Promise.all([
    api.request(path+(id ? "?attempt="+encodeURIComponent(id) : "")), mistakeAccess(child)
  ]);
  if (!valid()) return null;
  if (child !== row.child_id || path !== "/mistakes/"+encodeURIComponent(row.id) ||
      (id && id !== row.attempt_id)) throw new Error("作答已更新，请刷新");
  if (!access) return row;
  const attempt = row.attempt_id;
  const base = path+"/attempts/"+encodeURIComponent(attempt);
  const item = await api.education(child,base);
  if (!valid()) return null;
  if (item.attempt_id !== attempt || item.mistake_id !== row.id || item.outcome !== "saved")
    throw new Error("作答已更新，请刷新");
  if (item.legacy) return row;
  if (item.question_revision !== row.revision || !Number.isInteger(item.attempt_revision) || item.attempt_revision < 1)
    throw new Error("作答已更新，请刷新");
  const requested = Object.keys(roles).filter(role=>item.field_roles.includes(role));
  const [sources,links,...fields] = await Promise.all(["sources","links",...requested.map(r=>"fields/"+r)]
    .map(part=>api.education(child,base+"/"+part)));
  if (!valid()) return null;
  const refs=new Map(sources.items.map(r=>[r.source_id,r]));
  if (sources.next_cursor || links.next_cursor || refs.size !== sources.items.length ||
      fields.some((field,i)=>field.role !== requested[i])) throw new Error("作答信息不完整，请刷新");
  const loads=fields.map(field=>({owner:item,role:field.role,field,source:fieldSource(field,item,refs)}));
  const observed = { ...observation(item,loads), attempt, mistake:item.mistake_id,
    questionRevision:item.question_revision, revision:item.attempt_revision, writable:access.writable === true };
  return {...row,observed,can_decide:false,links:links.items.map(l=>({...l,point:l.point_name}))};
}

module.exports = { observation, receipt, decision, cancelForView, mistakeAccess, readSaved };
