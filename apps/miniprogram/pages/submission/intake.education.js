const api = require("../../utils/api");
const v3 = cap => cap?.contract_revision === "EDU-CONTRACTS-03";
const clock = n => Number.isInteger(n) && n >= 0 && n <= 2147483647;

// Capture at display time. current() belongs to the host's actor/child/view generation.
function learningView(cap, batch, current) {
  if (!v3(cap) || cap.learning !== true || batch?.intake_kind !== "learning" || !current()) return null;
  const { batch_id, revision } = batch;
  const expected = {};
  for (const key of ["revision", "proposal_revision", "decision_revision", "cancel_revision"]) {
    if (!clock(batch[key])) return null;
    expected["expected_" + key] = batch[key];
  }
  if (!revision || !batch_id) return null;
  const pending = ["uploading", "queued", "processing", "partial", "ready"].includes(batch.phase) &&
    batch.cancel_revision < 2147483647;
  Object.freeze(expected);
  let cursor, refs = [], generation = 0, active = true;
  const visible = () => active && current();
  function invalidate() {
    active = false;
    refs = [];
    cursor = null;
    return null;
  }
  async function request(ticket, read, ...args) {
    try {
      return await read(...args);
    } catch (error) {
      if (!visible() || ticket !== generation) return null;
      invalidate();
      throw error;
    }
  }
  return {
    batchId: batch_id,
    cancel: () => pending && visible() && cap.writable === true ? expected : null,
    async page(read) {
      if (!visible() || cursor === null) return null;
      refs = [];
      const query = { revision, limit: 50 };
      if (cursor) query.cursor = cursor;
      const ticket = ++generation;
      const page = await request(ticket, read, batch_id, query);
      if (!visible() || ticket !== generation) return null;
      const { items, next_cursor } = page;
      if (!Array.isArray(items) || items.length > 50 ||
          !items.every(i => typeof i?.operation_id === "string" && /^[\w.:-]{8,100}$/.test(i.operation_id) &&
            clock(i.revision) && i.revision > 0) || new Set(items.map(i => i.operation_id)).size !== items.length ||
          (next_cursor !== null && (!items.length || typeof next_cursor !== "string" ||
            !next_cursor.trim() || next_cursor.length > 1500 || cursor === next_cursor))) return invalidate();
      refs = items.map(i => ({ ...i }));
      cursor = next_cursor;
      return page;
    },
    async receipt(key, read) {
      const ref = refs.find(i => i.operation_id === key);
      if (!visible() || !ref) return null;
      const ticket = ++generation;
      const value = await request(ticket, read, key);
      if (!visible() || ticket !== generation) return null;
      return Array.isArray(value?.items) && value.items.length > 0 && value.items.length <= 100 &&
        value.operation_id === key && value.revision === ref.revision &&
        value.state === ref.state ? value : invalidate();
    }
  };
}

const writable = cap => cap?.progress && cap.writable && (v3(cap) || cap.contract_revision === undefined);

function selectBackfill(cap, progress, page, mode, ids, chapter) {
  if (!writable(cap) || !progress.complete || progress.status !== "confirmed" || !page.complete ||
      progress.coverage_revision !== page.coverage_revision || !(page.eligible_count > 0) ||
      !Array.isArray(ids) || ids.length > 100 || new Set(ids).size !== ids.length ||
      !ids.every(id => typeof id === "string" && /^[A-Za-z0-9._:-]{1,36}$/.test(id))) return null;
  const scope = { mode };
  if (mode === "chapter") {
    if (typeof chapter !== "string" || !chapter.trim() || [...chapter].length > 100) return null;
    scope.chapter_id = chapter;
  } else if (chapter !== undefined) return null;
  if (mode === "items") {
    if (!ids.length || ids.length > page.eligible_count) return null;
    scope.candidate_ids = ids.slice();
  } else if (mode === "chapter" || mode === "all") {
    if (ids.length >= page.eligible_count) return null;
    if (ids.length) {
      if (!v3(cap)) return null;
      scope.mode += "_except";
      scope.excluded_candidate_ids = ids.slice().sort();
    }
  } else return null;
  return { expected_revision: progress.revision, snapshot: page.snapshot, scope };
}

function confirmBackfill(cap, selection, consent) {
  if (!writable(cap) || !selection || consent?.selection !== selection || consent.confirmed_learned !== true ||
      !consent.occurred_at || consent.count !== selection.next_count ||
      consent.count !== Math.min(100, selection.count)) return null;
  return { expected_revision: selection.revision, selection_token: selection.selection_token,
    range_digest: selection.range_digest, expected_progress_revision: selection.progress_revision,
    occurred_at: consent.occurred_at, confirmed_learned: true, review_opt_in: consent.review_opt_in === true };
}

