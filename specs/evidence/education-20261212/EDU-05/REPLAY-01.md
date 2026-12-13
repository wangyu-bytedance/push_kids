# EDU-05 · 本地复现命令 01

从仓库根目录执行。仅用于 [Baseline 01](EVD-05-BASELINE-01.md) 的旧路径观察。不把重号折叠写成必须保留的测试预期。

## A · 两页重号

仅使用测试应用、内存 SQLite、临时目录、测试上传字节与脚本化转录。检查来自两个不同页面的两个同号条目是否能分别回看，同时保留另一道可识别题作为对照。打印状态和计数，不打印输入或模型响应。

```bash
PYTHONPATH=apps/api/src uv run --frozen python - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from push_kids.bootstrap.app import create_app
from push_kids.platform.config import Settings
from push_kids.mistakes.models import MistakeAttempt
from push_kids.persistence.models import LearningRecord, ReviewItem, ReviewFeedback
from tests.integration.test_mistake_notebook import photo, command, run_due
from tests.unit.test_assisted_mistake_check import provider, read

with TemporaryDirectory() as root:
    app = create_app(Settings(
        PUSH_KIDS_ENV="test", PUSH_KIDS_DATABASE_URL="sqlite:///:memory:",
        PUSH_KIDS_MEDIA_ROOT=Path(root), PUSH_KIDS_AI_PROVIDER="test",
        PUSH_KIDS_RUN_WORKER=False, PUSH_KIDS_RUN_NOTIFICATION_SCHEDULER=False,
        PUSH_KIDS_MISTAKE_ASSISTED_ENABLED=True))
    h = {"X-Family-ID":"fixture-only"}
    with TestClient(app) as client:
        child = client.post("/api/v1/children", headers=h,
            json={"name":"样例","grade":"小学二年级","daily_budget_minutes":15})
        assert child.status_code == 201
        url = photo(client, h, child.json()["id"], count=2)
        rows = [read(2, "2+2", "5", "wrong", mark="×", pages=[1]),
                read(2, "3+3", "6", "correct", pages=[2]),
                read(3, "4+4", "7", "wrong", mark="×", pages=[2])]
        engine, calls = provider({"items":rows, "more":False})
        app.state.worker.mistake_extractor = engine
        response = client.post(url+"/recognize", headers=command(h),
            json={"input_revision":1, "mode":"assisted"})
        assert response.status_code == 200
        run_due(app.state.worker)
        result = client.get(url, headers=h)
        assert result.status_code == 200
        data = result.json()
        print("input", len(rows), "provider_calls", len(calls), "phase", data["phase"])
        print("receipt", [(e["number"],e["state"]) for e in data["entries"]])
        with app.state.database.session_factory() as db:
            for model in (MistakeAttempt, LearningRecord, ReviewItem, ReviewFeedback):
                print(model.__name__, db.scalar(select(func.count()).select_from(model)))
PY
```

## B · 登记材料可用性

只在本地读取清单与文件计算 SHA-256。检查别名文件对本机清单的一致性，不重新判定像素等价、文档族或题目内容。

```bash
python3 - <<'PY'
from hashlib import sha256
import json
from pathlib import Path
def fingerprint(path):
    return sha256(Path(path).read_bytes()).hexdigest()
registry = json.loads(Path("specs/references/education-20261212/CORE-CASE-ASSETS.json").read_text())
path = Path(registry["local_manifest_path"])
assert fingerprint(path) == registry["local_manifest_sha256"]
manifest = json.loads(path.read_text())
registered = {r["asset_id"]: r["sha256"] for r in registry["assets"]}
actual = {r["asset_id"]: fingerprint(r["path"]) for r in manifest["assets"]}
assert len(actual) == len(registered) == 66 and actual == registered
assert fingerprint(manifest["pdf"]["path"]) == registry["pdf_source"]["sha256"]
aliases = manifest["historical_aliases"]
assert len(aliases) == 2 and all(fingerprint(a["path"]) == a["sha256"] for a in aliases)
print("manifest=1 image_inputs=66 pdf_source=1 aliases=2 sha256_match")
PY
```
