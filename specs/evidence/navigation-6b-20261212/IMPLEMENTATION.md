# Navigation 6B implementation evidence · 2026-12-12

Assigned scope: NAV-SIMPLIFICATION-SPEC-01 / NAV-SIMPLIFICATION-ARCH-01,
DREV-20261212-NAVIGATION-01, local 6B integration only. No deployment, business
API/schema change, production-data access, independent review or native acceptance
was performed by this implementation slice. The existing working tree already
contained 6A, mistake notebook, automatic intake and Today schedule changes; those
changes were preserved. Starting HEAD: `fdd14d497ec69dd7dabdb6dd25223e04a6b12d16`.

## Changes

- `app.json`, `custom-tab-bar/index.js/index.wxml`: final five paths/labels,
  second tab mistake notebook, generated correction-notebook semantic glyph,
  route-derived selection and accessible current-page/badge labels. The record
  badge remains keyed by `records`; calendar badges cannot migrate to mistakes.
- `pages/calendar/index.*`: replace the old schedule host with a read/write-free
  compatibility adapter. Await bootstrap, validate bounded date/event/child/source
  and optional family, consume legacy create once, forward to Today. Invalid links
  show an error after fallback. A failed switch clears the shared intent and retains
  the original query for explicit retry. Today remains the sole schedule editor.
- `pages/today/index.js`: path-derived selected tab and existing schedule-intent
  contract carries the legacy create flag; native schedule permissions still own
  whether the editor can open.
- `pages/mistakes/index.*`: tab host now has the shared brand/theme header and
  grade-confirmation bridge, tab safe-area clearance, bootstrap/family lifecycle
  guarding, and an add intent scoped to family, actor/role, selected child with
  a 60-second expiry. The list route uses switchTab; detail uses navigateTo.
- `pages/records/index.js/index.wxml`: approved title `记录`; consume the add intent
  once after loading the valid child. Reject stale/read-only/busy requests. Existing
  input requires confirmation, remains in the original form, and cancellation
  returns to the initiating mistake tab. No material is copied to the mistake form.
- `pages/reports/index.js`, `pages/settings/index.js`: route-derived tab selection.
- `tools/gen_icon_styles.py`, generated `presentation/theme/glyphs.js` and
  `styles/icons.wxss`, `tools/gen_tabbar_icons.py`: one glyph authority for the
  correction notebook and its two 72px PNG exports. Removed the two unreferenced
  runtime `assets/tab-calendar*.png`; historical release manifests were preserved.
- `tools/validate_miniprogram.py`: final tab contract; `tools/theme_native.js`:
  capture-time tab path list updated only. Its legacy calendar fixture scenarios
  require adaptation before claiming native 6B acceptance.
- Targeted frontend tests and obsolete calendar-host assertions updated to the
  approved compatibility behavior. `pages/records/mistakes.js` was not edited;
  its existing openNotebook method consumes the updated actions.open contract.

## Observed checks

| Command | Actual result / evidence |
| --- | --- |
| `node --test tests/frontend/navigation-6b.test.js` before production edits | Six tests failed, zero passed: [red.log](red.log). Additional risk coverage was added after implementation; no claim that those later tests were observed Red. |
| `node --test tests/frontend/navigation-6b.test.js tests/frontend/navigation-simplification.test.js tests/frontend/today-schedules.test.js tests/frontend/schedule-panel.test.js` | PASS 44/44: [targeted-green.log](targeted-green.log). |
| `npm test` final | PASS 504/504: [npm-green.log](npm-green.log). First implementation run retained seven outdated calendar/selection assumptions: [npm-first.log](npm-first.log). |
| `npm run lint:miniapp` | PASS, exit 0: [eslint.log](eslint.log). |
| `uv run python tools/validate_miniprogram.py` | PASS, 22 pages, 1,486,265 source bytes: [static.log](static.log). This measures the concurrently integrated tree at check time. |
| `node tools/check_themes.js` | PASS, six themes: [themes.log](themes.log). This is a static registry/resource check, not native visual acceptance. |
| `uv run python tools/validate_design_evidence.py --manifest docs/design/frontend/snapshots/UI-001/DREV-20261212-NAVIGATION-01/APPROVAL.md --check-current-policy` | PASS: [design.log](design.log). |
| `uv run ruff check tools/gen_icon_styles.py tools/gen_tabbar_icons.py tools/validate_miniprogram.py` | PASS, `All checks passed!`. |
| `git diff --check`; `node --check tools/theme_native.js` | Both ran, exit 0, no output. |
| `uv run python tools/gen_icon_styles.py` | PASS, 50 glyphs. |
| `uv run python tools/gen_tabbar_icons.py`, then temporary `--with cairosvg` retry | FAIL: project lacks CairoSVG; temporary package resolved but system Cairo was unavailable. Generated only the two new PNGs from the same canonical glyph with the available local Sharp renderer. Sizes: 924 and 935 bytes. The existing Python generator remains usable where Cairo is installed. |

Runtime route search found no remaining internal calendar switchTab caller. Backend
notification links retain `/pages/calendar/index`, now handled by the compatibility
adapter. Existing review-card → suggested-question → return behavior was kept;
no new review-card mistake entry was invented.

## Remaining work owned by integration

Native 390×844 / 430×932 six-theme geometry/screenshots and action/reader/device
acceptance: NOT_RUN by this slice. Independent R2 review: NOT_RUN by this slice.
Cloud API/version match and cloud delivery: NOT_RUN; required before release,
and no release was authorized. Main Feature/Behavior/Architecture/FDB/FEC/UI/Spec
current-state closure is assigned to the parent integration agent. The source
budget has 13,735 bytes of headroom at the recorded measurement; subsequent
concurrent edits require the final integrated budget check. No competition entry.