const autoSaveAllowed = (cap, consent) => v3(cap) && cap.learning === true &&
  cap.writable === true && cap.auto_save === true && consent === true;
// Read only. Never retry an education request through the legacy intake API.
async function openLearning(child, id, current, flags) {
  if (!current() || typeof id !== "string" || !/^[\w.:-]{1,36}$/.test(id) || id === "." || id === "..") return null;
  const get = path => api.education(child, path);
  const cap = flags || await get("/capabilities");
  if (!current() || !v3(cap) || cap.learning !== true) return null;
  const path = "/batches/" + id;
  const batch = await get(path);
  if (!current() || batch.batch_id !== id) return null;
  const view = learningView(cap, batch, current);
  if (!view) return null;
  return {
    cap, batch: Object.freeze(batch), cancel: view.cancel,
    page: () => view.page((_, q) => get(path + "/receipts?revision=" + q.revision + "&limit=" + q.limit +
      (q.cursor ? "&cursor=" + encodeURIComponent(q.cursor) : ""))),
    receipt: key => view.receipt(key, op => get("/receipts/" + encodeURIComponent(op)))
  };
}

function shanghai(iso) {
  return iso ? new Date(Date.parse(iso)+28800000).toISOString().slice(0,16).replace("T"," ") : "";
}
function header(b) {
  return {phase:phases[b.phase],time:shanghai(b.occurred_at),created:shanghai(b.created_at),
    questions:b.question_count,processed:b.processed_units,
    remaining:b.continuation?.remaining_unknown || !Number.isInteger(b.remaining) ? null : b.remaining};
}
const { shanghaiDay, validDay } = require("../../utils/schedule-date");

const phases = { uploading:"照片待传完", queued:"等待识别", processing:"正在识别", partial:"部分待核对",
  ready:"待家长核对", failed:"识别未完成，可返回手动录入", cancelled:"已取消未决项", stale:"内容已更新", committed:"请核对保存结果" };
const receiptState = { processing:"正在保存", partial:"部分完成", committed:"保存完成", failed:"保存失败", cancelled:"已取消", reversed:"已撤销" };
const origin = {ai_personal:"AI 个人建议 · 未核实教材出处", textbook_verified:"教材已核实", standard_only:"标准参考", parent_manual:"家长填写"};
const next = cursor => cursor ? "&cursor=" + encodeURIComponent(cursor) : "";
const check = valid => { if (!valid) throw new Error("stale"); };
const ask = content => new Promise(resolve => wx.showModal({title:"请确认", content,
  success:r => resolve(r.confirm), fail:() => resolve(false)}));

function release(host) {
  clearTimeout(host.expiry);
  const path = host.media;
  host.media = "";
  if (path) api.removePreview(path);
}
function failure(page, h, error) {
  if (!h.current()) return;
  const {statusCode,code} = error;
  const denied = [401,403,404].includes(statusCode);
  const invalid = statusCode===422 && !h.pending;
  if (denied || invalid || !page.data.edu) {
    page.clearEducation(!denied && !invalid && code !== "capability_unavailable");
    page.setData({loading:false,error:invalid ? "列表已更新，请重新读取" : denied ? "材料不存在或无权查看" : code==="capability_unavailable" ? "此功能暂未开放" : "暂时无法读取，请重试"});
    return;
  }
  const retry = !!h.pending && error.message !== "stale" && !(statusCode < 500);
  if (!retry) {
    h.pending = null;
    h.selection = null;
  }
  const message = code === "capability_unavailable" ? "此操作暂未开放" :
    statusCode === 409 || error.message === "stale" ? "内容已更新，请重新核对" :
      retry ? "结果待核对，请按原请求重试" : "未能完成，请重试";
  h.show({message,retry,locked:!retry});
}
const lineState = {accepted:"已保存",needs_confirmation:"待确认",rejected:"未保存",stale:"已过期",pending:"等待保存",reversed:"已撤销"};
const reason = {parent_decision:"家长已取消",selection_conflict:"选择冲突",stale_revision:"版本已更新",
  missing_material:"缺少材料",source_changed:"原题已更新",consent_required:"需家长确认",duplicate_event:"已有记录"};

// The same operation can only advance pending lines or append a new backfill slice.
function verifyProgress(before, value, append) {
  check(before.operation_id===value.operation_id && before.payload_digest===value.payload_digest &&
    before.revision<=value.revision && (append ? before.items.length<=value.items.length : before.items.length===value.items.length));
  const same = before.revision===value.revision;
  if (same) check(before.state===value.state && before.remaining===value.remaining && before.items.length===value.items.length);
  for (const [index,line] of before.items.entries()) {
    const after = value.items[index];
    check(line.item_id===after.item_id);
    if (same || line.state!=="pending") check(["state","issue","commit_id","record_id","knowledge_id","occurrence_id","review_id"]
      .every(key=>line[key]===after[key]));
  }
}

