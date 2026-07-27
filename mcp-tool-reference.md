# VATBuild MCP Tool Reference

**Transport:** Streamable HTTP (JSON-RPC 2.0)
**Endpoint:** `POST /mcp`
**Authentication:** Bearer API key required for all tools that read or write project data. The stateless classification tool (`check_line_item`) is publicly accessible without a key. Calling a gated tool without a key returns a structured `registration_required` payload (HTTP 200) rather than a bare 401, so AI agents can present a signup prompt to the user.

**Rate limiting:** All requests to `POST /mcp` are rate-limited. Unauthenticated calls (e.g. `check_line_item`) are capped at **60 requests per minute per IP address**. Authenticated calls are capped at the same rate per API key. Write tools (`route_line_item`, `answer_vat_complex_question`, `reclassify_companion_items`, `submit_invoice_data`) carry an additional limit of **10 requests per minute**. Requests exceeding these limits receive HTTP 429 with a `Retry-After` header.

**Client integration guides:** Step-by-step setup instructions, agent workflow examples, OAuth/PKCE configuration, and scopes references are available for each supported AI client:
[claude-integration.md](claude-integration.md) · [chatgpt-integration.md](chatgpt-integration.md) · [gemini-integration.md](gemini-integration.md)

---

## Connecting with Gemini

VATBuild's MCP endpoint is directly compatible with Gemini CLI, Google AI Studio,
Vertex AI Agent Builder, and the Gemini API — no server-side changes required.

**Gemini CLI** — add to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "vatbuild": {
      "httpUrl": "https://vatbuild.com/mcp",
      "headers": {
        "Authorization": "Bearer vb_live_YOUR_API_KEY_HERE"
      }
    }
  }
}
```

After saving, start a new `gemini` session and the VATBuild tools are available
immediately. Get your API key from **Settings → API Keys** in the VATBuild web app,
or call `create_account` / `authenticate_account` via MCP to obtain one. The
`check_line_item` tool works without any key.

For Google AI Studio, Vertex AI Agent Builder, a Python code example, the full
agent workflow, scopes reference, and OAuth/PKCE instructions, see
[gemini-integration.md](gemini-integration.md).

---

## Connecting with ChatGPT

VATBuild's MCP endpoint works with the ChatGPT desktop app, the ChatGPT in-browser
connector (Tools panel), and Custom GPT Actions.

**ChatGPT desktop app** — add to `~/.codex/config.toml` (macOS and Windows;
TOML format, shared with the Codex CLI and IDE extension):

```toml
[mcp_servers.vatbuild]
url = "https://vatbuild.com/mcp"

[mcp_servers.vatbuild.http_headers]
Authorization = "Bearer vb_live_YOUR_API_KEY_HERE"
```

Alternatively, add the server via the UI: **Settings → MCP servers → Add server**,
choose **Streamable HTTP**, and enter `https://vatbuild.com/mcp`.

Quit and restart ChatGPT after saving. Get your API key from **Settings → API Keys**
in the VATBuild web app, or call `create_account` / `authenticate_account` via MCP.
The `check_line_item` tool works without any key.

