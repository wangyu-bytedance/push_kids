const api = require("../../utils/api");
const { shanghaiClock } = require("../../utils/schedule-date");

function confirm(title, content) {
  return new Promise(resolve => wx.showModal({ title, content, success:r => resolve(r.confirm), fail:() => resolve(false) }));
}
function day(value) {
  const ms = Date.parse(value);
  return Number.isFinite(ms) ? new Date(ms+28800000).toISOString().slice(0,10) : "";
}
function occurred(date) { return new Date(date+"T"+shanghaiClock().time+":00+08:00").toISOString(); }
function owner() {
  const g = getApp().globalData;
  return [g.familyId, g.localActorId, g.currentMember?.id, g.currentMember?.role, g.selectedChildId].join("/");
}
function write(path, data, key, method = "POST") {
  return api.request(path, { method, data, idempotencyKey: key });
}
async function preview(child, id) {
  const scope = owner();
  const path = `/mistake-sources/${encodeURIComponent(id)}/preview?child_id=${encodeURIComponent(child)}`;
  const capability = await api.request(path);
  if (scope !== owner()) return;
  const src = await api.downloadPreview(capability);
  if (scope !== owner()) return api.removePreview(src);
  return new Promise((resolve,reject) => wx.previewImage({
    current:src, urls:[src], success:resolve, fail:() => reject(new Error("题图预览已过期，请重新获取")),
    complete:() => api.removePreview(src)
  }));
}
function evidence(basis) {
  return ({marked:"老师错标",ai_checked:"AI 判错",parent_confirmed:"家长确认"})[basis] || "家长指定";
}
function decide(id, revision, item, decision, key) {
  return write("/mistake-inputs/"+encodeURIComponent(id)+"/decisions",
    {expected_revision:revision,item_id:item,decision},key);
}
function open(id, attempt) {
  if (id) wx.navigateTo({ url:`/pages/mistakes/detail?id=${encodeURIComponent(id)}${attempt?"&attempt="+encodeURIComponent(attempt):""}` });
  else wx.switchTab({ url:"/pages/mistakes/index" });
}
const labels = { unclassified:"待归类", pending:"待整理", organized:"已整理" };
module.exports = { evidence, decide, confirm, day, occurred, owner, write, open, preview, labels };