function receipt(h, value) {
  const {items,state,remaining} = value;
  check(/^[a-f0-9]{64}$/.test(value.payload_digest) && clock(value.revision) && value.revision>0 &&
    receiptState[state] && items.length && items.length <= 100 &&
    new Set(items.map(i=>i.item_id)).size === items.length && Number.isInteger(remaining) && remaining >= 0);
  check(items.every(i=>i.item_id && lineState[i.state]));
  if (h.receipt?.operation_id===value.operation_id) verifyProgress(h.receipt,value,!h.batch);
  if (h.batch) check(items.filter(i=>i.state==="pending").length===remaining);
  const accepted = items.filter(i=>i.state === "accepted");
  check(accepted.every(i=>i.commit_id && i.record_id && i.knowledge_id && i.occurrence_id));
  const {operation_id,revision,payload_digest} = value;
  h.receipt = {operation_id,revision,payload_digest,remaining,state,items:items.map(i=>({...i}))};
  h.accepted = accepted;
  h.show({stamp:++h.serial,evidence:0,resume:!!h.batch && h.write && ["partial","processing"].includes(state) && remaining>0,
    issues:items.map((i,n)=>"第 "+(n+1)+" 项 · "+lineState[i.state]+(i.issue?" · "+(reason[i.issue] || "请重新核对"):"")),
    result:receiptState[state], saved:accepted.length, left:remaining, pendingCount:items.length-accepted.length});
}

async function submit(h, path, data, finish, method="POST") {
  if (!h.current() || !h.write || !data) return;
  const command = h.pending || {path,options:{method,data,idempotencyKey:api.newIdempotencyKey("education")},finish};
  h.pending = command;
  const response = await h.call(command.path,command.options);
  if (!h.current()) return;
  if (command.path.endsWith("/confirm")) check(response.operation_id === command.options.idempotencyKey);
  if (!await command.finish(response)) h.pending = null;
}

async function refreshBatch(h) {
  h.pending = null;
  h.show({cancel:false,remaining:null,phase:"正在核对批次"});
  const latest = await h.call(h.path);
  check(latest.batch_id===h.batch.batch_id && latest.intake_kind==="learning" && latest.revision===h.batch.revision);
  h.show(header(latest));
  if (latest.proposal_revision!==h.batch.proposal_revision) h.show({locked:true,message:"提案已更新，请重新核对"});
}

async function readList(h, kind, cursor) {
  const route = kind === "progress" ? "/progress" + (cursor ? "?cursor="+encodeURIComponent(cursor) : "") :
    h.path + "/" + kind + h.query + next(cursor);
  const result = await h.call(route);
  check(!cursor || result.snapshot === h.list.snapshot);
  h.list = result;
  h.kind = kind;
  const groups = [];
  for (const entry of result.items) {
    const key = entry.subject_id;
    let group = groups.find(g=>g.key === key);
    if (!group) {
      group = {key, name:h.subjects.find(s=>s.id === key)?.name || entry.book?.book.subject || "待核对科目", rows:[]};
      groups.push(group);
    }
    group.rows.push({id:entry.aggregate_id || entry.question_id || entry.progress_id,
      name:entry.name || entry.summary || entry.book?.book.edition_name || "请查看详情",
      note:kind === "aggregates" ? origin[entry.origin]+" · "+entry.question_count+" 道原题" :
        kind === "questions" ? entry.display_locator || "第 "+entry.reading_order+" 题" :
          entry.status === "confirmed" ? "进度已确认" : "待核对进度"});
  }
  h.show({stamp:++h.serial,previousGoal:"",previousReason:"",groups,kind,more:!!result.next_cursor,content:null,source:null,detail:null});
}

async function content(h, part) {
  const d = h.detail;
  const view = await h.call("/content/"+d.content_id+"?part="+part);
  check(view.content_id === d.content_id && view.content_revision === d.content_revision && view.part === part &&
    (view.content.kind === d.kind || view.read_only));
  h.readOnlyContent = view.read_only;
  h.show({content:{view:{...view,observed_points:[]},stamp:++h.serial,expanded:true,hasSource:!!d.source_count}});
}

