# Changelog

All notable changes to the VATBuild API and MCP surface are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
The API is versioned at `/api/v1/`. Breaking changes require a version bump to `/api/v2/`.

---

## [Unreleased]

### Added

- Public instructions for `resolve_duplicate_line_review`: authenticated callers
  with `line_items:write` can record an explicitly user-confirmed decision to
  keep all repeated extracted rows, retain one selected row or review later.
  This is an extraction-data decision, not VAT eligibility or approval.
- Documentation of `get_invoice.data.duplicateLineReview`, including group/row
  IDs, original and current amounts, current decisions and provisional versus
  printed totals. Assistants should show the evidence, obtain confirmation and
  refresh the invoice before continuing VAT review.
- Guidance for the `confirmedAnswer` choices `ordinary_materials` (a separate
  ordinary-materials confirmation, not “No” to disability eligibility) and
  `concrete_delivery` (a concrete/boom pump charge within the same invoiced supply
  and delivery of concrete goods, without laying or installation). Confirm each
  line's facts; do not infer or copy these answers to other rows.

### Changed

- Consolidated `supplyType` alias normalisation (`materials_only`/`goods`/`goods_only`/`supply_only` → `materials`, `labor`/`labor_only`/`labour_only` → `labour`, `install`/`installation` → `installation_service`, `supply_and_fit` → `supply_and_install`, `professional`/`professional_service` → `professional_services`; case-insensitive, spaces/hyphens treated as underscores). Generic `service` is no longer documented as equivalent to `labour` and is classified from line text; use `professional_services` for architect, QS, surveyor, and PM fees. Callers passing `supplyType: "unknown"` with explicit supply-and-install wording or `contractor_installed` confirmation now receive the same supply-and-install routing as `null`.

### Clarified

- The repeated-line tool is non-billable even on success, but shares the default
  10 requests/minute write limit per API key (per user for OAuth/session callers).
  General MCP request limits still apply. A tool-level `RATE_LIMITED` result
  supplies the retry interval in its message.
- These entries document existing capabilities; they do not announce a
  production deployment, a release date or any API, entitlement or billing-policy
  change. Exact VAT questions unavailable through MCP still require web review.

---

## [1.1.1] — 2026-09-03

### Changed

#### REST API / MCP — `"self_build"` now rejected by `check_line_item` with `ROUTE_NOT_SUPPORTED`

The generic `"self_build"` route value is no longer accepted as input to
`POST /api/v1/check-line-item` (or the MCP `check_line_item` tool).
Submitting it now returns HTTP 400 with `error.code: "ROUTE_NOT_SUPPORTED"`,
the same response as `"developer"` and `"contractor"`.

**Why:** `"self_build"` is a combined placeholder that was previously a valid
project-level route before the wizard selects a specific scheme.
Allowing it as a `check_line_item` input re-enabled every text-sniffing
fallback in the classifier (the behaviour this workstream is removing).

**Action required:** Always pass one of the four specific route values:

| Value                 | VAT scheme                                                 |
| --------------------- | ---------------------------------------------------------- |
| `self_build_431nb`    | New-build self-build — services 0%, materials via VAT431NB |
| `self_build_431c`     | Conversion self-build — services 5% via VAT431C            |
| `self_build_standard` | Standard renovation — no relief scheme                     |
| `self_build_reduced`  | Empty-dwelling renovation — 5% reduced rate at source      |

---

## [1.1.0] — 2026-08-07

### Changed

#### REST API — `POST /api/v1/check-line-item` now requires `context.claimantRoute` _(breaking)_

`context.claimantRoute` is now a **required** field on `POST /api/v1/check-line-item`. Requests that omit it or pass `null` return HTTP 400 with `error.code: "MISSING_CLAIMANT_ROUTE"`.

Previously the field was accepted but optional; callers that omitted it received a silently degraded classification result (the classifier fell through to a default path). This change makes the requirement explicit so integration pipelines can detect and fix missing context rather than silently misclassifying items.

**Action required:** Ensure every `POST /api/v1/check-line-item` request includes `context.claimantRoute` set to one of the accepted values: `self_build_431nb`, `self_build_431c`, `self_build_standard`, or `self_build_reduced`.

#### REST API — New error codes on `POST /api/v1/check-line-item`

Two new `error.code` values are now returned by `POST /api/v1/check-line-item` alongside the existing `INVALID_INPUT`:

| `error.code`             | HTTP status | Meaning                                                                                                                                            |
| ------------------------ | ----------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `MISSING_CLAIMANT_ROUTE` | 400         | `context.claimantRoute` was absent or null.                                                                                                        |
| `ROUTE_NOT_SUPPORTED`    | 400         | `context.claimantRoute` is a recognised value (`developer`, `contractor`, `reverse_charge_cis`) but is not yet accepted as input to this endpoint. |

The OpenAPI spec's 400 response for this endpoint now lists all three codes in the `error.code` enum so generated clients can branch on them.

#### MCP — `poll_authentication` response shape _(breaking for clients reading `api_key` or `setup_instructions`)_

The `status: "ready"` response from the `poll_authentication` MCP tool no longer includes `api_key` or `setup_instructions`. These fields have been replaced by `key_retrieval_url`:

| Removed field        | Replacement                                                                       |
| -------------------- | --------------------------------------------------------------------------------- |
| `api_key`            | `key_retrieval_url` — a one-time browser URL the user opens to retrieve their key |
| `setup_instructions` | Config snippets are now shown on the key-retrieval page, not in the tool response |

**Action required:** Update any agent workflow that reads `response.api_key` from `poll_authentication`. Instead, surface `key_retrieval_url` to the user and instruct them to open it in a browser to retrieve their key and copy-paste the MCP config snippet.

The `status: "denied"` outcome is also now documented as a possible response value.

---

## [1.0.3] — 2026-07-30

### Added

#### Classification — four new HMRC-excluded blocked categories

The VAT classifier now automatically routes four additional categories of HMRC-disallowed items to `not_reclaimable` based on line-text matching, without requiring a `vatComplexTypeHint`. These checks fire before the main classification path and apply across all claimant routes.

| Category                                                                                        | HMRC basis                       |
| ----------------------------------------------------------------------------------------------- | -------------------------------- |
| Electric gate motor / automated gate components (motors, actuators, remote controls, intercoms) | HMRC DIY disallowable goods list |
| Separately invoiced transport / haulage (standalone haulage charges, freight, carriage charges) | HMRC DIY disallowable goods list |
| Broadband / telecoms connection (broadband installation, fibre, internet connection)            | HMRC DIY disallowable goods list |
| CCTV and video surveillance (cameras, NVR/DVR recorders, IP cameras, camera systems)            | Notice 708 §13.9                 |

Each blocked category returns a plain-English HMRC-referenced explanation in `rule.explanation`. When a blocked item appears on a mixed-supply line alongside qualifying works, the entire line is blocked and `rule.explanation` instructs the supplier to reissue separate lines.

Carve-outs preserved: manual/pedestrian gates without powered components remain reclaimable; delivery included on the same line as qualifying materials (e.g. "bricks with delivery included") remains qualifying; first-time electricity, gas, and mains water connections are qualifying utility connections; fire alarms, smoke detectors, CO alarms, intruder-alarm panels, and alarm bells are qualifying safety equipment.

**Action required:** None. Items previously misclassified as `hmrc_refund` or `supplier_correction` in these categories will now return `not_reclaimable` with a specific rule explanation. This is a classification accuracy improvement — no schema or API contract changes.

---

## [1.0.2] — 2026-07-30

### Added

#### Classification — five new HMRC-excluded blocked categories

The VAT classifier now automatically routes five additional categories of HMRC-disallowed items to `not_reclaimable` based on line-text matching, without requiring a `vatComplexTypeHint`. These checks fire before the main classification path and apply across all claimant routes.

| Category                                                                                                   | HMRC basis                                      |
| ---------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| Outdoor leisure facilities (outdoor swimming pools, hot tubs, jacuzzis, tennis courts)                     | Notice 708 §3.3.5                               |
| Electrically operated / motorised blinds and shutters                                                      | HMRC DIY disallowable list (updated March 2025) |
| Purchased plant, tools, and equipment (cement mixers, wheelbarrows, power tools)                           | HMRC DIY disallowable list                      |
| Demolition or site investigation before planning permission was granted                                    | Notice 708 §3.3.6                               |
| Soft furnishings (curtains, drapes) and garden items (outdoor furniture, gazebos, pergolas, summer houses) | HMRC DIY disallowable list; Notice 708 §3.3.5   |

Each blocked category returns a plain-English HMRC-referenced explanation in `rule.explanation`. When a blocked item appears on a mixed-supply line alongside qualifying works, the entire line is blocked and `rule.explanation` instructs the supplier to reissue separate lines.

Carve-outs preserved: manual (non-motorised) blinds remain reclaimable; plant hire with operator follows the existing `plant_hire` vatComplexType path; post-planning demolition remains zero-rated on 431NB; curtain poles/tracks and integral outbuildings follow their existing vatComplexType paths.

