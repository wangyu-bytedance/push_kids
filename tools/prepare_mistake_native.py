"""Create an isolated, synthetic notebook layout project with disabled transport."""

import json
import sys
from pathlib import Path

import prepare_theme_native as theme
from prepare_schedule_native import NETWORK_GUARD, hashes


def main():
    out = Path(sys.argv[1]).resolve()
    if (
        out == theme.ROOT
        or theme.ROOT in out.parents
        or out in theme.ROOT.parents
        or out.exists()
        and any(out.iterdir())
    ):
        raise ValueError("use a fresh project outside the repository")
    production = hashes(theme.ROOT / "apps/miniprogram")
    theme.OUT = out
    theme.main()
    app = out / "app.js"
    app.write_text(
        NETWORK_GUARD
        + app.read_text().replace(
            "App({",
            "App({\n  notebookFixture(){return {marker:'notebook-offline-v1',"
            "useCloud:this.globalData.useCloud,requests:this.themeFixtureRequestCount(),"
            "transport:scheduleNativeTransport.attempts};},",
            1,
        )
    )
    if "--navigation-lifecycle" in sys.argv[2:]:
        for route in ("records", "mistakes", "calendar"):
            relative = Path("pages") / route / "index.js"
            (out / relative).write_bytes((theme.ROOT / "apps/miniprogram" / relative).read_bytes())
        api = out / "utils/api.js"
        api.write_text(
            api.read_text()
            + """
const readOffline=module.exports.request;
module.exports.request=async function(url,options={}){
  if(options.method&&options.method!=="GET")return readOffline(url,options);
  if(url.endsWith("/mistake-capabilities"))return {assisted_supported:true};
  if(url.endsWith("/mistake-concepts")||url.endsWith("/curriculum-preferences"))return {items:[]};
  if(url.includes("/mistakes?"))return {total:0,items:[],next_cursor:null};
  if(url.endsWith("/subjects"))return [{id:"math",name:"数学",active:true,kind:"learning"}];
  if(url.includes("/history?"))return {pending_count:0,has_processing:false};
  if(url.endsWith("/learning-intake"))return {manual_learning:true};
  return readOffline(url,options);
};
"""
        )
    config = out / "project.config.json"
    project = json.loads(config.read_text())
    project["projectname"] = "push-kids-notebook-" + out.name
    config.write_text(json.dumps(project, ensure_ascii=False, indent=2) + "\n")
    (out / "notebook-manifest.json").write_text(
        json.dumps(
            {
                "marker": "notebook-offline-v1",
                "lifecycle": "--navigation-lifecycle" in sys.argv[2:],
                "spec_revision": "MISTAKE-NOTEBOOK-SPEC-01",
                "design_revision": "DREV-20261212-MISTAKE-NOTEBOOK-01",
                "production_source_sha256": production,
                "prepared_sha256": hashes(out),
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
