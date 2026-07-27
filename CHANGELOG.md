# Changelog

All notable changes to the VATBuild API and MCP surface are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
The API is versioned at `/api/v1/`. Breaking changes require a version bump to `/api/v2/`.

---

## [Unreleased]

### Planned

- OAuth 2.1 with PKCE for MCP sessions (`resolveOAuthBearer` stub present; not yet active)
- Webhooks — `invoice.classified`, `assessment.updated`, `report.generated`, and others (HMAC-SHA256 signed)
- `upload_invoice` MCP tool (combines `POST /api/v1/invoices` with webhook notification)
- `ask_vat_advisor` MCP tool (chatbot bridge for AI agents)
- `GET /api/v1/projects/:id` — full project read with assessment status
- WorkOS SSO (SAML/OIDC) + SCIM for enterprise customers

---

## [1.0.0] — 2026-07-23

Initial public release of the VATBuild v1 REST API and MCP server.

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

## Stability contract

Within `/api/v1/`, the following are **stable** (will not change without a version bump):

- Response envelope shape: `{ ok, data }` / `{ ok, error: { code, message } }`.
- Error `code` values listed above.
- `data.outcome.claimRoute` and `data.firedRuleId` in classification responses.
- HTTP status codes for each error class.

Additive changes (new fields in `data` objects) may be made within `/api/v1/` without a version bump.
