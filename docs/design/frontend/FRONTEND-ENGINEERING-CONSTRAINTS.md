# Push Kids frontend engineering contract

## Constraint identity and approval

- Frontend engineering scope: PRESENT
- Constraint status: APPROVED
- Constraint revision: FEC-20261107-AGENT-DEVICE-MATRIX-03
- Owner: 产品负责人（用户）
- Approved by: 产品负责人（用户）
- Approved at: 2026-11-07
- Approval evidence: 用户“批准 GOV-004-SPEC-01，按此更新”，见 [GOV-004](../../../specs/completed/GOV-004-AGENT-DEVICE-CHECK-MATRIX.md)。既有原生几何、可访问性和资源预算沿用。
- Superseded revision: FEC-20261007-NATIVE-GEOMETRY-02（仅替换当前设备和视口检查范围）
- Related frontend design baseline: FDB-20261107-05
- Applies to: `apps/miniprogram`

## Engineering priorities and stack boundary

- Runtime is native WeChat Mini Program using WXML, WXSS, CommonJS JavaScript and platform APIs.
- Server is authoritative for identity, authorization, learning facts, job state, review state and reports.
- Client pages map gestures to API operations and render explicit states; they do not own business policy.
- Do not add a cross-platform framework, chart library, state framework or rich-text renderer without an approved Spec.

## Information architecture and action hierarchy

2026-10-24已批准文案附加条款：[UI文案减法要求](prototypes/DREV-20261024-FOOTPRINTS-MINIMAL-01/UI-COPY-REQUIREMENTS.md)，对应[SPEC-20261024-FOOTPRINTS-MINIMAL-UI-01](../../../specs/completed/FEAT-012-FOOTPRINTS-MINIMAL-UI.md)及DREV01；产品负责人明确回复“批准 Spec01 + DREV01，按此实施并合并 UI 规范”。本条不改变 FEC 主revision、预算或授权/错误恢复合同。

