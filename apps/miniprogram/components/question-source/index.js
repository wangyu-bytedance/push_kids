const { withThemeComponent } = require("../../presentation/theme/adapters");

const messages = { loading:"正在读取", expired:"预览已过期", missing:"材料缺失", failed:"读取失败", forbidden:"无权查看" };

function display(f) {
  const actions = [], out = { actions, label:"", box:"", quote:"" };
  if (!f?.stamp) return out;
  const { state, ref } = f;
  if (state === "closed") {
    actions.push(["open","查看原题"]);
    return out;
  }
  if (state === "failed" || state === "expired") actions.push(["retry","重试"]);
  actions.push(["close","关闭"]);
  out.label = messages[state] || "材料不可用";
  if (state !== "ready" || !ref) return out;
  const { coordinate_space: space, page_ordinal: page, region } = ref;
  if (space === "uploaded_1000") {
    if (f.mediaStamp !== f.stamp || !Number.isInteger(page) || page<1 || page>9 ||
        !Array.isArray(region) || region.length !== 4) return out;
    const [x,y,r,b] = region;
    if (!region.every(Number.isInteger) || x<0 || y<0 || r>1000 || b>1000 || r<=x || b<=y) return out;
    out.box = `left:${x/10}%;top:${y/10}%;width:${(r-x)/10}%;height:${(b-y)/10}%`;
    out.label = `第 ${page} 页`;
  } else if (space === "text") out.label = "文字";
  else if (space === "parent_text") out.label = "家长编辑";
  else return out;
  out.label += " · " + f.locator;
  out.quote = ref.quote || "";
  if (f.previous) actions.unshift(["previous","上一处"]);
  if (f.next) actions.unshift(["next","下一处"]);
  return out;
}

Component(withThemeComponent({
  options: { addGlobalClass: true },
  properties: { frame: Object },
  observers: { frame(f) { this.setData(display(f)); } },
  methods: {
    intent(e) {
      const { stamp, action } = e.currentTarget.dataset;
      if (stamp && stamp === this.data.frame?.stamp && this.data.actions.some(a => a[0] === action))
        this.triggerEvent("intent", { stamp, action });
    }
  }
}));