async function source(h, index) {
  release(h);
  h.index = index;
  const stamp = ++h.serial;
  h.show({source:{stamp,state:"loading"},image:""});
  let readingMembers = false;
  try {
    if (!h.refs || index === h.members?.length && h.moreMembers) {
      readingMembers = !h.occurrence;
      const page = await h.call(h.occurrence ? "/occurrences/"+h.occurrence+"/sources"+
        (h.moreMembers ? "?cursor="+encodeURIComponent(h.moreMembers) : "") :
        h.detailPath+"/members"+h.query+next(h.moreMembers));
      readingMembers = false;
      check(!h.moreMembers || h.memberSnapshot === page.snapshot);
      h.memberSnapshot = page.snapshot;
      const seen = new Set();
      h.members = !h.occurrence ? page.items : page.items.filter(m=>{
        if (m.occurrence_id !== h.occurrence || m.batch_id !== h.batch.batch_id || m.revision !== h.batch.revision)
          throw Object.assign(new Error("history"),{statusCode:410});
        const key = JSON.stringify([m.batch_id,m.revision,m.question_id,m.source_id,m.occurrence_id,m.point_id,m.support_group]);
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
      });
      h.moreMembers = page.next_cursor;
      h.refs = [];
      h.index = index = 0;
    }
    if (h.members && !h.refs[index]) {
      const m = h.members[index];
      check(m.revision === h.batch.revision);
      const refs = await h.call(h.path+"/questions/"+m.question_id+"/sources"+h.query);
      h.refs[index] = refs.items.find(r=>r.source_id === m.source_id && r.question_id === m.question_id);
    }
    const ref = h.refs[index], member = h.members?.[index];
    check(ref && (member || ref.question_id === h.question.question_id));
    const frame = {stamp,ref,state:"ready",previous:index>0,
      next:index+1 < (h.members || h.refs).length || !!h.moreMembers,
      locator:h.occurrence ? "已学来源" : h.question?.display_locator || "第 "+(member || h.question).reading_order+" 题"};
    if (member?.point_code) frame.locator += " · "+member.point_code;
    if (ref.coordinate_space === "uploaded_1000") {
      check(h.batch.pages.some(p=>p.media_id===ref.media_id && p.page_ordinal===ref.page_ordinal && p.transform_version===ref.transform_version));
      const link = await h.call(h.path+"/questions/"+ref.question_id+"/sources/"+ref.source_id+"/preview"+h.query);
      check(link.expires_in > 0 && link.expires_in <= 60);
      const expires = Date.now()+link.expires_in*1000;
      const image = await api.downloadPreview(link.location);
      if (!h.current() || expires <= Date.now()) {
        api.removePreview(image);
        return h.show({source:{stamp,state:"expired"}});
      }
      h.media = image;
      frame.mediaStamp = stamp;
      h.expiry = setTimeout(()=>{ release(h); h.show({image:"",source:{stamp,state:"expired"}}); }, expires-Date.now());
    }
    h.show({source:frame,image:h.media});
  } catch (e) {
    if ([401,403,422].includes(e.statusCode) || readingMembers && e.statusCode===404) throw e;
    h.show({source:{stamp,state:[404,410].includes(e.statusCode) ? "missing" : "failed"}});
  }
}

async function points(h,cursor) {
  const page = await h.call(h.detailPath+"/points"+h.query+next(cursor));
  const read = (cursor?h.pointsRead:0)+page.items.length;
  check((!cursor || h.pointSnapshot===page.snapshot && cursor!==page.next_cursor) &&
    page.items.length>0 && page.items.length<=20 && read<=h.detail.focus_count &&
    !!page.next_cursor===(read<h.detail.focus_count));
  h.pointSnapshot = page.snapshot;
  h.pointCursor = page.next_cursor;
  h.pointsRead = read;
  h.points = page.items;
  h.show({points:page.items.map(({name,rule})=>({name,rule})),pointsLeft:h.detail.focus_count-read});
}

function forgetEdit(h) {
  h.edits.delete(h.detail.aggregate_id);
  h.show({writing:false,goal:"",reason:"",defined:false,previousGoal:"",previousReason:"",message:""});
}

async function detail(h,row) {
  const path = h.path+"/aggregates/"+row.aggregate_id;
  const d = await h.call(path+h.query);
  check(d.aggregate_id === row.aggregate_id && d.subject_id === row.subject_id && d.draft_revision === row.draft_revision);
  h.detail = d;
  h.detailPath = path;
  h.pointCursor = null;
  h.points = [];
  h.show({points:[],pointsLeft:0});
  if (d.focus_count) await points(h);
  await content(h,1);
  const editable = h.write && ["ready","partial"].includes(h.batch.phase) && !["accepted","stale"].includes(d.state);
  const reuse = d.resolution === "existing_equivalent" && d.candidates.length === 1;
  const define = d.resolution === "needs_definition_confirmation";
  h.show({stamp:++h.serial,detail:d,editable,define,reuse,defined:false,reason:"",goal:"",result:"",writing:false,
    previousGoal:"",previousReason:"",canEdit:d.editable_fields.includes("goal") && d.member_count===1 && d.focus_count<=20});
  const edit = h.edits.get(d.aggregate_id);
  if (!edit || !h.current()) return;
  if (!editable || h.readOnlyContent || edit.batch!==h.batch.batch_id || edit.revision!==h.batch.revision) return forgetEdit(h);
  if (edit.draft===d.draft_revision && edit.proposal===h.batch.proposal_revision && edit.content===d.content_revision) {
    if (edit.compare) h.edits.set(d.aggregate_id,edit.compare);
    else h.edits.delete(d.aggregate_id);
    h.show({writing:edit.writing,goal:edit.goal,reason:edit.reason,
      previousGoal:edit.compare?.goal || "",previousReason:edit.compare?.reason || ""});
  } else h.show({previousGoal:edit.goal,previousReason:edit.reason});
}