**In-browser connector** — open [chatgpt.com](https://chatgpt.com), click the
**Tools** icon near the message input, choose **Custom connector**, enter
`https://vatbuild.com/mcp` as the server URL, and add your Bearer key as the
authentication credential.

For the full agent workflow, Custom GPT Actions setup, OAuth 2.1 PKCE configuration,
scopes reference, and rate limits, see [chatgpt-integration.md](chatgpt-integration.md).

---

## Connecting with Claude

VATBuild's MCP endpoint works with Claude Desktop, Cursor, and Zed.

**Claude Desktop** — add to `claude_desktop_config.json`:

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "vatbuild": {
      "url": "https://vatbuild.com/mcp",
      "headers": {
        "Authorization": "Bearer vb_live_YOUR_API_KEY_HERE"
      }
    }
  }
}
```

**Cursor** — add to `.cursor/mcp.json` in your workspace root (or `~/.cursor/mcp.json`
for a global config):

```json
{
  "mcpServers": {
    "vatbuild": {
      "url": "https://vatbuild.com/mcp",
      "headers": {
        "Authorization": "Bearer vb_live_YOUR_API_KEY_HERE"
      }
    }
  }
}
```

**Zed** — add to `settings.json` (`Zed → Settings → Open Settings`):

```json
{
  "assistant": {
    "mcp_servers": {
      "vatbuild": {
        "url": "https://vatbuild.com/mcp",
        "headers": {
          "Authorization": "Bearer vb_live_YOUR_API_KEY_HERE"
        }
      }
    }
  }
}
```

Restart the client after saving. Get your API key from **Settings → API Keys** in the
VATBuild web app, or call `create_account` / `authenticate_account` via MCP. The
`check_line_item` tool works without any key.

For the full agent workflow, scopes reference, rate limits, and OAuth/PKCE instructions,
see [claude-integration.md](claude-integration.md).

---

## Authentication

VATBuild uses an opaque **Bearer API key** (`vb_live_<64 hex characters>`) to authenticate all gated MCP tools. Pass the key in the HTTP `Authorization` header on every request to the `POST /mcp` endpoint:

```
Authorization: Bearer vb_live_YOUR_API_KEY_HERE
```

**Do not pass the key as a tool argument.** MCP tool arguments appear in LLM conversation transcripts; including credentials as tool inputs puts long-lived secrets into third-party chat logs.

### Account scoping

Each API key is scoped to a single VATBuild user account. All gated tools (project creation, line-item routing, invoice upload, account status) operate on the authenticated user's data. If you need to act as a different account, you must switch to a key belonging to that account — see "Switching accounts" below.

### Obtaining a key

**Option A — device-code flow (recommended for AI agents):**

1. Call `authenticate_account` with the user's email address.
2. The tool returns a `request_id` and sends a one-time magic link to the user's inbox.
3. Ask the user to click the link.
4. Poll `poll_authentication({ request_id })` every 3–5 seconds.
5. When the user clicks, the response becomes `{ status: "ready", api_key }`.
6. Inject `api_key` into the `Authorization: Bearer` header for all subsequent calls.

**Option B — web app:**

The user copies their key from **Account → API Keys** in the VATBuild web app and provides it to the agent out-of-band.

**Option C — account creation:**

Call `create_account`. The tool sends a **confirmation email** and returns a `verification_email_sent` acknowledgement — **no API key is included in the response, and no account exists yet**. The account is only created when the user clicks the confirmation link. Once they have clicked, call `authenticate_account` (same email) → `poll_authentication` to receive the key automatically, or the user can copy it from **Account → API Keys** in the web app.

### Switching accounts

If the current Bearer key is for the wrong account:

1. Call `authenticate_account` for the target email → receive `request_id`.
2. Ask the user to click the magic link.
3. Poll `poll_authentication` until `status: "ready"` → receive `api_key`.
4. Replace the current `Authorization: Bearer` header value with the new `api_key`.
5. Call `check_account_status` to confirm the new principal.

### Scopes

API keys carry one or more scopes that restrict which tools they can call:

| Scope | Required by |
|---|---|
| (any authenticated key) | `check_account_status`, `list_projects`, `list_line_items`, `list_invoices`, `assess_project_eligibility`, `set_up_project` |
| `line_items:write` | `route_line_item`, `answer_vat_complex_question`, `reclassify_companion_items`, `submit_invoice_data` |

Keys created via `create_account` or `authenticate_account` carry all scopes. Keys created in **Account → API Keys** may be restricted. If a call is rejected with `INSUFFICIENT_SCOPE`, the key needs the missing scope added via the web app.

### Public tools (no auth required)

`check_line_item` is always publicly accessible — no key needed.

---

## `check_line_item` *(public, no auth required)*

Classify a single construction invoice line item against UK VAT rules under HMRC Notice 708, without storing any data. Suitable for pre-flight checks, integrations, and batch pipelines that manage their own persistence.

**Daily call cap:** unauthenticated callers and free-tier authenticated callers are limited to **5 calls per 24 hours** (per IP address for anonymous callers; per API key for authenticated callers). Subscription-plan callers (`full_monthly`, `full_annual`, `pro`) are exempt. When the limit is reached the response body contains `{ ok: false, error: "daily_limit_reached", upgradeUrl: "https://vatbuild.com/#pricing", retryAfterSecs }` (MCP) or HTTP 429 with the same JSON and a `Retry-After` header (REST). The per-minute endpoint cap (60 req/min) applies independently.

### Inputs

| Field | Type | Description |
|---|---|---|
| `context.projectType` | string | Type of construction project (e.g. new build, conversion) |
| `context.newDwelling` | `"yes"` \| `"no"` | Whether the project produces a new dwelling |
| `context.buildingType` | string | Building classification |
| `context.claimantRoute` | string | VAT reclaim route for this project |
| `item.lineText` | string | The invoice line description |
| `item.netAmount` | string (decimal) | Net amount on the line |
| `item.vatCharged` | string (decimal) | VAT amount charged |
| `item.supplyType` | string \| null | Nature of supply — see **supplyType values** table below. Null = unknown (engine uses heuristics) |
| `item.identifierName` | string \| null | Work category from the VATBuild taxonomy |
| `item.vatComplexTypeHint` | string \| null | Complex-VAT type hint — see **vatComplexTypeHint values** section below. Null = no hint (engine auto-detects from line text) |
| `item.esmStatus` | `"qualifying_esm"` \| `"ancillary_to_esm"` \| `null` | ESM status — see valid values below. Any other value is treated as null (no ESM treatment). |
| `item.relation` | string \| null | AI relation label; `"Likely not claimable"` soft-excludes the item |
| `item.confirmedAnswer` | boolean \| string \| null | Pre-supply the answer to a complex-VAT question. **`null` (or omit) = question is still open → returns `pending_complex_answer`.** `false` = answered "No". See **confirmedAnswer values by vatComplexType** in `answer_vat_complex_question`. |
| `item.esmInvoiceCtx` | boolean | `true` when the invoice contains ≥1 ESM install line (default: `false`) |
| `item.saiInvoiceCtx` | boolean | `true` when the invoice contains ≥1 non-ESM install line on a 431nb/431c project (default: `false`) |

### supplyType values

| Value | Supply class | Meaning |
|---|---|---|
| `"materials"` | materials | Goods only — no installation by the same party |
| `"labour"` | service | Construction labour (time and skill, no goods) |
| `"subcontractor"` | service | Subcontracted construction works |
| `"supply_and_install"` | service | Goods supplied and installed by the same contractor |
| `"installation_service"` | service | Installation only (goods supplied separately) |
| `"professional_services"` | professional | Architect, structural engineer, QS, planning consultant, or other professional/consultancy fee |
| `null` | auto-detect | Engine infers class from line text heuristics |

> **Important:** Only the values in the table above are recognised. Sending an unlisted value (e.g. `"professional_fees"`, `"esm"`) is treated as `null` for the supply-class lookup but does **not** trigger heuristics — the item may be misclassified. Always use the exact strings above.
>
> Professional fees (`"professional_services"`) are excluded from the VAT431NB and VAT431C schemes under Notice 708. They route to `not_reclaimable` regardless of whether VAT was charged. Do not send `"professional_fees"` — that value is not recognised.

### vatComplexTypeHint values

| Value | Behaviour | What it covers |
|---|---|---|
| `esm_install` | confirm | Energy-saving materials installation (insulation, solar panels, heat pumps, wind turbines, etc.) |
| `supply_and_install` | confirm | Supplier both supplies goods and installs them — routing depends on whether the installation is a qualifying construction service |
| `disability_adaptation` | confirm | Works for a disabled or chronically sick person under VATA 1994 s59/60 (stairlifts, grab rails, wet rooms, hoists, through-floor lifts, widened doorways, etc.) |
| `vague_description` | confirm | Line text too vague to classify without clarification (e.g. "labour", "works as agreed", "as per quote", "materials") |
| `fitted_furniture` | confirm | Fitted kitchen, wardrobes, or bespoke cabinetry |
| `soft_landscaping` | confirm | Planting, turf, trees, hedging — qualifies only if required by planning condition |
| `hard_landscaping` | confirm | External paving, driveways, patios, retaining walls — qualifies only if required by planning condition or integral to construction |
| `garage_outbuilding` | confirm | Detached garage, garden room, or outbuilding — qualifies only if within planning permission scope |
| `av_installation` | confirm | Audio-visual equipment installation (speakers, screens, home cinema, CCTV) |
| `utility_split` | confirm | Utility or broadband connection charge — may need apportioning between qualifying and non-qualifying use |
| `engineer_inspection` | confirm | Structural engineer inspection, stage sign-off, or structural calculations |
| `specialist_site_visit` | confirm | Party wall survey, ecology/bat survey, or protected-species assessment |
| `internal_decoration` | confirm | Internal decorating, cornice, dado rails, plaster mouldings |
| `plant_hire` | confirm | Plant hire — qualifies as a construction service only when erection labour is included, not hire-only |
| `carpet_flooring` | block | Carpets, soft flooring, underlay — always excluded under HMRC Notice 708 (no question asked; auto-routed to `not_reclaimable`) |
| `loft_ladder` | block | Loft ladders and loft hatches — always excluded (no question asked; auto-routed to `not_reclaimable`) |

`block` types are auto-excluded with no question. `confirm` types return `pending_complex_answer` as the `claimRoute` until a `confirmedAnswer` is provided.

### esmStatus values

| Value | Meaning |
|---|---|
| `null` | Item is not an ESM product — no ESM treatment applied (default) |
| `"qualifying_esm"` | Item is a qualifying ESM installation (insulation, solar PV, heat pumps, wind turbines, etc.) supplied and installed by the same contractor |
| `"ancillary_to_esm"` | Item is ancillary to a qualifying ESM installation on the same invoice |

> **Breaking change from v2:** Two `esmStatus` values were renamed in v3:
> - `"none"` → **`null`** (omit the field or pass `null`)
> - `"supply_and_install"` → **`"qualifying_esm"`**
>
> Sending the old string values (`"none"`, `"supply_and_install"`) is treated as `null`, which means ESM items will be silently misclassified — they will not receive ESM zero-rating or the qualifying-install routing. **Update all callers to use the new values.**

### Outputs

| Field | Description |
|---|---|
| `outcome` | Classification result: `claimable`, `not_claimable`, `supplier_correction`, `review`, or `pending_complex_answer` |
| `reclaimAmount` | Estimated reclaimable amount as a decimal string |
| `vatComplexType` | Set when a follow-up question is required before a final decision (e.g. `"disability_adaptation"`, `"vague_description"`). Null when fully resolved. |
| `firedRuleId` | Stable opaque identifier of the rule that produced this outcome (e.g. `"rule_a8f3c2d1e4b7f209"`). The same rule always returns the same value across requests; branch on equality but do not parse or pattern-match the format. |
| `advisoryRuleIds` | Array of opaque identifiers for advisory conditions that don't override the primary routing decision (e.g. an unexpected VAT rate band). Absent when no advisories apply. |
| `rule.label` | Short label for the VAT rule applied |
| `rule.noticeRef` | HMRC Notice 708 section reference |
| `rule.explanation` | Plain-English explanation of the ruling |

When `outcome` is `pending_complex_answer`, the item cannot be fully classified until a follow-up question is answered. Read `vatComplexType` to know which question to ask, then either:
- Re-call `check_line_item` with `item.confirmedAnswer` set (stateless, no persistence), or
- Call `answer_vat_complex_question` to resolve and persist the answer for a stored project line item.

---

## `set_up_project` *(requires auth)*

Create a new VATBuild project for the authenticated user. The project is created in an **unconfirmed-profile** state — the full AI wizard assessment has not run yet. The tool returns a direct link to the project in the VATBuild web app where the user can confirm their profile and begin uploading invoices.

### Inputs

| Field | Type | Description |
|---|---|---|
| `claimantRoute` | string (enum) | VAT reclaim route — see table below |
| `buildingType` | string | Building classification, e.g. `"detached house"`, `"barn conversion"`, `"Victorian terrace"` |
| `projectName` | string (optional) | Project name. Defaults to a generated name combining route label and building type |
| `address` | string (optional) | Site address |
| `planningRef` | string (optional) | Planning reference number |
| `estimatedCompletion` | string (optional) | Estimated completion date in `YYYY-MM-DD` format |
| `previousUse` | string (optional) | Previous use of the building, relevant for conversions (e.g. `"office"`, `"barn"`) |
| `vacancyPeriod` | string (optional) | Period of vacancy, relevant for long-empty renovation projects (e.g. `"3 years"`) |

**`claimantRoute` values:**

| Value | Meaning |
|---|---|
| self_build_431nb | New build self-builder — services zero-rated (0%), materials reclaimable via VAT431NB |
| self_build_431c | Residential conversion self-builder — services 5%, fully reclaimable via VAT431C |
| self_build_standard | Standard-rate renovation — 20% on all works, no VAT reclaim scheme |
| self_build_reduced | Reduced-rate renovation — 5% applied at source (Notice 708 s8), no 431 reclaim |
| developer | VAT-registered developer — input tax recovered via periodic VAT return |
| contractor | VAT-registered contractor |

### Outputs

On success:

```json
{
  "projectId": "uuid",
  "projectName": "New Build — detached house",
  "claimantRoute": "self_build_431nb",
  "scheme": "VAT431NB",
  "vatProfile": "New Build Dwelling (VAT431NB) — Contractor services should be zero-rated (0%); ...",
  "profileConfirmed": false,
  "projectUrl": "https://vatbuild.com/projects/uuid",
  "nextStep": "visit_vatbuild_to_confirm_profile_and_upload_invoices"
}
```

`scheme` values: `VAT431NB`, `VAT431C`, `developer`, `contractor`, or `none` (for standard/reduced routes).

`vatProfile` is a plain-English summary of the applicable VAT rules for the chosen claimant route, including key obligations and any applicable deadlines.

`profileConfirmed` is always `false` — the user must visit VATBuild to run the AI wizard assessment and confirm their project profile before uploading invoices.

On failure — structured error with `status: "error"` and lowercase `code`:

| `code` | Meaning |
|---|---|
| `invalid_claimant_route` | Unrecognised value; `allowedClaimantRoutes` array is included in the response |
| `plan_limit_reached` | Free or Self-Build plan already has 1 project; `upgradeRequired: true` is included |
| `account_not_ready` | User account organisation not yet initialised (rare — contact support) |
| `validation_error` | A required field was invalid |

---

## `list_projects` *(requires auth)*

Returns all projects belonging to the authenticated user's organisation.

**No input parameters.**

### Outputs

A list of project summaries. Each project object contains:

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | Project identifier |
| `name` | string | Project name |
| `address` | string \| null | Site address |
| `buildingType` | string \| null | Building classification (e.g. `"detached house"`, `"barn conversion"`) |
| `claimantRoute` | string \| null | Internal route key (e.g. `"self_build_431nb"`) |
| `scheme` | string | Human-readable scheme label: `VAT431NB`, `VAT431C`, `developer`, `contractor`, or `none` |
| `journeyStatus` | string | Current workflow stage |
| `profileConfirmed` | boolean | Whether the AI assessment wizard has been completed |
| `hmrcReclaim` | string | VAT paid by the claimant that can be recovered **directly from HMRC** via a VAT431NB or VAT431C form (decimal string, GBP). Covers claim routes: `hmrc_refund`, `full_hmrc_refund`, `zero_at_source`, `reduced_at_source`, `esm_zero_rate`. Use this figure when advising on what to submit to HMRC. |
| `supplierCorrections` | string | VAT **overcharged** by suppliers at the wrong rate; the supplier must issue a corrected invoice or credit note before this can be recovered (decimal string, GBP). Covers claim route: `supplier_correction`. This is NOT directly claimable from HMRC — it requires supplier follow-up first. |
| `eligibleReclaim` | string | Total eligible reclaim amount — equals `hmrcReclaim + supplierCorrections` (decimal string, GBP). Retained for backward compatibility. |
| `netSpend` | string | Total net spend across all invoices (decimal string, GBP) |
| `readinessScore` | number \| null | 0–100 readiness score (HMRC schemes only; null for non-claim routes) |
| `invoiceCount` | number | Number of invoices uploaded to the project |
| `lineItemCounts.total` | number | Total line items across all invoices |
| `lineItemCounts.pending` | number | Line items not yet routed |
| `lineItemCounts.approved` | number | Line items with a confirmed routing decision |
| `createdAt` | string | ISO 8601 creation timestamp |

---

## `list_invoices` *(requires auth)*

Return a summary list of all non-archived invoices (documents) uploaded to a VATBuild project. Use this to answer "What invoices have I uploaded?" or to look up supplier names and invoice references without enumerating individual line items.

Archived and replaced documents are excluded automatically. For VAT routing details on individual line items, use `list_line_items`.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | The project whose invoices to list |
| `limit` | integer (1–500) | Page size (default: 100). Pass `null` for the default. |
| `offset` | integer (≥0) | Zero-based index of the first invoice to return (default: 0). Pass `null` for the default. |

### Outputs

Response envelope: `{ ok: true, data: { total, limit, offset, items: [...] } }`

| Field | Type | Description |
|---|---|---|
| `total` | integer | Total number of non-archived invoices in the project (before pagination) |
| `limit` | integer | Page size used for this request |
| `offset` | integer | Offset used for this request |

Each item in the `items` array:

| Field | Type | Description |
|---|---|---|
| `documentId` | UUID | Invoice document identifier — pass to `list_line_items` or `reclassify_companion_items` |
| `filename` | string | Original uploaded filename (e.g. `"ABC Builders Invoice 42.pdf"`) |
| `supplierName` | string \| null | Supplier name from the linked supplier record or invoice header |
| `invoiceRef` | string \| null | Invoice reference / invoice number extracted from the document |
| `invoiceDate` | string \| null | Invoice date |
| `invoiceValid` | boolean \| null | `true` = invoice passed validation; `false` = validation problem detected; `null` = not yet validated |
| `invalidReason` | string \| null | Reason for the validation failure when `invoiceValid` is `false` (e.g. `"missing_vat_number"`, `"not_vat_registered"`) |
| `analyzed` | boolean | Whether AI extraction and classification has been run on this document |
| `extractionStatus` | string \| null | Current extraction pipeline state (`null` = not started, `"pending"` = queued, `"complete"` = done, `"failed"` = error) |
| `lineItemCount` | integer | Number of line items extracted from this document |

**Example response:**

```json
{
  "ok": true,
  "data": {
    "total": 2,
    "limit": 100,
    "offset": 0,
    "items": [
      {
        "documentId": "uuid-1",
        "filename": "ABC Builders Invoice 42.pdf",
        "supplierName": "ABC Builders Ltd",
        "invoiceRef": "INV-042",
        "invoiceDate": "2026-03-15",
        "invoiceValid": true,
        "invalidReason": null,
        "analyzed": true,
        "extractionStatus": "complete",
        "lineItemCount": 4
      },
      {
        "documentId": "uuid-2",
        "filename": "Timber Merchants Receipt.jpg",
        "supplierName": null,
        "invoiceRef": null,
        "invoiceDate": "2026-02-10",
        "invoiceValid": false,
        "invalidReason": "missing_vat_number",
        "analyzed": true,
        "extractionStatus": "complete",
        "lineItemCount": 1
      }
    ]
  }
}
```

---

## `list_line_items` *(requires auth)*

Returns a paginated list of classified invoice line items for a project.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | Target project |
| `status` | `"pending"` \| `"approved"` \| `"all"` | Filter by review status (default: `"all"`) |
| `limit` | integer (1–500) | Page size (default: 100) |
| `offset` | integer | Pagination offset |
| `claimRoute` | string \| null | Filter by claim route. `null` = no filter (returns all routes). Valid values: `hmrc_refund`, `full_hmrc_refund`, `zero_at_source`, `reduced_at_source`, `input_tax`, `supplier_correction`, `undercharged_vat`, `esm_zero_rate`, `not_reclaimable`, `input_tax_blocked`, `split_required`, `reverse_charge_cis`, `outside_scope`, `pending`, `pending_complex_answer`. Unrecognised values return a validation error. |

### Outputs

Response envelope: `{ ok: true, data: { totalCount, hasMore, items: [...] } }`

Each item in the `items` array:

| Field | Type | Description |
|---|---|---|
| `lineItemId` | UUID | Line item identifier |
| `documentId` | UUID \| null | Parent invoice document — **pass this to `reclassify_companion_items`** after `answer_vat_complex_question` when `crossItemContextRequired` is true |
| `description` | string | Invoice line description |
| `category` | string \| null | VATBuild taxonomy category |
| `supplierName` | string \| null | Supplier name from the invoice |
| `invoiceRef` | string \| null | Invoice reference / invoice number |
| `invoiceDate` | string \| null | Invoice date |
| `netAmount` | string \| null | Net amount on the line (decimal string, GBP) |
| `vatCharged` | string \| null | VAT amount charged (decimal string, GBP) |
| `claimRoute` | string \| null | Routing outcome — see `claimRoute` values below |
| `reclaimAmount` | string \| null | Reclaimable/correctable amount (decimal string, GBP); `"0"` for non-reclaimable routes |
| `claimable` | boolean \| null | Whether the item contributes to the reclaim total |
| `reviewStatus` | string | `"pending"`, `"approved"`, or `"not_claimable"` |
| `vatComplexType` | string \| null | Set when the item requires a follow-up question (e.g. `"esm_install"`, `"scaffolding"`) |
| `crossItemContextRequired` | boolean | `true` for ESM and supply-and-install items — answering affects sibling items on the same invoice; call `reclassify_companion_items` with `documentId` after answering |

**`claimRoute` values:**

| `claimRoute` | Meaning |
|---|---|
| `hmrc_refund` | Reclaimable via HMRC 431NB/431C form |
| `full_hmrc_refund` | Fully reclaimable (100%) via HMRC form |
| `zero_at_source` | Correctly zero-rated — no action needed |
| `reduced_at_source` | Correctly reduced-rated (5%) — no action needed |
| `input_tax` | Recoverable via VAT return (developer/contractor) |
| `supplier_correction` | Wrong VAT rate charged — request corrected invoice |
| `undercharged_vat` | Supplier undercharged — liability risk |
| `esm_zero_rate` | Energy-saving materials — zero-rated |
| `not_reclaimable` | VAT blocked or not recoverable |
| `input_tax_blocked` | Input tax explicitly blocked |
| `split_required` | Mixed supply — apportionment needed |
| `reverse_charge_cis` | CIS domestic reverse charge applies |
| `outside_scope` | Outside the scope of UK VAT |
| `pending` | Insufficient context to classify |
| `pending_complex_answer` | Awaiting complex-VAT confirmation answer |

---

## `route_line_item` *(requires auth, write access)*

Classifies a line item and **persists** the VAT routing decision to a project. Use this when you want the result reflected in VATBuild reports and totals.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | Target project |
| `lineItemId` | UUID | Line item to update |
| `item` | object | Same fields as `check_line_item` item input |

### Outputs

Persisted routing outcome and reclaim amount.

---

## `answer_vat_complex_question` *(requires auth, write access)*

Submits a user or agent answer to a complex-VAT confirmation prompt. Resolves the `pending_complex_answer` claimRoute on a stored line item and persists the final VAT routing decision. If the answer also affects other line items on the same invoice, the response includes `crossItemContextRequired: true` — call `reclassify_companion_items` next.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | Target project |
| `lineItemId` | UUID | Line item with `claimRoute: "pending_complex_answer"` |
| `confirmedAnswer` | see table below | Answer to the VAT question — value depends on the item's `vatComplexType` |

### `confirmedAnswer` values by `vatComplexType`

**`vague_description`** — user or agent identifies what the vague line actually represents:

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `"vague_labour"` | Construction or installation service | Re-routed via project-rate rules (0% for 431NB, 5% for 431C, etc.) |
| `"vague_materials"` | Materials supply | Re-routed via project-rate rules |
| `"vague_professional"` | Professional, consultancy, or survey fee | `not_reclaimable` |
| `"vague_other"` | Other non-qualifying supply | `not_reclaimable` |

> **Agent guidance:** If the invoice description is genuinely ambiguous (e.g. "works as agreed"), ask the user which of the four options best describes the supply before calling this tool. Do not guess.

**`disability_adaptation`** — confirms whether the supply qualifies under VATA 1994 s59/60:

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `true` | Confirmed: supply is for a disabled or chronically sick person | `supplier_correction` at 0% (if VAT was charged) or `zero_at_source` (if correctly zero-rated) |
| `false` | Not for a disabled person; standard rates apply | `not_reclaimable` or `undercharged_vat` |

> **Agent guidance:** Only answer `true` when the end beneficiary is a disabled or chronically sick individual and the supply falls within s59/60 categories (mobility aids, hoists, wet rooms, widened access, etc.). This is a legal declaration — confirm with the user before submitting.

**`fitted_furniture`** — determines whether the supply qualifies as building materials:

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `true` | Fitted kitchen supplied AND installed by the same contractor | Treated as building materials; project rate applies |
| `false` | Not a fitted kitchen (e.g. bedroom furniture, free-standing units) | `not_reclaimable` |
| `"supply_only"` | Kitchen units supplied without installation by the same party | `not_reclaimable` |

**`soft_landscaping` / `hard_landscaping`** — determines whether landscaping qualifies:

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `true` | Required by a planning condition | Qualifies at project rate |
| `"construction"` | Integral to construction (e.g. boundary wall, essential access path) | Qualifies at project rate |
| `false` | General or decorative landscaping | `not_reclaimable` |

**All other `confirm` types** (`esm_install`, `supply_and_install`, `garage_outbuilding`, `av_installation`, `utility_split`, `engineer_inspection`, `specialist_site_visit`, `internal_decoration`, `plant_hire`):

| `confirmedAnswer` | Meaning |
|---|---|
| `true` | Confirmed as qualifying — apply project-rate VAT rules |
| `false` | Not qualifying — routed to `not_reclaimable` or standard rate |

### Outputs

Updated routing outcome for the line item. Key response fields:

| Field | Description |
|---|---|
| `claimRoute` | Final routing decision (e.g. `"supplier_correction"`, `"not_reclaimable"`, `"zero_at_source"`) |
| `reclaimAmount` | Updated reclaimable amount as a decimal string |
| `crossItemContextRequired` | `true` when the answer affects other items on the same invoice; call `reclassify_companion_items` next |

---

## Complex-VAT question agent workflow

When `check_line_item` or `list_line_items` returns `claimRoute: "pending_complex_answer"`, follow this pattern:

```
1. Read vatComplexType from the response (e.g. "vague_description")
2. Ask the user the appropriate question (see answer tables above)
3. Call answer_vat_complex_question with the user's answer
4. If crossItemContextRequired: true → call reclassify_companion_items with documentId
5. Read the final claimRoute and reclaimAmount from the response
```

**Stateless pre-flight (no persistence):** Re-call `check_line_item` with `item.vatComplexTypeHint` set to the detected type and `item.confirmedAnswer` set to the user's answer. This resolves the question without storing any data.

**Example — resolving a vague line item:**

```json
// Step 1 — initial check returns pending
{ "vatComplexType": "vague_description", "outcome": "pending_complex_answer" }