**Action required:** None. Items previously misclassified as `hmrc_refund` or `supplier_correction` in these categories will now return `not_reclaimable` with a specific rule explanation. This is a classification accuracy improvement — no schema or API contract changes.

### Changed

#### MCP tool descriptions — internal implementation references removed

Tool descriptions visible to AI agents and MCP clients no longer reference internal implementation details:

- `route_line_item` description no longer names the internal persistence function.
- `answer_vat_complex_question` and `reclassify_companion_items` descriptions no longer name the internal recalculation function.
- `check_line_item` rate-limit description no longer names internal subscription plan tier identifiers; it now reads "paid subscribers are exempt".
- The MCP server initialisation error message is now `{ error: "service_initialising", retryable: true }` (previously referenced internal architecture).

**Action required:** None. These are description and error-message text changes only; no schema, input, output format, or agent workflow is affected.

---

## [1.0.1] — 2026-07-29

### Changed

#### MCP — anonymous `initialize` is allowed again _(reverts a [1.0.0] breaking change)_

[1.0.0] announced that `initialize` without a `Bearer` token would return `HTTP 401`. That
change has been reverted. `initialize` is now unauthenticated for all clients, and auth is
enforced inward at the individual tool calls that require it. Two distinct responses:

- **No `Authorization` header at all** — a gated `tools/call` returns `HTTP 200` with a
  JSON-RPC `result` whose body is `{ "status": "registration_required", "url": …,
"retryAfterRegistration": true }`. There is no `ok` field and no `WWW-Authenticate`
  header. Present the `url` to the user and retry the original call once they have a key.
- **An invalid, expired or revoked `Bearer` token** — returns `HTTP 401` with
  `WWW-Authenticate: Bearer resource_metadata=…` (RFC 9728) and
  `{ "ok": false, "error": { "code": "UNAUTHORIZED", … } }`. This is the only response that
  triggers OAuth discovery / token refresh.

**Action required:** none. The `Bearer`-on-`initialize` migration described in [1.0.0] is no
longer necessary; clients that already implemented it continue to work unchanged.

### Fixed

#### Docs — `check_line_item` response shape corrected

The `check_line_item` Outputs reference contained several inaccuracies. No server behaviour
changed; these are documentation corrections only.

- `outcome.reviewStatus` is `pending` | `approved` | `no_action`. The previously documented
  `rejected` and `awaiting_correction` values are not returned by this tool.
- `outcome.claimRoute` documents all ten reachable values; `input_tax`, `input_tax_blocked`,
  `reduced_at_source` and `undercharged_vat` were previously omitted.
- `outcome` is an object, not a string enum. Its sub-fields are now listed individually, and
  the example response shows the full shape including `claimantReclaimBasis`,
  `supplierInvoiceRate` and `noActionNote`.
- Removed references to a `vatComplexType` response field, which this tool does not return.
  For `pending_complex_answer` items, read `rule.label` / `rule.explanation`.
- `LineItem.reviewStatus` in the OpenAPI spec now includes `no_action` and `rejected`.
  `rejected` is a reviewer-set state present on stored items returned by `list_line_items`;
  it is never returned by `check_line_item`. The enum previously omitted it, which would
  cause a generated validator to reject a legitimate response when a reviewer rejects an item.
- `outcome.noActionNote` is always present. Corrected the polarity of the rule: the field
  is non-`null` only on `pending_complex_answer` outcomes (where it holds the question to
  resolve or a potential-overcharge warning), and `null` on every other outcome including all
  `no_action` ones. The two pending-workflow examples now show the real non-null strings.
  `outcome.claimantReclaimBasis` and `outcome.supplierInvoiceRate` are now listed in the
  Outputs table.
- The Complex-VAT question workflow is split by tool: `check_line_item` responses carry no
  `vatComplexType` field — read `rule.label` / `rule.explanation`. Only `list_line_items`
  items carry `vatComplexType`. Both worked examples now show the real `{ ok, data }` envelope.
- `route_line_item`, `answer_vat_complex_question` and `reclassify_companion_items` Outputs tables
  now show the `{ ok, data }` envelope. `claimRoute`, `reviewStatus`, `claimantReclaimBasis` and
  `supplierInvoiceRate` were documented as top-level fields on `route_line_item`; they only ever
  existed under `data.outcome`. `answer_vat_complex_question` always returns `firedRuleId: null`
  and `rule: null`, which was undocumented.