async function learning(page,h,action,id,value) {
  const u = page.data.edu, d = h.detail, b = h.batch;
  const row = h.list?.items.find(i=>(i.aggregate_id || i.question_id) === id);
  if (action === "detail" && row) {
    if (row.aggregate_id) return detail(h,row);
    const question = await h.call(h.path+"/questions/"+id+h.query);
    check(question.question_id===id && question.revision===b.revision && question.batch_id===b.batch_id &&
      question.proposal_revision===b.proposal_revision);
    h.question = question;
    h.show({statement:question.statement || "原题文字待核对"});
    h.refs = (await h.call(h.path+"/questions/"+id+"/sources"+h.query)).items;
    return source(h,0);
  }
  if (action === "aggregates" || action === "questions") return readList(h,action);
  if (action === "receipts") {
    const refs = await h.view.page();
    check(refs);
    return h.show({roots:refs.items.map(r=>({id:r.operation_id,title:shanghai(r.created_at)+" · "+receiptState[r.state]})),
      moreRoots:!!refs.next_cursor,result:""});
  }
  if (action === "receipt") {
    const result = await h.view.receipt(id);
    check(result);
    return receipt(h,result);
  }
  if (action === "evidence" && h.accepted?.[id] && !u.source) {
    h.show({evidence:Number(id)});
    h.occurrence = h.accepted[id].occurrence_id;
    return source(h,0);
  }
  if (action === "imageError" && u.image) {
    release(h);
    return h.show({source:{stamp:++h.serial,state:"failed"},image:""});
  }
  if (action === "source" && d && !u.source) return source(h,0);
  if (action === "close") {
    release(h);
    h.refs = h.members = h.moreMembers = h.question = h.occurrence = null;
    return h.show({source:null,image:"",statement:""});
  }
  if (["previous","next","retry"].includes(action)) return source(h,h.index+(action==="next"?1:action==="previous"?-1:0));
  if (action === "toggle") return h.show({"content.expanded":!u.content.expanded});
  if (action === "part") return content(h,u.content.view.part+1);
  if (action === "morePoints" && h.pointCursor) return points(h,h.pointCursor);
  if (action === "discard" && d && (u.previousGoal || u.previousReason)) {
    if (await ask("放弃原修改？") && h.current()) {
      h.edits.delete(d.aggregate_id);
      h.show({previousGoal:"",previousReason:""});
    }
    return;
  }
  if (action === "back" && d) {
    if (u.reason || u.writing && u.goal !== d.goal) {
      if (!(await ask("放弃尚未保存的修改？"))) return;
      forgetEdit(h);
    }
    h.detail = null;
    return h.show({stamp:++h.serial,detail:null,content:null,defined:false,writing:false,goal:"",reason:"",
      previousGoal:"",previousReason:"",points:null});
  }
  if (!h.write) return;
  if (action === "resume" && u.resume) {
    const {operation_id,revision} = h.receipt;
    return submit(h,"/receipts/"+operation_id+"/actions",
      {action,prior_operation_id:operation_id,expected_revision:revision},v=>{
        check(v.operation_id===operation_id && v.revision>revision);
        receipt(h,v);
        return refreshBatch(h);
      });
  }
  if (action === "cancel" && u.cancel && h.view.cancel() && await ask("取消未决项？已保存的学习记录会保留。")) {
    return submit(h,h.path+"/cancel",h.view.cancel(),v=>{
      check(v.batch_id === b.batch_id && v.phase === "cancelled");
      return page.load();
    });
  }
  if (!d || !u.editable || u.content.view.read_only) return;
  if (["exclude","restore","choose","edit"].includes(action)) {
    const edit = {action};
    if (action === "choose") {
      if (!d.candidates.some(c=>c.candidate_id === id)) return;
      edit.candidate_id = id;
    }
    if (action === "edit") {
      if (!u.writing || !u.goal.trim() || u.content.view.part_count !== 1) return;
      Object.assign(edit,{name:d.name,goal:u.goal,boundary:d.boundary,subject_id:d.subject_id,
        content:u.content.view.content,focus:h.points});
    }
    return submit(h,h.detailPath+"/draft",{expected_revision:b.revision,expected_proposal_revision:b.proposal_revision,
      expected_draft_revision:d.draft_revision,expected_content_revision:action === "edit"?d.content_revision:null,edit},
      ()=>{ forgetEdit(h); return page.load(); },"PUT");
  }
  if (d.state === "excluded") return;
  if (action === "write" && u.canEdit && u.content.view.part_count===1) return h.show({writing:true,goal:d.goal,defined:false});
  if (action === "goal" && u.writing) return h.show({goal:value});
  if (action === "reason") return h.show({reason:value,defined:false});
  if (h.pointCursor) return;
  if (action === "define" && (u.reuse || u.define && (!d.candidates.length || u.reason.trim()))) return h.show({defined:!u.defined});
  if (action !== "confirm" || !u.defined || u.writing || !(await ask("确认已学并保存「"+d.name+"」？"))) return;
  const decision = u.reuse ? {action:"reuse",candidate_id:d.candidates[0].candidate_id} :
    {action:"confirm_new",confirmed:true,independent_from:u.reason.trim() || null};
  return submit(h,h.path+"/confirm",{expected_revision:b.revision,expected_proposal_revision:b.proposal_revision,
    confirmed_learned:true,selections:[{aggregate_id:d.aggregate_id,expected_draft_revision:d.draft_revision,definition_decision:decision}]},
    v=>{
      check(v.items.length===1 && v.items[0].item_id===d.aggregate_id);
      receipt(h,v);
      forgetEdit(h);
      h.show({editable:false});
      return refreshBatch(h);
    });
}

