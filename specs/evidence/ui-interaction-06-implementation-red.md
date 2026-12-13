# UI06 implementation Red — 2026-12-13

- Baseline: 8c2ff993, clean shared tree before this task.
- Production: unchanged schedule-panel WXML/WXSS at baseline.
- Command: `node --test tests/frontend/schedule-panel.test.js`.
- Actual: exit1, 21 tests, 20 PASS / 1 FAIL / 0 SKIP.
- Expected failure: `schedule header exposes Add before a separate trailing fold control`.
- Assertion: `Add must precede the trailing fold action in reading and interaction order`.
- Cause: baseline has the arrow inside the title control before Add; no separate trailing control.
- Other twenty existing schedule controller/redirect cases passed. This is a real changed-contract Red, not an existing failing baseline.
- No production/business logic modified at this Red point. API/data/permission/state semantics remain outside the UI06 delta.
- Resource baseline independently counted 1,542,966B before implementation, already above the unchanged1,500,000B cap; Education/shared increments are not UI06 delivery evidence.
