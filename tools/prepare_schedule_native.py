"""Prepare an offline schedule presentation copy, never a release source."""

import argparse
import hashlib
import json
from pathlib import Path

import prepare_theme_native as theme

ROOT = Path(__file__).resolve().parents[1]
MARKER = "schedule-native-offline-v1"

COMPONENT_FIXTURE = """// Copy-only fixture adapter; production markup/styles remain byte-for-byte.
function scheduleFixtureDefinition(definition) {
  const initial=JSON.stringify(definition.data||{});
  const properties={};
  Object.entries(definition.properties||{}).forEach(([key,value])=>{
    if(value && typeof value==='object') {
      const {observer,...property}=value;properties[key]=property;
    } else properties[key]=value;
  });
  return {...definition,properties,observers:{},
    lifetimes:{},pageLifetimes:{},
    methods:{...definition.methods,
      async load(){},async fillWeek(){},
      applySchedulePresentationFixture(serialized){
        this.visible=true;this.active=true;this.cache={};this.marks={};this.warningCache={};
        this.setData({...JSON.parse(initial),...JSON.parse(serialized)});
      }
    }
  };
}
"""

NETWORK_GUARD = """// Copy-only defence in depth: no platform transport reaches a network.
const scheduleNativeTransport={attempts:0};
function forbidScheduleNativeTransport(options={}) {
  scheduleNativeTransport.attempts++;
  const result={errMsg:'Offline native schedule fixture forbids transport'};
  if(options.fail)options.fail(result);if(options.complete)options.complete(result);
  return {abort(){},onOpen(){},onError(){},onClose(){},onMessage(){}};
}
['request','uploadFile','downloadFile','connectSocket'].forEach(key=>{
  wx[key]=forbidScheduleNativeTransport;
});
if(wx.cloud)['init','callContainer','callFunction','uploadFile','downloadFile'].forEach(key=>{
  wx.cloud[key]=forbidScheduleNativeTransport;
});
"""


def hashes(directory: Path) -> dict[str, str]:
    return {
        str(file.relative_to(directory)): hashlib.sha256(file.read_bytes()).hexdigest()
        for file in sorted(directory.rglob("*"))
        if file.is_file()
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new empty directory outside the repository")
    parser.add_argument(
        "--interaction", action="store_true", help="bind to an approved interaction revision"
    )
    parser.add_argument("--interaction-revision", choices=("05", "06"), default="05")
    parser.add_argument("--settings-empty", action="store_true", help="bind settings empty Spec01")
    args = parser.parse_args()
    out = args.destination.expanduser().resolve()
    if out == ROOT or ROOT in out.parents or out in ROOT.parents:
        parser.error("destination must be outside the repository and its ancestors")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        parser.error("destination must be empty; use a new temporary directory")
    source = ROOT / "apps/miniprogram"
    component_source = source / "components/schedule-panel/index.js"
    if not component_source.is_file():
        parser.error("schedule-panel implementation is required before preparing this copy")
    production_hashes = hashes(source)
    theme.OUT = out
    theme.main()
    component = out / "components/schedule-panel/index.js"
    text = component.read_text()
    if text.count("Component(withThemeComponent(") != 1 or not text.rstrip().endswith("));"):
        raise ValueError(
            "Unexpected schedule component definition; fixture adapter was not applied"
        )
    text = text.replace(
        "Component(withThemeComponent(",
        "Component(withThemeComponent(scheduleFixtureDefinition(",
        1,
    )
    end = text.rfind(");")
    component.write_text(COMPONENT_FIXTURE + text[:end] + ")" + text[end:])
    app = out / "app.js"
    app.write_text(
        NETWORK_GUARD
        + app.read_text().replace(
            "App({",
            "App({\n  scheduleNativeFixtureStatus(){return {"
            f"marker:'{MARKER}',useCloud:this.globalData.useCloud,"
            "transportAttempts:scheduleNativeTransport.attempts,"
            "businessRequests:require('./utils/api').themeFixtureRequestCount};},",
            1,
        )
    )
    config = out / "project.config.json"
    project = json.loads(config.read_text())
    project["projectname"] = "push-kids-schedule-synthetic"
    config.write_text(json.dumps(project, ensure_ascii=False, indent=2) + "\n")
    # The runner refuses modified prepared files; source hashes identify the exact
    # production state despite the deliberately replaced copy-only transport.
    manifest = {
        "marker": MARKER,
        "spec_revision": f"UI-INTERACTION-SPEC-{args.interaction_revision}"
        if args.interaction
        else "TODAY-SCHEDULES-SPEC-01",
        "design_revision": f"DREV-20261212-UI-INTERACTION-{args.interaction_revision}"
        if args.interaction
        else "DREV-20261212-TODAY-SCHEDULES-01",
        "production_source_sha256": production_hashes,
        "prepared_sha256": hashes(out),
        "scope": "synthetic presentation only; business, device and release acceptance excluded",
    }
    if args.settings_empty:
        manifest.update(
            spec_revision="SETTINGS-EMPTY-SPEC-01",
            design_revision="DREV-20261213-SETTINGS-EMPTY-01",
        )
    (out / "schedule-native-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