function selected(h) {
  const items = h.candidates.items.map(i=>({id:i.candidate_id,name:i.name,goal:i.objective,
    unknown:i.coverage !== "missing",checked:i.coverage === "missing" && h.all !== h.ids.has(i.candidate_id)}));
  h.show({items,all:h.all,chosen:h.all?h.candidates.eligible_count-h.ids.size:h.ids.size});
}

function selection(h, pick) {
  check(pick.next_count === Math.min(100,pick.count) && pick.count>0 && pick.selection_token);
  h.selection = pick;
  h.show({stamp:++h.serial,count:pick.next_count,total:pick.count,items:null,chapters:null});
}

function finishBackfill(h,v,discovered=false) {
  const pick = h.selection, n = v.items.length;
  const partial = v.state === "partial";
  check(v.operation_id === h.pending.options.idempotencyKey &&
    v.items.every(i=>i.state==="accepted" && h.ids.has(i.item_id)!==h.all) &&
    (partial ? n%20===0 && n<pick.next_count && v.remaining===pick.next_count-n && !v.next_selection :
      v.state==="committed" && n===pick.next_count && v.remaining===pick.count-n));
  if (v.next_selection) check(v.remaining===v.next_selection.count &&
    v.next_selection.progress_revision===pick.progress_revision && v.next_selection.revision===pick.revision+1);
  receipt(h,v);
  const missing = !!v.remaining && !v.next_selection;
  if (partial || discovered && missing) {
    h.pending.seen = h.receipt;
    h.show({message:partial?"本批尚未完成，请按原请求继续":"需按原请求核对剩余选择"});
    return true;
  }
  h.selection = null;
  h.restart = missing;
  h.show({count:0,finished:true,retry:false,restart:missing});
  if (v.next_selection) selection(h,v.next_selection);
}

function finishCancel(page,h,result) {
  check(result.cancelled===true && result.revision===h.selection.revision);
  h.selection = null;
  return page.load();
}

async function recoverBackfill(page,h) {
  const draft = page.backfillDraft;
  if (draft.history) {
    const v = await h.call("/receipts/"+draft.history.operation_id);
    verifyProgress(draft.history,v,true);
    receipt(h,v);
    h.restart = true;
    h.show({restart:true,finished:true,retry:false});
    page.backfillDraft = null;
    return;
  }
  const {progress,command,ids,all,day,review} = draft;
  Object.assign(h,{progress,ids,all,base:"/progress/"+progress.progress_id});
  selection(h,draft.selection);
  h.show({day,review,retry:false});
  page.backfillDraft = null;
  if (!command) {
    check(Date.parse(h.selection.expires_at)>Date.now());
    return;
  }
  if (command.path===h.base+"/selections/cancel") {
    h.pending = {...command,finish:v=>finishCancel(page,h,v)};
    return h.show({message:"取消结果待核对，请按原请求重试",retry:true});
  }
  h.pending = {...command,finish:v=>finishBackfill(h,v)};
  if (command.seen) receipt(h,command.seen);
  try {
    const v = await h.call("/receipts/"+command.options.idempotencyKey);
    if (!finishBackfill(h,v,true)) h.pending = null;
  } catch (e) {
    if (e.statusCode!==404) throw e;
    check(Date.parse(h.selection.expires_at)>Date.now());
    h.show({message:"尚未查到收据，请按原请求核对"});
  }
  h.show({retry:!!h.pending});
}

