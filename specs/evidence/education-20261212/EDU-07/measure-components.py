"""Measure the two reviewed EDU slices separately and together from one read-only snapshot."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
APP = Path("apps/miniprogram")
FIRST = (APP / "components/knowledge-content", APP / "components/question-source")
SECOND = {APP / "pages/mistakes" / name for name in ("detail.observation.js", "index.groups.js")}


def inspect(path):
    return path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest()


def measure():
    result = {}
    with tempfile.TemporaryDirectory() as temp:
        # Never change the shared checkout. The two 08 files here are independent new leaves.
        folder = Path(temp)
        shutil.copytree(ROOT / APP, folder / APP)
        (folder / "tools").mkdir()
        for tool in ("validate_miniprogram.py", "check_themes.js"):
            shutil.copyfile(ROOT / "tools" / tool, folder / "tools" / tool)
        files = {
            file.relative_to(folder): inspect(file)
            for file in sorted((folder / APP).rglob("*"))
            if file.is_file()
        }
        result["files"] = {str(path): record for path, record in files.items()}
        result["full"] = sum(size for size, _ in files.values())
        result["07"] = sum(size for path, (size, _) in files.items() if path.parent in FIRST)
        result["08"] = sum(files[path][0] for path in SECOND)
        result["other"] = result["full"] - result["07"] - result["08"]
        result["other_plus_07"] = result["other"] + result["07"]
        for path in SECOND:
            (folder / path).unlink()
        env = dict(os.environ, GIT_DIR=str(ROOT / ".git"), GIT_WORK_TREE=temp)
        for cmd in (
            [sys.executable, "tools/validate_miniprogram.py"],
            ["node", "tools/check_themes.js", f"--output={HERE / 'themes-isolated-01.json'}"],
        ):
            subprocess.run(cmd, check=True, cwd=folder, env=env)
        print({key: val for key, val in result.items() if key != "files"})
        (HERE / "bytes-01.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    measure()