// Step 2 — ask user: "Is this a construction service, a materials supply,
//   a professional fee, or something else?"
// User says: "It's labour for plastering"

// Step 3 — answer the question
{
  "tool": "answer_vat_complex_question",
  "projectId": "uuid",
  "lineItemId": "uuid",
  "confirmedAnswer": "vague_labour"
}
// → claimRoute: "hmrc_refund", reclaimAmount: "480.00"
```

**Example — resolving a disability adaptation item:**

```json
// Step 1 — check returns pending (VAT was charged on a stairlift)
{ "vatComplexType": "disability_adaptation", "outcome": "pending_complex_answer" }

// Step 2 — confirm with user: "Is this supply for a disabled or
//   chronically sick person under VATA 1994 s59/60?"
// User says: "Yes, my mother uses a stairlift"

// Step 3 — answer the question
{
  "tool": "answer_vat_complex_question",
  "projectId": "uuid",
  "lineItemId": "uuid",
  "confirmedAnswer": true
}
// → claimRoute: "supplier_correction", reclaimAmount: "500.00"
//   (supplier charged VAT on a zero-rated supply — corrected invoice needed)
```

---

## `assess_project_eligibility` *(requires auth)*

Run a lightweight HMRC VAT eligibility check on a VATBuild project **before uploading invoices**. Use this after `set_up_project` to confirm whether the chosen VAT scheme and building details genuinely qualify under HMRC Notice 708, before the user spends time uploading invoices to an ineligible project.

This is a **read-only** check — it does not confirm the project profile or start the AI wizard assessment. Profile confirmation still happens in the VATBuild web app.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | The project to assess for VAT eligibility |
| `buildingUse` | string (optional) | Intended use of the building on completion (e.g. `"primary residence"`, `"holiday let"`, `"rental"`). Holiday lets and long-term rentals do NOT qualify for 431NB/431C. |
| `annexeDetails` | string (optional) | Description of any annexe being built or converted. Used to trigger the Notice 708 s14 independence test (own entrance, kitchen, bathroom, capable of separate disposal). |
| `vacancyEvidence` | string (optional) | Evidence of vacancy period for reduced-rate (s8) or 431C long-empty claims (e.g. `"council tax records showing empty since Jan 2021"`). HMRC requires contemporaneous evidence. |
| `previousUse` | string (optional) | Previous use of the building before works began (e.g. `"office"`, `"barn"`, `"church"`). For 431C conversions, the building must have been non-residential. |
| `intendedUse` | string (optional) | How the completed building will be used (e.g. `"primary family home"`, `"student accommodation"`). |
| `planningConditions` | string (optional) | Relevant planning conditions or consent details (e.g. `"full planning permission granted"`, `"listed building consent"`). |
| `additionalNotes` | string (optional) | Any other information relevant to VAT eligibility gathered from the user and not captured in the project profile. |

### Outputs

On success:

```json
{
  "ok": true,
  "data": {
    "projectId": "uuid",
    "projectName": "Barn Conversion — 431C",
    "claimantRoute": "self_build_431c",
    "eligibilityStatus": "needs_review",
    "keyFindings": [
      {
        "severity": "ok",
        "finding": "The building type (barn) is a qualifying non-residential structure for a 431C conversion under HMRC Notice 708 s7.",
        "hmrcRef": "Notice 708 s7"
      },
      {
        "severity": "warning",
        "finding": "No vacancy evidence has been provided. If the conversion also relies on the 10-year long-empty relief, HMRC requires contemporaneous evidence of vacancy.",
        "hmrcRef": "Notice 708 s8"
      }
    ],
    "suggestedNextSteps": [
      "Confirm that planning permission for change of use has been granted.",
      "Gather contemporaneous evidence of vacancy if relying on the long-empty reduced-rate relief."
    ],
    "profileConfirmed": false,
    "projectUrl": "https://vatbuild.com/projects/uuid"
  }
}
```

**`eligibilityStatus` values:**

| Value | Meaning |
|---|---|
| `likely_eligible` | Profile clearly meets HMRC conditions for the chosen scheme |
| `needs_review` | One or more eligibility conditions cannot be confirmed from available information, or HMRC applies a strict test requiring further evidence |
| `likely_ineligible` | A profile detail clearly contradicts a statutory condition (e.g. holiday let on a 431NB project) |

**`keyFindings` object fields:**

| Field | Type | Description |
|---|---|---|
| `severity` | `"ok"` \| `"warning"` \| `"blocker"` | `ok` = condition confirmed; `warning` = needs evidence or review; `blocker` = eligibility condition appears to fail |
| `finding` | string | Plain-English eligibility observation |
| `hmrcRef` | string | HMRC Notice section (e.g. `"Notice 708 s14"`) or empty string if not specific |

On failure — structured error with `ok: false` and uppercase `code`:

| `code` | Meaning |
|---|---|
| `NOT_FOUND` | Project not found or not owned by this user |
| `AI_UNAVAILABLE` | AI service temporarily unavailable — retry shortly |
| `ASSESSMENT_FAILED` | AI returned no data — retry |

---

## `reclassify_companion_items` *(requires auth, write access)*

Re-routes all line items on an invoice document using updated invoice-level context. Typically called after `answer_vat_complex_question` returns `crossItemContextRequired: true`.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | Target project |
| `documentId` | UUID | Invoice document whose companion items need updating |

### Outputs

Summary of updated and skipped items.

---

## `submit_invoice_data` *(requires auth, write access)*

Upload a base64-encoded invoice image to a VATBuild project and queue it for AI extraction and VAT classification. VATBuild extracts the line items, supplier details, and VAT amounts from the image automatically — do not supply line items in the call.

After submission, poll `list_invoices` until `extractionStatus` is no longer `null`, then call `list_line_items` to review the classified items.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | The project to attach the invoice to. Must be owned by the authenticated user. |
| `imageData` | string | Base64-encoded invoice file. Accepted formats: JPEG, PNG, WebP, PDF. Maximum decoded size: 10 MB. Send the raw base64 string — **do not** include a `data:...;base64,` prefix. For PDF invoices, pass the raw PDF bytes as base64 — **do not** render pages to images first; VATBuild handles multi-page PDFs server-side. |
| `imageMimeType` | string | MIME type of the file: `"image/jpeg"`, `"image/png"`, `"image/webp"`, or `"application/pdf"`. Must match the actual file format (magic bytes are checked server-side). |
| `supplierName` | string \| null | Optional supplier name hint (e.g. `"ABC Builders Ltd"`). Stored immediately so `list_invoices` can surface it while extraction is pending; overwritten by AI extraction results. Pass `null` if unknown. |
| `invoiceDate` | string \| null | Optional invoice date hint in `YYYY-MM-DD` format. Stored immediately; overwritten by AI extraction. Pass `null` if unknown. |
| `invoiceRef` | string \| null | Optional invoice reference / number hint (e.g. `"INV-042"`). Stored immediately; overwritten by AI extraction. Pass `null` if unknown. |

### Outputs

On success:

```json
{
  "ok": true,
  "documentId": "uuid",
  "filename": "ABC Builders Invoice 42.jpg",
  "status": "extracting",
  "message": "Invoice accepted and queued for AI extraction. Call list_invoices to check extractionStatus, or list_line_items once extraction is complete."
}
```

On failure — structured error with `ok: false` and uppercase `code`:

| `code` | Meaning |
|---|---|
| `RATE_LIMITED` | Write rate limit exceeded; `retryAfterSeconds` indicates when to retry |
| `INSUFFICIENT_SCOPE` | API key does not have the `invoices:write` or `line_items:write` scope |
| `INVALID_MIME_TYPE` | `mimeType` is not one of the accepted values |
| `INVALID_IMAGE_DATA` | `imageData` could not be decoded as base64, or decoded to an empty buffer |
| `IMAGE_TOO_LARGE` | Decoded file exceeds 10 MB |
| `INVALID_IMAGE_CONTENT` | File magic bytes do not match the declared `imageMimeType` |
| `NOT_FOUND` | Project not found or not owned by this user |
| `ACCESS_DENIED` | Authenticated user does not have access to the project |
| `QUEUE_ERROR` | Invoice saved but could not be queued; VATBuild will reconcile automatically |

---

## `create_account` *(public, no auth required)*

Create a free VATBuild account. Sends a **confirmation email** and returns a uniform acknowledgement. **The account is not created until the user clicks the confirmation link** — no user, org, or API key rows are written until that point.

After the user clicks the link, call `authenticate_account` with the same email to begin the device-code flow and receive the API key automatically via `poll_authentication` — no manual copy-paste from the web app required.

Rate-limited: **3 requests per IP per hour** to prevent email spam.

### Inputs

| Field | Type | Description |
|---|---|---|
| `firstName` | string | User's first name |
| `email` | string | Email address for the new account (normalized to lowercase) |
| `lastName` | string (optional) | User's last name |
| `projectType` | string (optional) | Hint for the project type to set up after registration; forwarded to `set_up_project` |
| `referrer` | string (optional) | Referral source or campaign tag |

### Outputs

On success (always returned, regardless of whether the address is already registered):

```json
{
  "status": "verification_email_sent",
  "verified": false,
  "message": "A verification email has been sent to user@example.com. Check your inbox to sign in and access your API key.",
  "nextStep": "check_email"
}
```

The response is identical whether the address is new or already registered, to prevent account enumeration. If the address is already registered, a sign-in link is sent to the existing account holder instead of a confirmation email.

**Recommended next step:** once the user has clicked their confirmation link (activating the account), call `authenticate_account` with the same email address. This begins the device-code flow: `authenticate_account` returns a `request_id`, and polling `poll_authentication` with that `request_id` delivers the `api_key` to the agent automatically. Report generation and email-to-accountant actions require email verification, which the confirmation-link click satisfies.

On failure — structured error with `status: "error"` and lowercase `code`:

| `code` | Meaning |
|---|---|
| `rate_limited` | 3/hour IP limit reached; `retryAfterSeconds` is included |
| `internal_error` | Unexpected server-side failure |

---

## `authenticate_account` *(public, no auth required)*

Request a sign-in link for an existing VATBuild account. Sends a one-time magic link to the registered email address and returns a `request_id` so the AI agent can receive the API key automatically via `poll_authentication` — no manual copy-paste needed.

Rate-limited: **3 requests per IP per hour**.

### Device-code flow (recommended for AI agents)

1. Call `authenticate_account` → response includes `request_id` and `poll_hint`.
2. Ask the user to click the magic link in their email.
3. Poll `poll_authentication({ request_id })` every 3–5 seconds.
4. Once the user clicks, poll returns `{ status: "ready", api_key }`.
5. Pass `api_key` as `Authorization: Bearer` on all subsequent authenticated MCP calls. **Never pass it as a tool argument** — tool arguments appear in LLM conversation transcripts.

The `request_id` expires in 15 minutes. If it expires before the user clicks, call `authenticate_account` again to issue a fresh magic link and `request_id`.

### Inputs

| Field | Type | Description |
|---|---|---|
| `email` | string | Email address of the existing account (normalized to lowercase) |

### Outputs

On success when the address is registered:

```json
{
  "status": "magic_link_sent",
  "message": "A sign-in link has been sent to your inbox. Click it to authenticate. Your AI agent can poll poll_authentication to receive your API key automatically once you click the link.",
  "request_id": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
  "poll_hint": "Call poll_authentication({ request_id }) every 3–5 seconds. Once you click the magic link, it will return { status: 'ready', api_key } with your Bearer token. The request_id expires in 15 minutes.",
  "request_expires_at": "2026-07-25T14:30:00.000Z"
}
```

When the address is not registered (or due to a transient key-management failure), the response omits `request_id` and retains the uniform acknowledgement shape to prevent account enumeration:

```json
{
  "status": "magic_link_sent",
  "message": "If an account exists for this email address, a sign-in link has been sent to your inbox. Click it to access your account. Your API key is available under Account → API Keys."
}
```

If no email arrives, the address is not associated with a VATBuild account — call `create_account` to register. When `request_id` is absent (transient failure), the user can still sign in by clicking the link and copying their API key from **Account → API Keys** in the web app.

On failure — structured error with `status: "error"` and lowercase `code`:

| `code` | Meaning |
|---|---|
| `rate_limited` | 3/hour IP limit reached; `retryAfterSeconds` is included |
| `email_delivery_failed` | Transient mail-delivery error; retry in a few moments |
| `email_not_configured` | Email service unavailable; contact support |

---

## `poll_authentication` *(public, no auth required)*

Poll for the result of a pending `authenticate_account` device-code request. Call this after `authenticate_account` returns a `request_id`, polling every 3–5 seconds until `status` is `"ready"` or `"expired"`.

Rate-limited: **60 requests per hour per IP** — a separate, looser bucket from the account creation / sign-in limiters so polling cannot block login or registration.

### Inputs

| Field | Type | Description |
|---|---|---|
| `request_id` | string | The `request_id` returned by `authenticate_account`. |

### Outputs

| Response | Meaning | What to do |
|---|---|---|
| `{ status: "pending" }` | User has not yet clicked the magic link | Wait 3–5 s and poll again |
| `{ status: "ready", api_key, message }` | User clicked the link; key is returned **once** | Inject `api_key` into `Authorization: Bearer` on all subsequent authenticated calls — do **not** pass it as a tool argument |
| `{ status: "expired" }` | `request_id` is unknown, older than 15 minutes, or already consumed | Call `authenticate_account` again to issue a fresh link and `request_id` |

**Single-use:** Once `"ready"` is returned, the `request_id` is consumed. Subsequent polls for the same `request_id` return `"expired"`.

**Security:** Do not pass `api_key` as a tool argument — MCP tool arguments appear in LLM conversation transcripts and third-party chat logs. Keep the key in the HTTP `Authorization` header only.

---

## `check_account_status` *(requires auth)*

Return account status for the authenticated user. Use this after `create_account` / `authenticate_account` to confirm the key works, or to check the verification and plan state before calling other tools.

**Authentication:** Pass your `vb_live_...` API key in the `Authorization: Bearer` header — **do not** pass the key as a tool argument. MCP tool arguments appear in LLM conversation transcripts; including credentials as tool inputs puts long-lived secrets into third-party chat logs.

**Rate-limited:** 30 requests per hour per IP — a separate, looser bucket from `create_account` and `authenticate_account` so status polling cannot block login or registration.

### Inputs

No input parameters. The account principal is resolved from the Bearer token.

### Outputs

On success:

```json
{
  "verified": true,
  "verifiedAt": "2026-01-01T00:00:00.000Z",
  "plan": "full_annual",
  "reportGenerationEnabled": true,
  "pendingActions": []
}
```

`pendingActions` is an array of string hints for what the user should do next (e.g. `["verify_email"]`, `["set_up_project"]`, or `[]` when fully set up).

On failure — structured error with `status: "error"` and lowercase `code`:

| `code` | Meaning |
|---|---|
| `unauthenticated` | No valid Bearer token present — add `Authorization: Bearer vb_live_...` to the request headers |
| `rate_limited` | 30/hour IP limit reached; `retryAfterSeconds` is included |

---

## Error responses

### `registration_required`

Returned (as MCP tool content, HTTP 200) when a gated tool is called without a valid Bearer key.

```json
{
  "status": "registration_required",
  "message": "Create your free VATBuild account to access construction VAT compliance tools. Takes 2 minutes, no payment required.",
  "url": "https://vatbuild.com/register?ref=mcp&utm_source=mcp",
  "what_you_get": [
    "Full access to VAT classification tools",
    "Project setup and invoice tracking",
    "HMRC-ready VAT431 report generation",
    "Audit trail for every decision"
  ],
  "retryAfterRegistration": true
}
```

`retryAfterRegistration: true` signals that the AI agent should store the new API key and replay the original tool call once the user has registered. The registration URL includes UTM parameters so signups via MCP are attributable.

`check_line_item` is the one tool that never returns this error — it is always publicly accessible.

---

## Notes

- The VATBuild taxonomy identifier list (`identifierName` values) is available separately under a VATBuild licence and is not published here.
- Internal rule engine identifiers and the AI classification pipeline are proprietary and not exposed through this API.
- The `check_line_item` tool does not persist any data and carries no side effects; it is safe to call speculatively.
- All monetary fields (`netAmount`, `vatCharged`, `reclaimAmount`) are decimal strings, not floats, to preserve precision.
- **Optional fields:** Many fields accept `null` or can be omitted entirely — both are treated as "no value". In `create_account`, the fields `lastName`, `projectType`, and `referrer` are optional; omit them or pass `null`. In `set_up_project`, the fields `planningRef`, `estimatedCompletion`, `previousUse`, and `vacancyPeriod` are optional in the same way. Fields that are always required (e.g. `email`, `claimantRoute`, `projectId`) must be present and non-null. For `list_line_items`, `limit` and `offset` default to `100` and `0` respectively when omitted.