- `list_projects.lineItemCounts.approved` counts `reviewStatus = "approved"` only. Items with
  `no_action` or `rejected` are in neither bucket, so `total − approved` overstates outstanding work.

---

## [1.0.0] — 2026-07-23

Initial public release of the VATBuild v1 REST API and MCP server.

### Changed

#### MCP — `initialize` now requires authentication _(breaking for anonymous session clients)_

Spec-compliant MCP session clients (Claude Desktop, ChatGPT connector) that send
`initialize` without a `Bearer` token now receive `HTTP 401` with a
`WWW-Authenticate: Bearer resource_metadata=…` header, triggering the OAuth
discovery flow (RFC 9728).

**Who is affected:** Clients that relied on anonymous `initialize` to start a
session and then call public tools like `check_line_item`.

**Who is not affected:**

- Stateless HTTP callers (curl, REST pipelines) that POST directly to `/mcp`
  without an `initialize` step — these are unaffected.
- Callers that already present a valid `Bearer` key on `initialize`.

**Migration:** Add a `Bearer` key to the `initialize` request (and all subsequent
requests in the session), or switch to the stateless HTTP pattern for public
tool calls.

#### `check_line_item` / `route_line_item` / REST `POST /api/v1/check-line-item` — new `warnings` response field

`ok: true` responses now include an optional top-level `warnings` array when the
request contained stale or deprecated input values that were accepted but may have
caused misclassification.

**Shape:** `warnings?: Array<{ code: string; message: string }>`

**Current warning code:**

| `code`                | Trigger                                                                  | Effect                                                                                                          |
| --------------------- | ------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------- |
| `ESM_STATUS_V2_VALUE` | `item.esmStatus` is `"none"` or `"supply_and_install"` (stale v2 values) | Value treated as `null` (non-ESM); ESM supply-and-install items are misclassified until the pipeline is updated |

**Action:** Check every `ok: true` response for a non-empty `warnings` array. If
present, update your extraction pipeline to emit `"qualifying_esm"` for ESM
supply-and-install items and `null` for non-ESM items. For `route_line_item`, a warning
means the misclassification has been **persisted** to the project — re-route the item
after correcting the pipeline.

#### MCP — `list_projects` new filter parameters

`list_projects` now accepts an optional `filter` object with the following fields:

| Field                    | Type      | Description                                                                                          |
| ------------------------ | --------- | ---------------------------------------------------------------------------------------------------- |
| `outstandingActionsOnly` | `boolean` | When `true`, returns only projects with at least one VAT action badge in `"action"` status.          |
| `journeyStatus`          | `string`  | Filter by journey stage (`"not_started"`, `"in_progress"`, `"ready"`, etc.).                         |
| `minReadinessScore`      | `number`  | Return only projects whose readiness score is ≥ this value. Projects with a null score are excluded. |

All three fields are optional and can be combined. Omitting `filter` entirely returns all projects (existing behaviour, unchanged).

Each project in the response now also includes a `journeyStage` field computed from the project's current state.

### Added

#### REST API — `POST /api/v1/check-line-item`

- **Public, stateless VAT classification endpoint.** Classifies a single UK construction invoice line item against HMRC Notice 708 rules.
- Accepts `context` (project type, claimant route, building type, new dwelling flag) and `item` (line text, net amount, VAT charged, supply type, taxonomy identifier, complex-VAT type hint, ESM status, confirmed answer, invoice-level context flags).
- Returns `outcome.claimRoute`, `reclaimAmount`, `firedRuleId`, and `rule` (label, HMRC notice reference, plain-English explanation).
- No authentication required. No data persisted. Safe for batch and speculative use.
- Rate limited: 60 req/min per IP.

#### REST API — `GET /api/v1/reference/routes`

- **Public reference endpoint.** Returns all claimant-route configurations (`self_build_431nb`, `self_build_431c`, `self_build_standard`, `self_build_reduced`, `developer`, `contractor`).
- Full configuration returned for all callers (no lite/full tier — claimant routes are low-sensitivity reference data).
- Cached publicly for 1 hour (`Cache-Control: public, max-age=3600`).
- Rate limited: 20 req/min per IP.

#### REST API — `GET /api/v1/reference/work-packages`

- **Tiered reference endpoint.** Returns the standard work-package library.
- Anonymous and free-plan callers receive a lite response (category headings and counts only).
- Paid-plan callers receive the full response (VAT treatment, claim route, HMRC guidance for each package).
- Rate limited: 20 req/min.

#### REST API — Authenticated project and invoice endpoints