async function progressAction(page,h,action,id,value) {
  const u = page.data.edu;
  if (action==="restart" && h.restart) {
    await readList(h,"progress");
    h.restart = false;
    return h.show({finished:false,restart:false,review:false,day:"",message:"请重新选择实际学过的内容"});
  }
  const p = h.list?.items.find(i=>i.progress_id === id);
  if (p && (action === "candidates" || action === "chapters")) {
    h.progress = p;
    h.base = "/progress/"+id;
    h.revision = "?revision="+p.revision;
  }
  const current = h.progress;
  if (!current) return;
  if (action === "chapters" || action === "moreChapters") {
    const chapters = await h.call(h.base+"/chapters"+h.revision+next(action==="moreChapters" && h.chapterCursor));
    h.chapterCursor = chapters.next_cursor;
    return h.show({chapters:chapters.items,chapterMore:!!h.chapterCursor,items:null});
  }
  if (["candidates","chapter","moreItems"].includes(action)) {
    const more = action === "moreItems";
    if (!more) {
      h.chapter = action === "chapter" ? id : undefined;
      h.ids = new Set();
      h.all = false;
    }
    const result = await h.call(h.base+"/candidates"+h.revision+(h.chapter?"&chapter_id="+encodeURIComponent(h.chapter):"")+
      next(more && h.candidates.next_cursor));
    check(!more || result.snapshot === h.candidates.snapshot);
    h.candidates = result;
    h.show({stamp:++h.serial,chapters:null,itemMore:!!result.next_cursor,eligible:result.eligible_count,
      selectable:h.write && result.complete && current.complete && current.status==="confirmed" &&
        result.coverage_revision===current.coverage_revision && result.eligible_count>0});
    return selected(h);
  }
  if (!h.write) return;
  if (action === "chapterConfirm" && u.chapters?.some(i=>i.chapter_id===id) && await ask("确认教材进度？不会自动补录学习。")) {
    return submit(h,h.base+"/decisions",{expected_revision:current.revision,change:{action:"confirm",chapter_id:id}},()=>page.load());
  }
  if (h.selection) {
    if (action === "date" && validDay(value) && value <= u.today) return h.show({day:value});
    if (action === "review") return h.show({review:value === true});
    if (action === "undo") return submit(h,h.base+"/selections/cancel",
      {expected_revision:h.selection.revision,selection_token:h.selection.selection_token},v=>finishCancel(page,h,v));
    if (action !== "backfill" || !u.day) return;
    check(Date.parse(h.selection.expires_at)>Date.now());
    const consent = {selection:h.selection,count:u.count,confirmed_learned:true,
      occurred_at:u.day+"T00:00:00+08:00",review_opt_in:u.review};
    return submit(h,h.base+"/confirm",confirmBackfill(h.cap,h.selection,consent),v=>finishBackfill(h,v));
  }
  if (!u.selectable || !u.items) return;
  if (action === "all") {
    h.ids.clear();
    h.all = !h.all;
  } else if (action === "pick" && h.candidates.items.some(i=>i.candidate_id===id && i.coverage==="missing")) {
    if (!h.ids.delete(id)) {
      if (h.ids.size >= 100) return h.show({message:"每次最多逐项选择或排除 100 项"});
      h.ids.add(id);
    }
  } else if (action === "select") {
    const mode = h.all ? (h.chapter?"chapter":"all") : "items";
    const body = selectBackfill(h.cap,current,h.candidates,mode,[...h.ids],h.all?h.chapter:undefined);
    return submit(h,h.base+"/selections",body,v=>{ check(v.count===u.chosen); selection(h,v); });
  }
  selected(h);
}

