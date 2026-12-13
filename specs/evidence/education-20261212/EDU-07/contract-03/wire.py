"""Read-only synthetic checks of 07 JavaScript against 00's strict Python models."""

import json
import subprocess
from pathlib import Path

from push_kids.curriculum_progress.contracts import BackfillConfirm, Select, Select03
from push_kids.learning.education_contracts import ReceiptRefPage, SaveReceipt, SelectionReceipt
from push_kids.material_analysis.contracts import BatchSnapshot, CancelPending, Capabilities03

ROOT = Path(__file__).resolve().parents[5]
JS = """
const {learningView, selectBackfill, confirmBackfill} =
  require("./apps/miniprogram/pages/submission/intake.education");
const [cap, batch, snapshot, refs, details, selections] = JSON.parse(require("fs").readFileSync(0));
const view = learningView(cap, batch, () => true);
const progress = {revision: 4, coverage_revision: 7, complete:true, status:"confirmed"};
const page = {snapshot, coverage_revision:7, eligible_count:124, complete:true};
const choose = (...args) => selectBackfill(cap, progress, page, ...args);
(async () => {
  const listed = await view.page(async () => refs);
  const receipts = [];
  for (const ref of listed.items) {
    receipts.push(await view.receipt(ref.operation_id, async id => details[id]));
  }
  const confirms = selections.map(selection => confirmBackfill(cap, selection, {
    selection, count:selection.next_count, confirmed_learned:true, occurred_at:batch.occurred_at
  }));
  process.stdout.write(JSON.stringify([view.cancel(), [
    choose("items",["c001"]), choose("chapter",[], "ch1"), choose("all",[]),
    choose("all",["c062"]), choose("chapter",["c062"],"ch1")
  ], confirms, receipts]));
})();
"""


def wire():
    evidence = Path(__file__).resolve().parents[2] / "EDU-00"
    cases = json.loads((evidence / "examples-02.json").read_text())["pass"]
    example = next(c["data"] for c in cases if c["schema"] == "SaveReceipt")
    delta = json.loads((evidence / "examples-03.json").read_text())["pass"]
    expected, all_except, chapter_except, roots, _ = (c[1] for c in delta)
    cap = Capabilities03(
        learning=True,
        writable=True,
        progress=True,
        auto_save=True,
        mistake=False,
        assisted=False,
        content_versions=[],
        contract_revision="EDU-CONTRACTS-03",
    )
    stamp = "2026-12-12T09:00:00+08:00"
    batch = BatchSnapshot.model_validate_json(
        json.dumps(
            {
                "batch_id": "b1",
                "intake_kind": "learning",
                "occurred_at": stamp,
                "created_at": stamp,
                "phase": "ready",
                "pages": [],
                "has_text": True,
                "question_count": 100,
                "target_count": 101,
                "remaining": 0,
                "issue": None,
                "continuation": None,
                "processed_units": 100,
                "shared_parent_count": 0,
                **{k.removeprefix("expected_"): v for k, v in expected.items()},
            }
        )
    )
    root = {**roots["items"][0], "state": "committed"}
    refs = ReceiptRefPage.model_validate_json(
        json.dumps(
            {
                "items": [{**root, "operation_id": "auto-B002"}, root],
                "next_cursor": None,
            }
        )
    )
    details = {}
    for ref, lines in zip(
        refs.items, [[dict(example["items"][0], item_id="n101")], example["items"]], strict=True
    ):
        details[ref.operation_id] = SaveReceipt.model_validate(
            {
                **example,
                "items": lines,
                "remaining": 0,
                "next_selection": None,
                "operation_id": ref.operation_id,
                "revision": ref.revision,
                "state": ref.state,
            }
        ).model_dump(mode="json")
    selections = [
        SelectionReceipt.model_validate(
            {
                **example["next_selection"],
                "count": n,
                "next_count": min(n, 100),
                "progress_revision": 4,
                "selection_token": ch * 43,
                "range_digest": ch * 64,
            }
        ).model_dump(mode="json")
        for n, ch in [(123, "a"), (23, "b")]
    ]
    payload = [
        cap.model_dump(),
        batch.model_dump(mode="json"),
        all_except["snapshot"],
        refs.model_dump(mode="json"),
        details,
        selections,
    ]
    out = subprocess.run(
        ["node", "-e", JS],
        cwd=ROOT,
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    cancel, choices, confirms, receipts = json.loads(out.stdout)
    command = CancelPending.model_validate(cancel)
    assert command.matches(batch) and cancel == expected
    for field in expected:
        key = field.removeprefix("expected_")
        assert not command.matches(batch.model_copy(update={key: getattr(batch, key) + 1}))
    for choice in choices[:3]:
        Select.model_validate(choice)
    for choice in choices:
        Select03.model_validate(choice)
    assert choices[3:] == [all_except, chapter_except]
    for request, selection in zip(confirms, selections, strict=True):
        parsed = BackfillConfirm.model_validate_json(json.dumps(request))
        assert parsed.selection_token == selection["selection_token"]
        assert parsed.range_digest == selection["range_digest"] and parsed.review_opt_in is False
    assert [len(SaveReceipt.model_validate(r).items) for r in receipts] == [1, 100]
    assert len({line["item_id"] for r in receipts for line in r["items"]}) == 101
    print(
        "C01 original + 4 changed clocks, C02 3 old / 5 new modes + 100/23, C03 2 roots / 101 lines"
    )


if __name__ == "__main__":
    wire()
