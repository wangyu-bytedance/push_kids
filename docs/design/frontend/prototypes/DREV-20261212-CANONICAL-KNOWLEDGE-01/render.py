"""Generate and verify the three local design candidates. No production files are changed."""

import argparse
import base64
import hashlib
import json
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
EVIDENCE = ROOT / "specs/evidence/design-intake-20261212"
PREFIX = "DREV-20261212-"
CONFIGS = [
    {
        "kind": "canonical",
        "suffix": "CANONICAL-KNOWLEDGE-01",
        "title": "把材料归到真实的知识点",
        "description": "每个孩子、每个目标保留同一份学习进度。本次材料只补充实际涉及的考点。",
        "spec": "FEAT-001-CANONICAL-KNOWLEDGE-INTAKE.md",
        "revision": "CANONICAL-KNOWLEDGE-SPEC-01",
        "scenes": [
            ["preferences", "数学教材配置", "教材版本为虚构示例，不代表目录已经覆盖。"],
            ["preferences-empty", "教材未配置", "不强制配置，保留其他教材与手动路径。"],
            ["version-change", "更换教材版本", "只影响之后的输入，历史记录保留原快照。"],
            ["match-unique", "唯一匹配，补充已有知识", "实际学过的考点与公共知识定义分开。"],
            ["no-match", "查无对应项", "明确已查范围，允许补充教材或私有定义。"],
            ["multiple", "多个候选，等待家长选择", "不默认选中任何候选。"],
            ["source-failed", "教材来源暂不可用", "保留输入，允许重试或手工处理。"],
            ["manual", "明确补充家庭私有知识", "选择结构化对象和任务后添加。"],
            ["readonly", "只读教材配置", "保留读权限，隐藏保存入口。"],
            ["long", "长知识名称", "名称完整换行，实际考点正常阅读。"],
            ["preferences-conflict", "教材配置保存冲突", "保留当前输入，先读取最新配置。"],
        ],
    },
    {
        "kind": "auto",
        "suffix": "AUTO-INTAKE-01",
        "title": "一次记录，清楚知道保存结果",
        "description": "明确发起识别并保存，已核实的内容自动记录，需要补充的部分再由家长处理。",
        "spec": "FEAT-001-AUTOMATIC-INTAKE-SAVE.md",
        "revision": "AUTO-INTAKE-SPEC-01",
        "scenes": [
            ["photos", "照片输入", "照片为虚构练习缩略图，不包含儿童原图。"],
            ["text", "文字输入", "文字、照片与手动录入都可独立使用。"],
            ["manual", "手动录入", "明确选择知识、实际考点与日期。"],
            ["picker-cancel", "相册取消与空输入", "取消不创建提交，空输入主按钮禁用。"],
            ["crop", "裁剪所选照片", "保留题面和必要上下文。"],
            ["upload-failed", "部分照片上传失败", "重试未收讫照片，保留已收讫材料。"],
            ["uploading", "真实上传进度", "仅上传阶段显示已上传张数。"],
            ["analyzing", "识别中", "不显示虚构百分比。"],
            ["resolving", "匹配知识点", "匹配结果由服务端决定。"],
            ["saving", "保存中", "未取得正式收据前不报已保存。"],
            ["saved", "全部保存成功", "新增、复用和实际学习日期可回看。"],
            ["partial", "部分保存", "已保存项不重复写，只处理剩余。"],
            ["needs-input", "需要补充归属", "未决项不计入正式学习。"],
            ["analysis-failed", "识别失败", "支持重试识别或手动录入。"],
            ["save-failed", "保存失败", "重试保存无需重跑识别。"],
            ["readonly", "只读成员", "隐藏提交和写入入口。"],
            ["keyboard", "键盘与文字表单", "示意键盘遮挡，原生键盘行为实施后验。"],
            ["resume", "切后台后恢复", "恢复当前孩子的真实处理进度。"],
            ["long", "长内容与说明", "输入可滚动，不把正文压缩成小字。"],
        ],
    },
    {
        "kind": "focused",
        "suffix": "FOCUSED-REVIEW-01",
        "title": "先看知识，再看本次考点",
        "description": "复习以真实知识和已学考点为主。原材料、练习题和固定题单作为次级入口保留。",
        "spec": "FEAT-001-FEAT-014-FOCUSED-REVIEW.md",
        "revision": "FOCUSED-REVIEW-SPEC-01",
        "scenes": [
            ["ready", "知识与三个考点摘要", "数学卡示例五个已学考点，首屏至多三个。"],
            ["empty", "今天没有安排", "空安排与读取失败分别呈现。"],
            ["completed", "当日计划已完成", "只有有效反馈才能进入完成状态。"],
            ["more", "展开全部考点", "示例五项，正式合同为有界分页。"],
            ["missing", "考点待补充", "仍可复习与反馈，不临时补造考点。"],
            ["long", "长知识名称与考点", "名称与正文正常换行。"],
            ["material-failed", "练习材料准备失败", "反馈保持可用，题目入口局部说明。"],
            ["readonly", "只读复习", "可看知识、原图与题目，隐藏反馈。"],
            [
                "related-preview",
                "关联错题的依赖边界",
                "第 3 项未接入，当前不显示错题入口或虚构数量。",
            ],
            ["source", "查看原材料", "弹层关闭后返回当前知识卡。"],
            ["feedback-conflict", "反馈版本冲突", "保留卡片，读取当前计划后继续。"],
            ["feedback-failed", "反馈请求失败", "保留卡片和原操作，允许重试。"],
            ["loading", "计划加载中", "等待实际结果，不宣称零项。"],
        ],
    },
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    data = json.loads(
        subprocess.check_output(
            [
                "node",
                "-p",
                "JSON.stringify({THEMES:require('./apps/miniprogram/presentation/theme/registry').listThemes(),GLYPHS:require('./apps/miniprogram/presentation/theme/glyphs')})",
            ],
            cwd=ROOT,
            text=True,
        )
    )
    media = {}
    for theme in data["THEMES"]:
        asset = theme["assets"]["hero"]
        if asset and asset not in media:
            path = ROOT / "apps/miniprogram" / asset.lstrip("/")
            mime = "image/jpeg" if path.suffix == ".jpg" else "image/png"
            media[asset] = (
                "data:" + mime + ";base64," + base64.b64encode(path.read_bytes()).decode()
            )
    policy = json.loads((ROOT / "tools/frontend_viewports.json").read_text())
    data["SIZES"] = policy["byBaseline"][policy["current"]]
    data["MEDIA"] = media
    template = (HERE / "source.html").read_text()
    for config in CONFIGS:
        directory = HERE.parent / (PREFIX + config["suffix"])
        directory.mkdir(exist_ok=True)
        manifest = ROOT / "docs/design/frontend/snapshots/UI-001" / directory.name / "APPROVAL.md"
        if manifest.exists() and "- Status: AWAITING_APPROVAL" not in manifest.read_text():
            raise SystemExit("Frozen candidate " + str(manifest))
        rendered = template.replace("__CONFIG__", json.dumps(config, ensure_ascii=False))
        for key, value in data.items():
            rendered = rendered.replace("__" + key + "__", json.dumps(value, ensure_ascii=False))
        (directory / "index.html").write_text(rendered)
    return data, policy["current"]


CHECK = """() => {
 const phone=document.querySelector('#phone'), main=phone.querySelector('main'), f=[];
 if(phone.getBoundingClientRect().width!==innerWidth)f.push('viewport');
 if(main.scrollWidth>main.clientWidth+1)f.push('main horizontal overflow');
 if(document.documentElement.scrollWidth>innerWidth+1)f.push('document overflow');
 for(const el of phone.querySelectorAll('button,input,textarea,select')){
  if(el.closest('[inert]'))continue;
  const r=el.getBoundingClientRect();
  if(r.width<43.9||r.height<43.9)
   f.push('target '+(el.dataset.act||el.getAttribute('aria-label'))+' '+r.width+'x'+r.height);
  if(r.left<-.2||r.right>innerWidth+.2)f.push('horizontal '+el.dataset.act);
 }
 const textSelector='p,.hint,.muted,.point,.notice,.text-btn,.primary,.secondary';
 for(const el of phone.querySelectorAll(textSelector)){
  if(parseFloat(getComputedStyle(el).fontSize)<14)f.push('small text');
 }
 if(phone.querySelector('[role=dialog]')&&(!main.inert||!phone.querySelector('.tabs').inert))
  f.push('modal isolation');
 if(preview.view().scene==='multiple'&&
    phone.querySelector('[data-act=confirm-match]').disabled!==true)
  f.push('unselected candidate');
 const writes='[data-act=submit],[data-act=feedback],[data-act=save-preferences]';
 if(preview.view().scene==='readonly'&&phone.querySelector(writes))f.push('readonly write');
 return f;
}"""


def interactions(page, kind):
    def show(scene):
        page.evaluate("s=>preview.show(s,'original')", scene)

    def tap(action):
        page.locator(
            "#overlay [data-act='" + action + "'],#phone [data-act='" + action + "']"
        ).first.click()

    def view():
        return page.evaluate("preview.view()")

    if kind == "canonical":
        show("multiple")
        assert page.locator("[data-act=confirm-match]").is_disabled()
        tap("pick-decomposition")
        assert not page.locator("[data-act=confirm-match]").is_disabled()
        tap("confirm-match")
        assert view()["modal"] == "kept"
        page.keyboard.press("Escape")
        assert not view()["modal"]
        assert page.evaluate("document.activeElement.dataset.act") == "result"
        show("manual")
        tap("save-private")
        assert view()["scene"] == "match-unique"
        show("preferences")
        tap("save-preferences")
        assert view()["modal"] == "kept"
    elif kind == "auto":
        show("picker-cancel")
        assert page.locator("[data-act=submit]").is_disabled()
        tap("photo")
        tap("close")
        assert view()["scene"] == "picker-cancel"
        page.fill("#learning-input", "今天练习7的分与合")
        assert not page.locator("[data-act=submit]").is_disabled()
        tap("submit")
        assert view()["scene"] == "analyzing"
        show("save-failed")
        tap("retry-save")
        assert view()["scene"] == "saved"
        show("photos")
        tap("crop")
        tap("save-crop")
        assert view()["scene"] == "photos"
        show("text")
        page.fill("#learning-input", "只属于小禾的输入")
        tap("child")
        tap("other-child")
        assert view()["modal"] == "guard"
        tap("close")
        assert "只属于小禾" in view()["input"]
        tap("child")
        tap("other-child")
        tap("confirm-child")
        assert view()["selectedChild"] == "小林" and not view()["input"]
        assert page.locator("[data-act=submit]").is_disabled()
        tap("child")
        tap("select-child")
        assert "只属于小禾" in view()["input"]
    else:
        show("ready")
        tap("expand")
        assert view()["expanded"]
        tap("expand")
        assert not view()["expanded"]
        tap("source")
        assert view()["modal"] == "source"
        page.keyboard.press("Shift+Tab")
        assert page.evaluate("document.activeElement.closest('[role=dialog]')!==null")
        page.keyboard.press("Escape")
        assert page.evaluate("document.activeElement.dataset.act") == "source"
        tap("questions")
        tap("answer")
        assert view()["choice"] == "answer"
        page.keyboard.press("Escape")
        tap("feedback-menu")
        tap("defer")
        assert view()["feedback"] == "已推迟"
        show("readonly")
        assert page.locator("[data-act=feedback]").count() == 0
        show("ready")
        tap("feedback")
        assert view()["scene"] == "completed"


def run(check_only=False, build_only=False):
    data, baseline = build()
    if build_only:
        return
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    results, errors = [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        print("Chrome", browser.version, flush=True)
        for config in CONFIGS:
            directory = HERE.parent / (PREFIX + config["suffix"])
            output = ROOT / "docs/design/frontend/snapshots/UI-001" / directory.name
            if not check_only:
                output.mkdir(parents=True, exist_ok=True)
            rows = []
            for w, h in data["SIZES"].items():
                page = browser.new_page(
                    viewport={"width": int(w), "height": h}, device_scale_factor=1
                )
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on(
                    "request",
                    lambda req: (
                        errors.append("external request")
                        if not req.url.startswith(("file:", "data:"))
                        else None
                    ),
                )
                page.goto((directory / "index.html").as_uri() + "?export&width=" + w)
                interactions(page, config["kind"])
                print(config["kind"], w, "interactions passed", flush=True)
                for theme in data["THEMES"]:
                    for scene, label, _ in config["scenes"]:
                        page.evaluate("([s,t])=>preview.show(s,t)", [scene, theme["id"]])
                        failures = page.evaluate(CHECK)
                        if failures:
                            errors.append([config["kind"], w, theme["id"], scene, failures])
                        if not check_only:
                            target = output / (
                                theme["id"] + "-" + scene + "-" + w + "x" + str(h) + ".png"
                            )
                            page.screenshot(path=target, animations="disabled")
                            rows.append(
                                "| "
                                + target.name
                                + " | "
                                + theme["name"]
                                + " / "
                                + label
                                + " | "
                                + w
                                + "x"
                                + str(h)
                                + " | 1x | "
                                + digest(target)
                                + " |"
                            )
                        results.append(
                            {
                                "design": directory.name,
                                "theme": theme["id"],
                                "viewport": [int(w), h],
                                "state": scene,
                                "failures": failures,
                            }
                        )
                page.close()
            if not check_only:
                frontend = directory / "FRONTEND-SPEC.md"
                source = directory / "index.html"
                metadata = [
                    "# " + directory.name + " — " + config["title"],
                    "",
                    "- Status: AWAITING_APPROVAL",
                    "- UI ID: UI-001",
                    "- Design Revision: " + directory.name,
                    "- Frontend baseline revision: " + baseline,
                    "- Frontend engineering revision: FEC-20261107-AGENT-DEVICE-MATRIX-03",
                    "- Task Spec path and revision: specs/active/"
                    + config["spec"]
                    + " / "
                    + config["revision"],
                    "- Frontend spec path: " + str(frontend.relative_to(ROOT)),
                    "- Editable design source path(s): " + str(source.relative_to(ROOT)),
                    "- Editable source SHA-256: "
                    + str(source.relative_to(ROOT))
                    + "="
                    + digest(source),
                    "- Approved by: PENDING",
                    "- Approved at: PENDING",
                    "- Approval evidence: PENDING",
                    "",
                    str(len(config["scenes"]))
                    + " 个场景 × 六主题 × 两视口。全部为离线设计导出，原生及真机 NOT_RUN。",
                    "",
                    "## Export manifest",
                    "",
                    "| File | State | Viewport | Scale | SHA-256 |",
                    "| --- | --- | --- | --- | --- |",
                ]
                (output / "APPROVAL.md").write_text("\n".join(metadata + rows) + "\n")
            print(
                config["kind"],
                len(config["scenes"]) * len(data["THEMES"]) * len(data["SIZES"]),
                "states checked",
                flush=True,
            )
        browser.close()
    report = {
        "browser": "Chrome",
        "result": "FAIL" if errors else "PASS",
        "scope": "offline browser candidates only",
        "cases": results,
        "errors": errors,
    }
    (EVIDENCE / "verification.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    )
    if errors:
        raise ValueError((len(errors), errors[:8]))
    print(len(results), "viewport/theme/state checks passed", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-only", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    run(args.check_only, args.build_only)