- 每次 UI 变更按[通用设计“界面文案与减法”](FRONTEND-DESIGN.md#界面文案与减法)执行删字检查；文案、必要后果与真实未知状态由该正文统一约束，不维护重复清单。2026-11-05批准[工作日备注Spec01 / DREV03](../../../specs/completed/FEAT-001-WORKDAY-COPY-CLEANUP.md)后，维护年份/假想后果备注与同一异常重复说明也按该规则删除；FEC主revision与必要授权/错误恢复合同不变。
- 删除文案同步收紧布局、清除空容器和无消费者样式，保留44px/14px下限。用真实操作及当前视口矩阵的原生渲染验证，不新增逐字镜像测试；不以“可能有人不懂”为由堆提示。

- Primary tabs are 今日、错题集、记录、报表、设置 under the approved [6B menu amendment](prototypes/DREV-20261212-NAVIGATION-01/FRONTEND-SPEC.md). Today hosts schedules. The former calendar route validates old links and forwards them to Today. Onboarding, submission, confirmation, family application and approval are deep flows.
- Each page exposes one dominant action. Secondary and destructive actions are visually separated.
- Manager-only actions may be hidden for usability, but server authorization remains authoritative.

## Design tokens and component contracts

- Styles are layered: `presentation/theme/registry.js` owns semantic values; `tools/gen_theme_styles.py` derives `styles/tokens.wxss` for first paint. `styles/atoms.wxss` owns shared components, `styles/theme.wxss` approved material differences, and page `.wxss` page-only geometry. `app.wxss` imports the layers and keeps compatibility shims.
- Global semantic colors, spacing, radii, typography, elevation, motion, assets and safe-area roles have one authority in the theme registry. Pages consume roles and must not redefine them. This extension is approved by DESIGN-002 Spec08 / Architecture01; the existing FEC budgets remain unchanged.
- Approved [DESIGN-003 Spec01 / DREV09](../../../specs/completed/DESIGN-003-THEME-VISUAL-REFINEMENT.md) distinguishes decorative card/feedback edges from fields, selection, focus, errors and chart guides. Registry supplies the decorative edges and the upload art role; only the original theme supplies upload art, with local camera glyph fallback. The record menu anchors independently of the full-width image, and the fixed report title uses full-width reflow. The original design exports are frozen. Future routine checks use the current viewport matrix below.
- Approved [DESIGN-004 Spec01](../../../specs/completed/DESIGN-004-HEADER-BLEND.md) owns the shared header material and layout. The WXML include `presentation/theme/header-art.wxml` renders a decorative, assistive-technology-hidden `widthFix` image. `styles/theme.wxss` owns canvas-colored feathering and fallback foreground colors. The five tab headers overlay their content while subpages flow text ahead of the image. The record menu remains a separate foreground layer. Use the native geometry, screenshot and tap checks linked in the [header evidence](../../../specs/evidence/design004-20261107/README.md).
- Pages must not create near-duplicate token scales. Reusable components require shared product semantics, not visual similarity alone.
- Original radii use 8/12/16/24/32/40/999rpx. Spec08 additionally approves theme-owned 28/44/48rpx roles; other intermediate values still require approval.
- Icons come from `tools/gen_icon_styles.py` (24×24, stroke 1.8; limited filled dots). It generates one glyph body per icon and shared sizing styles; `theme-icon` applies semantic tones, including fixed per-theme unknown-subject fallbacks. Emoji, text icons, icon fonts and duplicated palette sets are forbidden. Both glyph and token generators must be idempotent.
- Legacy CSS variable aliases in `styles/tokens.wxss` are a temporary compatibility layer owned by the PKDS rollout Spec and must be removed before public release.
- Touch targets are at least 44 logical pixels; body text is at least 14px; color is never the sole state indicator.

## State ownership and data flow

- Remote business state lives on the server. Page `data` owns transient view/form state.
- Local storage may contain only selected child, safe display preferences and explicitly development-only identity fixtures.
- Network access goes through `utils/api.js`; production identity is injected by the trusted platform boundary and never derived from local family IDs.
- Requests prevent stale-response overwrite, duplicate submission and late async results after cancellation.

## Forms, mutations, and destructive actions

- Forms preserve user input on recoverable errors, expose pending state and block duplicate submit.
- Server validation is authoritative; field errors are shown next to the relevant input where possible.
- Removal of a member/child/record and permission reduction require impact text and confirmation.
- Optimistic Todo feedback rolls back on failure; identity, membership and payment-like operations are never optimistic.

## Complete UI states and recovery

- Every remote surface covers loading, content, empty, error, unauthorized/forbidden, not-found and retry where applicable.
- Analysis states are 等待分析、正在分析、待确认、失败、已取消、已确认; fabricated percentages are forbidden.
- Share/application surfaces cover expired, revoked, pending, approved, rejected and duplicate request states.
- Failed AI analysis retains original evidence and offers retry or manual recording.

## Responsive layout, content, and input modes

- Use the [current portrait viewport matrix](FRONTEND-DESIGN.md#9-视口与适配) with safe-area insets.
- Layout is single column with maximum content width 480px; long CJK labels wrap and key actions remain reachable with the keyboard open.
- Ordinary pages and sheets never require horizontal dragging to find a field, date, option, or action. Seven-day, three-range, three-subject and seven-weekday controls use shrinkable tracks and remain fully visible.
- The 100-day report is the single approved horizontal gesture surface: it paginates inside its own swiper as 30/30/30/10 items, while the root page remains horizontally fixed.
- Native buttons define width/min-width, margin, padding, box sizing and line height for their role. Circular controls keep equal computed width and height and cannot shrink inside flex layouts.
- In a two- or three-column selector, the track owns its width and the native button fits that track with border-box sizing. Buttons in one row differ in rendered width by at most 1 logical pixel, with at least 8px between adjacent button edges and between rows; a partial final row retains the same column width. No selector or child may overlap or extend past the content boundary.
- A one-entry dropdown selector fills its entire content row, and its opened option list stays within that row and the viewport; each option is at least 44px high. The partial-row check applies only where a multi-column selector actually has a partial row. Verify the rendered native width: a WeChat button's default maximum can silently shrink a `width: 100%` selector, so source CSS alone is insufficient.
- An item-level ellipsis action is a fixed 44×44 logical-pixel target (±1px native-renderer tolerance), never a flex-growing sibling. Reserve its width in the adjacent title layout so long text and metadata remain readable. The anchored menu must remain inside the viewport.
- Hiding horizontal overflow is not acceptance evidence. At each required viewport every required control must stay within its container with at most 1px tolerance, and every regular touch target remains at least 44px.
- Every changed selector/action group requires WeChat native-node rectangle evidence at each required viewport, including each applicable filter state, long text and an open action menu. Assert dimensions, equal columns where applicable, horizontal/vertical gaps, overlap, containment and text clearance; retain screenshots for reading and wrapping review. Static CSS assertions, HTML previews and screenshots without native node rectangles cannot pass this geometry gate.
- Landscape needs a safe return/basic-action path but no dedicated MVP composition.

## Accessibility and inclusive content

- Use native controls and semantics where possible; preserve logical reading order, visible focus, accessible names and non-color status cues.
- Toast is supplemental; critical errors remain visible in the page.
- Content avoids ranking, mastery claims, blame, coercive streaks and gender/relationship stereotypes.

## Localization, formatting, and time

- Current locale is simplified Chinese; dates/times use server canonical values and display in Asia/Shanghai unless a later Spec opens multi-timezone support.
- Preserve `occurred_at` and `created_at`. User-entered relationship labels and long knowledge names wrap safely.
- Localization is deferred, but UI must not concatenate fragments that make later translation impossible.

## Browser, device, and progressive enhancement

- Supported runtime is the current production WeChat client on representative iOS and Android devices plus WeChat DevTools.
- Routine Agent checks use the iPhone-focused viewport matrix. Where release or a task requires physical platform testing, use iPhone 14 or later (excluding mini) for iOS and a non-Huawei device for Android.
- Optional APIs require feature detection and an actionable fallback; unavailable camera/album access must not block manual text input.
- Web, desktop and dedicated tablet layouts are outside MVP scope.

## Performance and resource budgets

- Initial tab package budget retains the existing validator's stricter **1,500,000-byte** source limit (the former “1.5 MiB” wording does not raise it); no chart framework in MVP. Spec08 adds≤150,000 bytes of five-theme artwork,≤230,000 bytes total net growth, a32,000-byte theme presentation payload and256-byte preference cap; nonasset net growth target≤80,000 bytes.
- List pages paginate or cap rendered history; uploads use bounded count/size and show real byte progress only when available.
- Avoid request waterfalls, duplicate polling, unbounded timers, base64 media persistence and large child images in page state.
- `FEC-PERF-READ-001`: a page never downloads complete history to build an aggregate or first screen;
  it consumes a server aggregate or a hard-bounded cursor page.
- `FEC-PERF-READ-002`: cursor state is remote state keyed by family/child/filter/range/load generation;
  context changes invalidate it and stale or duplicate responses cannot append.
- `FEC-PERF-READ-003`: page data and native node count remain bounded. More rows load only after the
  approved user action; a failure retains already loaded rows and uses an existing recoverable error path.
- `FEC-PERF-READ-004`: counts, units, range and truncation metadata shown together come from one server
  contract. Partial or inconsistent aggregates degrade explicitly and are never silently presented as complete.

## Client security, privacy, and trust

- The client never authorizes a family, child, role or manager action; all checks occur at the server boundary.
- Child images, OpenID, tokens, share tokens, AppSecret and raw model payloads never enter local storage, analytics, logs or error copy.
- Untrusted text uses normal text binding, never rich HTML. Share previews expose only minimum approved family/child labels.

## Tables, charts, and data integrity

- Use text/tables for exact comparison and simple CSS bars only when visual encoding improves a named decision.
- Reports state time range, units, missing data and timezone; essential values do not depend on hover or color.
- No mastery rate, ranking, child comparison, decorative pie chart or 3D chart.

## Motion, media, and generated/AI content

- Routine feedback uses restrained 150–240ms motion and remains usable with reduced motion.
- AI text is labelled “AI 整理草稿”; only parent confirmation creates formal records or deterministic review items.
- Media remains private, shows safe thumbnails only, and provides clear upload/failure/cancel states.

## Observability and analytics

- Release/error events use safe correlation IDs and state/error codes; no child content, identity token or media path is emitted.
- Events are deduplicated across page re-render/re-entry and cannot block the primary action.
- Product analytics are deferred until a privacy-approved schema and consent/retention policy exist.

## Verification matrix and commands

| Dimension | Required evidence |
|---|---|
| unit/state/contract | `npm test` |
| static mini-program rules | `npm run lint:miniapp` |
| repository validator | `uv run python tools/validate_miniprogram.py` |
| design evidence integrity | `uv run python tools/validate_design_evidence.py --manifest <APPROVAL.md>` |
| icon asset reproducibility | `uv run python tools/gen_icon_styles.py` then confirm an empty diff |
| theme roles/resources/contrast/boundaries | `node tools/check_themes.js`; token generator idempotence; canonical registry derives all six-theme checks |
| architecture boundaries | `uv run python tools/check_architecture.py` |
| device/visual | WeChat DevTools compile/preview plus representative physical-device smoke where release or task scope requires it |
| viewport/state | Current matrix for each of six themes and changed states. A full pass over 17 routes and 8 shared states is 300 groups across the two current viewports. HTML is auxiliary and synthetic fixtures cannot establish device or business end-to-end acceptance. |
| native control geometry | Native rectangles at each required viewport and automated dimension/gap/overlap/containment assertions for changed selector/action groups |
| privacy/authorization | contract/integration tests plus manual bundle/log inspection |

## Design evidence, exceptions, enforcement, and review

- A visible change requires a repository-local editable SVG or self-contained HTML source, exact required
  viewport/state PNG exports, matching SHA-256 values and explicit approval of the Task Spec revision + DREV.
- Figma, external design URLs, node IDs and tool-availability waivers are not required. Historical Figma and
  waiver records remain audit evidence but do not constrain new implementation or release work.
- Repository previews do not replace WeChat native geometry, interaction, accessibility or device checks.
- Other engineering deviations still require an approved Spec with owner, risk, expiry and remediation.
  Review checks design alignment, complete states, security/privacy, budgets and evidence.

## Constraint verification checklist

- [ ] Affected state/form ownership and error recovery are tested.
- [ ] Required viewport and device evidence is retained.
- [ ] Native selector/action rectangles pass equal-width, gap, fixed-target, no-overlap and containment checks at all three viewports.
- [ ] Touch, text, semantics and non-color cues are manually checked.
- [ ] Package/resource budgets are measured for material changes.
- [ ] Logs, local storage, share payloads and analytics contain no prohibited data.
- [ ] AI output remains labelled and editable until parent confirmation.
- [ ] Deviations are approved, owned and time-bounded.
- [ ] Editable design sources and approval exports exist and their SHA-256 values match the manifest.