- `POST /api/v1/projects` — Create an org-scoped construction project with synchronous VAT estimate. Scope: `projects:write`.
- `GET /api/v1/projects` — List all projects in the caller's organisation.
- `GET /api/v1/projects/:id/estimate` — Derive VAT estimate for an existing project. Scope: `projects:read`.
- `GET /api/v1/projects/:id/line-items` — Paginated list of classified invoice line items.
- `POST /api/v1/invoices` — Submit an invoice reference for AI extraction (phase-gated on assessment status). Scope: `invoices:write`.
- `POST /api/v1/invoices/lock` — Lock assessment once all line items are reviewed. Scope: `invoices:write`.
- `GET /api/v1/jobs/:jobId` — Poll async extraction/classification job status. Scope: `projects:read`.

#### MCP Server — `POST /mcp`

- **Streamable HTTP transport** (JSON-RPC 2.0, stateless mode). Single endpoint for all MCP communication.
- Supports both SSE-streamed and plain JSON responses depending on the client's `Accept` header.

#### MCP Tool — `check_line_item` (public)

- Equivalent to `POST /api/v1/check-line-item`. Same Zod schema, same engine. No data stored.
- Result returned directly as a JSON text content block (not the `{ ok, data }` REST envelope).

#### MCP Tool — `route_line_item` (requires auth, `line_items:write`)

- Classifies a line item and persists the VAT routing decision to the specified project.
- Rate limited: 10 req/min per key (in addition to the MCP HTTP-level limiter).

#### MCP Tool — `answer_vat_complex_question` (requires auth, `line_items:write`)

- Submits a confirmed answer to a complex-VAT question for a line item in `pending_complex_answer` state.
- Returns `crossItemContextRequired: true` when invoice-level context must be propagated to companion items.
- Rate limited: 10 req/min per key.

#### Authentication

- Bearer API key format: `vb_live_<64 hex characters>`.
- Only the SHA-256 hash of the key is stored — plaintext returned once at creation, never again.
- Keys are org-scoped (`orgId` FK). A key cannot access data from a different organisation even if the key owner is a member of that organisation.
- Scopes: `projects:read`, `projects:write`, `invoices:write`, `line_items:write`.

#### Response envelope

- All `/api/v1/` endpoints use `{ ok: true, data: {...} }` on success and `{ ok: false, error: { code, message } }` on error.
- Error codes stable within `/api/v1/`: `INVALID_INPUT`, `NO_ORG`, `UNAUTHENTICATED`, `INVALID_API_KEY`, `INSUFFICIENT_SCOPE`, `ACCESS_DENIED`, `NOT_FOUND`, `ASSESSMENT_NOT_CONFIRMED`, `LINE_ITEMS_NOT_REVIEWED`, `RATE_LIMITED`, `QUOTA_EXCEEDED`, `SERVICE_UNAVAILABLE`, `INTERNAL_ERROR`.

#### Daily AI extraction quota

- Free-plan organisations: 25 extraction jobs per day.
- Paid-plan organisations: 200 extraction jobs per day.
- Quota resets at UTC midnight. Counter only increments for actually-enqueued jobs (duplicates and invalid files excluded).
- Exceeded quota returns `429 QUOTA_EXCEEDED` with `limit` and `used` fields.

#### Assessment phase gate

- `POST /api/v1/invoices` is blocked until the project assessment reaches `assessment_ready` status.
- `409 ASSESSMENT_NOT_CONFIRMED` is returned with the current `assessmentStatus` field.

#### Cross-tenant security

- Cross-tenant resource probes return `404 NOT_FOUND` (existence hiding).
- Same-org insufficient-role failures return `403 ACCESS_DENIED`.

---

## Planned

- Webhooks — `invoice.classified`, `assessment.updated`, `report.generated`, and others (HMAC-SHA256 signed)
- `upload_invoice` MCP tool (combines `POST /api/v1/invoices` with webhook notification)
- `ask_vat_advisor` MCP tool (chatbot bridge for AI agents)
- `GET /api/v1/projects/:id` — full project read with assessment status
- WorkOS SSO (SAML/OIDC) + SCIM for enterprise customers

---

## Stability contract

Within `/api/v1/`, the following are **stable** (will not change without a version bump):

- Response envelope shape: `{ ok, data }` / `{ ok, error: { code, message } }`.
- Error `code` values listed above.
- `data.outcome.claimRoute` and `data.firedRuleId` in classification responses.
- HTTP status codes for each error class.

Additive changes (new fields in `data` objects) may be made within `/api/v1/` without a version bump.