const methods = {
  clearEducation(preserve=false) {
    const h = this.eduHost, u = this.data.edu;
    this.eduHost = null;
    this.setData({edu:null});
    try {
      if (!preserve || h && !h.same()) {
        this.educationEdit = this.backfillDraft = null;
        return;
      }
      if (h?.edits) {
        const d = u?.detail;
        if (d && (u.writing || u.reason)) h.edits.set(d.aggregate_id,{batch:h.batch.batch_id,
          draft:d.draft_revision,proposal:h.batch.proposal_revision,revision:h.batch.revision,content:d.content_revision,
          compare:h.edits.get(d.aggregate_id),writing:u.writing,goal:u.goal || "",reason:u.reason});
        this.educationEdit = h.edits.size ? {edits:h.edits,active:d?.aggregate_id || h.restore} : null;
      }
      if (h?.restart) this.backfillDraft = {history:h.receipt};
      else if (h?.selection && u?.progress) {
        const {path,options,seen} = h.pending || {};
        this.backfillDraft = {selection:h.selection,progress:h.progress,ids:h.ids,all:h.all,day:u.day,
          review:u.review,command:path ? {path,options,seen} : null};
      }
    } finally { if (h) release(h); }
  },
  async loadEducation() {
    if (this.hidden) return;
    this.clearEducation(true);
    this.setData({loading:true,error:""});
    const {child,id,education} = this.education, progress = education === "progress";
    const scope = () => {
      const g = getApp().globalData;
      return JSON.stringify([g.familyId,g.localActorId,g.selectedChildId,g.currentMember?.id,g.currentMember?.role]);
    };
    if (!this.eduScope) this.eduScope = scope();
    if (!child || child !== getApp().globalData.selectedChildId || scope() !== this.eduScope) {
      this.educationEdit = this.backfillDraft = null;
      return this.setData({loading:false,error:"家庭或孩子已切换，请返回记录页"});
    }
    const h = this.eduHost = {serial:(this.eduSerial=(this.eduSerial || 0)+1)*100000,
      same:()=>scope() === this.eduScope,
      current:()=>this.eduHost === h && !this.hidden && h.same(),
      show:patch=>{
        if (h.current()) this.setData(Object.fromEntries(Object.entries(patch).map(([key,v])=>["edu."+key,v])));
      },
      call:async(path,options)=>{
        check(h.current());
        const result = await api.education(child,path,options);
        check(h.current());
        return result;
      }};
    try {
      h.cap = await h.call("/capabilities");
      h.write = h.cap.writable === true && getApp().globalData.currentMember?.role !== "viewer";
      if (!h.write) this.educationEdit = this.backfillDraft = null;
      h.edits = this.educationEdit?.edits || new Map();
      h.restore = this.educationEdit?.active;
      this.educationEdit = null;
      if (progress) {
        if (h.cap.progress !== true) throw Object.assign(new Error(),{code:"capability_unavailable"});
      } else {
        h.view = await openLearning(child,id,h.current,h.cap);
        if (!h.view) throw Object.assign(new Error(),{code:"capability_unavailable"});
        h.batch = h.view.batch;
        h.path = "/batches/"+id;
        h.query = "?revision="+h.batch.revision;
      }
      const b = h.batch;
      if (!h.current()) return;
      const subjects = await api.request("/children/"+encodeURIComponent(child)+"/subjects");
      if (!h.current()) return;
      h.subjects = Array.isArray(subjects)?subjects:subjects.items || [];
      this.setData({readOnly:!h.write,edu:{stamp:h.serial,progress,review:false,day:"",today:shanghaiDay(),
        cancel:!!h.view?.cancel() && h.write,...(progress?{phase:"教材进度与补录"}:header(b))}});
      if (progress && this.backfillDraft) return await recoverBackfill(this,h);
      if (progress || b.proposal_revision && ["partial","ready","committed"].includes(b.phase))
        await readList(h,progress?"progress":"aggregates");
      const restore = h.list?.items.find(i=>i.aggregate_id && i.aggregate_id===h.restore);
      if (restore && h.edits.has(h.restore)) await detail(h,restore);
      h.restore = null;
    } catch (e) { failure(this,h,e); }
    finally {
      if (h.current()) this.setData({loading:false});
      else if (h === this.eduHost) this.clearEducation();
    }
  },
  async educate(event) {
    const h = this.eduHost, u = this.data.edu;
    const {action,id,stamp} = event.currentTarget?.dataset?.action ? event.currentTarget.dataset : event.detail;
    if (h && !h.same()) return this.clearEducation();
    if (!stamp || !u || !h?.current() || h.busy || (stamp !== u.stamp && stamp !== u.source?.stamp && stamp !== u.content?.stamp)) return;
    if (u.locked || h.pending && action !== "replay") return;
    if (u.source && !["previous","next","retry","close","imageError"].includes(action)) return;
    h.busy = true;
    h.show({busy:true,message:""});
    try {
      if (action === "fold") {
        const n = u.groups.findIndex(g=>g.key===id);
        if (n >= 0) h.show({["groups["+n+"].folded"]:!u.groups[n].folded});
      } else if (action === "replay" && h.pending) await submit(h,h.pending.path,h.pending.options.data,h.pending.finish);
      else if (action === "more" && h.list.next_cursor) await readList(h,h.kind,h.list.next_cursor);
      else if (u.progress) await progressAction(this,h,action,id,event.detail.value);
      else await learning(this,h,action,id,event.detail.value);
    } catch (e) { failure(this,h,e); }
    finally {
      h.busy = false;
      if (h === this.eduHost && !h.current()) this.clearEducation();
      else h.show({busy:false,retry:!!h.pending});
    }
  }
};

module.exports = { learningView, selectBackfill, confirmBackfill, autoSaveAllowed, openLearning, methods };
