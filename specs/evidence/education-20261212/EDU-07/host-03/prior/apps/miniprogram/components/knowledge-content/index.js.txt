const { withThemeComponent } = require("../../presentation/theme/adapters");

const fields = {
  hanzi: "character 读音:pinyin 部首:radical 组词:words 本次练习:observed_actions",
  word: "lemma 音标:pronunciation 词性:part_of_speech 词义:sense 专名:proper_name 搭配:collocations 例句:example 译文:translation 单元:unit 主题:theme 序号:order",
  poem: "title 作者:author 版本:text_version 篇目:work_part 节选:excerpt 正文:lines",
  sentence: "function 句式:canonical_pattern 条件:conditions 例句:examples 译文:translation",
  math: "problem_family 对象:objects 关系:relations 条件:conditions 表示:representation 方法:method_steps 可见边:visible_edges 待核边:unknown_edges",
  general: "title 目标:goal 范围:boundary 规则:rule 举例:examples"
};

function display(f) {
  const v = f?.view, c = v?.content;
  const rows = [], actions = [], out = { rows, actions, segments: [] };
  if (!c || !f.stamp) return out;
  if (c.kind === "summary_only" && v.read_only) {
    rows.push(["只读", c.summary || "暂无摘要"]);
    return out;
  }
  const spec = fields[c.kind];
  if (c.template_version !== 1 || typeof spec !== "string") {
    rows.push(["", "暂不支持此内容"]);
    return out;
  }
  actions.push(["toggle", f.expanded ? "收起" : "展开"]);
  for (const field of spec.split(" ")) {
    const [key, label = ""] = field.split(":").reverse();
    if (v.unasked_fields.includes(key)) continue;
    let value = c[key];
    if (key === "lines") value = value.map(l => l.text).join("\n");
    if (v.unknown_fields.includes(key)) value = "未知";
    if (typeof value === "boolean") value = value ? "是" : "否";
    if (Array.isArray(value)) value = value.join("、");
    if (value) rows.push([label, value]);
    if (!f.expanded) return out;
  }
  if (c.sentence && c.segments.map(s => s.text).join("") === c.sentence) out.segments = c.segments;
  for (const p of v.observed_points) rows.push([p.name, p.rule]);
  if (f.hasSource) actions.push(["source", "查看出处"]);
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
