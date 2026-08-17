# VATBuild MCP Tool Reference

**Transport:** Streamable HTTP (JSON-RPC 2.0)
**Endpoint:** `POST /mcp`
**Authentication:** Bearer API key required for all tools that read or write project data. The stateless classification tool (`check_line_item`) is publicly accessible via stateless HTTP without a key. **MCP session clients** (Claude Desktop, ChatGPT connector, Gemini CLI, Copilot Chat, Zed) can complete the `initialize` handshake without credentials and call the public `check_line_item` tool with no key at all. Auth is enforced per-tool: calling a gated tool without a key returns HTTP 200 with a `registration_required` payload; calling one with an invalid, expired, or revoked Bearer token returns HTTP 401 with `WWW-Authenticate: Bearer resource_metadata=…` (RFC 9728), triggering OAuth discovery. Supply a key to use the project tools — a key is no longer needed merely to connect.

**Rate limiting:** All requests to `POST /mcp` are rate-limited. Unauthenticated calls (e.g. `check_line_item`) are capped at **60 requests per minute per IP address**. Authenticated calls are capped at the same rate per API key. Write tools (`route_line_item`, `answer_vat_complex_question`, `reclassify_companion_items`, `submit_invoice_data`) carry an additional limit of **10 requests per minute**. Requests exceeding these limits receive HTTP 429 with a `Retry-After` header.

**Strict input schema validation:** All tool input schemas are strict — sending extra or unknown fields returns a structured JSON-RPC error payload (HTTP 200, `error.code` and `error.message` set) rather than silently ignoring the extra data. HTTP 400 is reserved for transport-level failures (malformed JSON or excessively nested request bodies). Pass only the fields documented for each tool; omit optional fields entirely or pass `null` rather than sending unrecognised field names.

**Agent workflow guide:** The complete end-to-end sequence — from stateless classification through project setup, invoice upload, question answering, and report generation — is in [agent-workflow-guide.md](agent-workflow-guide.md). Start there if you are building an AI agent integration.

**Client integration guides:** Step-by-step setup instructions, agent workflow examples, OAuth/PKCE configuration, and scopes references are available for each supported AI client:
[claude-integration.md](claude-integration.md) · [chatgpt-integration.md](chatgpt-integration.md) · [gemini-integration.md](gemini-integration.md)

---

## Server scope — Phase 1A

> **Read this first.** The VATBuild MCP server is in Phase 1A. Understanding these constraints prevents wasted tool calls and mis-routed claims.

### Supported claimant routes

| Route | Scheme | Status |
|---|---|---|
| `self_build_431nb` | New-build self-build (VAT431NB) | ✅ Fully supported |
| `self_build_431c` | Conversion self-build (VAT431C) | ✅ Fully supported |
| `self_build_standard` | Standard-rate renovation | ✅ Supported (no refund scheme — informational routing only) |
| `self_build_reduced` | Reduced-rate renovation (Notice 708 s8) | ✅ Supported (5% applied at source by supplier — nothing to reclaim from HMRC; informational routing only) |
| `developer` | VAT-registered developer | 🚫 Not yet active — `set_up_project` accepts the value but classification returns `ROUTE_NOT_SUPPORTED` |
| `contractor` | VAT-registered contractor | 🚫 Not yet active — same restriction as `developer` |

**Phase 1A handles self-builder VAT reclaim schemes only.** Developer and contractor routes, Domestic Reverse Charge (DRC) classification, and CIS subcontractor VAT are not yet active. Do not pass `developer` or `contractor` to `check_line_item` or `route_line_item` — the response will contain `ROUTE_NOT_SUPPORTED`.

### One project per VAT regime

A VATBuild project represents a **single VAT regime**. A build that spans two regimes — for example a barn conversion (`self_build_431c`) with a new detached annexe (`self_build_431nb`) — requires **two separate projects**. All invoices in a project are assessed under the same rules. Uploading a mixed-regime invoice to the wrong project produces incorrect outcomes.

### Pending items must never enter confirmed totals

Line items with `reviewStatus: "pending"` carry `provisional: true`. Their `reclaimAmount` and `claimRoute` values are unconfirmed estimates. **Do not sum, present, or act on pending amounts as confirmed figures.** Only items with `reviewStatus: "approved"` belong in claim totals or user-facing summaries.

### User-confirmation boundary

An AI agent **must never** submit answers to VAT questions without the user's explicit confirmation. `answer_vat_complex_question` persists a legally significant routing decision — the claimant, not the agent, is responsible for accuracy to HMRC. Always surface the question and wait for the user to confirm before calling this tool.

### Final report export is web-only

`generate_report` provides a structured claim summary for agents to present. The downloadable HMRC submission files (VAT431NB/431C forms, Excel schedules, PDF summary) are produced in the **VATBuild web app**. Direct the user to **vatbuild.com** when they are ready to download and submit.

---

## Connecting with Gemini

VATBuild's MCP endpoint is directly compatible with Gemini CLI, Google AI Studio,
Vertex AI Agent Builder, and the Gemini API — no server-side changes required.

**Gemini CLI** — add to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "vatbuild": {
      "url": "https://vatbuild.com/mcp",
      "type": "http",
      "headers": {
        "Authorization": "Bearer vb_live_YOUR_API_KEY_HERE"
      }
    }
  }
}
```

After saving, start a new `gemini` session and the VATBuild tools are available
immediately. Get your API key from **Settings → API Keys** in the VATBuild web app,
or call `create_account` / `authenticate_account` via MCP to obtain one. A key with
no scopes is sufficient for `check_line_item`-only access; a key is needed only for
the project tools, not to connect or call `check_line_item`.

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
A key with no scopes is sufficient for `check_line_item`-only access; a key is needed
only for the project tools, not to connect or call `check_line_item`.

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
      "type": "http",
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
      "type": "http",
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
VATBuild web app, or call `create_account` / `authenticate_account` via MCP. A key
with no scopes is sufficient for `check_line_item`-only access; a key is needed only
for the project tools, not to connect or call `check_line_item`.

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

### Host compatibility

Not all MCP hosts can use a key obtained at runtime through the device-code flow:

| Client | Can inject a runtime key? | Recommended auth method |
|---|---|---|
| Claude Desktop | **No** — reads `Authorization` from config file at startup | OAuth 2.1 / PKCE **or** paste key into `claude_desktop_config.json` |
| ChatGPT desktop / connector | **No** — reads config from `~/.codex/config.toml` at startup | OAuth 2.1 / PKCE **or** paste key into config file |
| Gemini CLI | **No** — reads config from `~/.gemini/settings.json` at startup | OAuth 2.1 / PKCE **or** paste key into settings file |
| Custom / scripted client | **Yes** — can set `Authorization` header dynamically | Device-code flow works end-to-end |

When `poll_authentication` returns `{ status: "ready" }`, the response includes a
`key_retrieval_url` — a one-time browser link. Give this URL to the user and ask them
to open it in their browser. The page shows their API key and a ready-to-paste config
snippet for their MCP client. **Do NOT display the key in the chat transcript.**
The user must paste the key into their host config file, then **fully quit** the client
(not just close the chat window — closing the window alone leaves the process running
and picks up the old config), then relaunch it. After relaunch, call
`check_account_status` to confirm the correct account is active. Standard hosts cannot
self-configure at runtime.

For Claude Desktop, ChatGPT, and Gemini CLI, **OAuth 2.1 / PKCE is the recommended
authentication path** — these clients auto-discover the auth endpoints and drive the
browser-based flow without requiring the agent to handle or display keys at all. See
[claude-integration.md](claude-integration.md), [chatgpt-integration.md](chatgpt-integration.md),
and [gemini-integration.md](gemini-integration.md) for OAuth setup details.

### Obtaining a key

**Option A — OAuth 2.1 / PKCE (recommended for Claude Desktop, ChatGPT, Gemini CLI):**

Claude Desktop, ChatGPT connectors, and Gemini CLI implement RFC 9728 auto-discovery.
They can drive the full browser-based PKCE flow without any agent intervention — no key
is ever displayed in the conversation. See [Token lifetimes (OAuth)](#token-lifetimes-oauth)
and the per-client integration guides for setup steps.

**Option B — device-code flow (for custom / scripted MCP clients):**

1. Call `authenticate_account` with the user's email address.
2. The tool returns a `user_code`, `request_id`, and `poll_hint`; a one-time magic link is sent to the user's inbox.
3. Show the `user_code` to the user and ask them to check their email and click "Approve API access".
4. Poll `poll_authentication({ request_id })` every 3–5 seconds.
5. When the user approves, the response becomes `{ status: "ready", key_retrieval_url }`.
6. Give the user `key_retrieval_url` and ask them to open it in their browser — the page
   shows their API key and a ready-to-paste config snippet. **Do NOT display the key in
   the chat.** The user pastes it into their host config file, then fully quits and relaunches
   the client. Standard hosts cannot accept a runtime key.
7. Call `check_account_status` after relaunch to confirm the correct account is active.

**Option C — web dashboard:**

The user copies their key from **Account → API Keys** in the VATBuild web app and pastes it into their host config file out-of-band. This is the simplest path for users who are already logged into the web app.

**Option D — account creation:**

Call `create_account`. The tool sends a **confirmation email** and returns a `verification_email_sent` acknowledgement — **no API key is included in the response, and no account exists yet**. The account is only created when the user clicks the confirmation link. Once they have clicked, call `authenticate_account` (same email) → `poll_authentication` to receive the key, then direct the user to paste it into their host config file, or the user can copy it directly from **Account → API Keys** in the web app.

### Switching accounts

If the current Bearer key is for the wrong account:

1. Call `authenticate_account` for the target email → receive `user_code` and `request_id`.
2. Show the `user_code` to the user and ask them to check their email and click "Approve API access".
3. Poll `poll_authentication` until `status: "ready"` → receive `key_retrieval_url`.
4. Give the user `key_retrieval_url` and ask them to open it in their browser — the page shows
   the API key and a ready-to-paste config snippet. **Do NOT display the key in the chat.**
   The user pastes it into their host config file.
5. The user must **fully quit** the client (not just close the chat window — closing the window
   alone leaves the process running and picks up the old config) and relaunch it.
6. Call `check_account_status` to confirm the new account is active. If it still returns the old
   account, the client was not fully quit — ask the user to quit completely and relaunch again.

### Scopes

API keys carry one or more scopes that restrict which tools they can call:

| Scope | Required by |
|---|---|
| *(any authenticated key)* | `check_account_status`, `list_projects`, `list_line_items`, `list_invoices`, `assess_project_eligibility`, `set_up_project` — the server enforces authentication but does **not** check a specific scope for these tools |
| `projects:write` | `set_up_project` — including this scope is recommended for least-privilege key hygiene; the server currently accepts any authenticated key |
| `line_items:write` | `route_line_item`, `answer_vat_complex_question`, `reclassify_companion_items`, `submit_invoice_data` — scope enforced server-side |
| `jobs:read` | — (REST only: `GET /api/v1/jobs/{jobId}`) |
| `invoices:write` | `submit_invoice_data` (upload-only alternative to `line_items:write`) — also covers `POST /api/v1/invoices` and `POST /api/v1/invoices/lock` |

Keys created via `create_account` or `authenticate_account` carry all scopes. Keys created in **Account → API Keys** may be restricted. If a call is rejected with `INSUFFICIENT_SCOPE`, the key needs the missing scope added via the web app.

> **Note: `submit_invoice_data` accepts two scopes.** A key with either `invoices:write` (upload-only) or `line_items:write` (broader write access) can call `submit_invoice_data`. Use `invoices:write` for keys that should only upload invoices without being able to route line items.

### Public tools (no auth required)

`check_line_item`, `create_account`, and `authenticate_account` are accessible without a Bearer key via **stateless HTTP** (curl, REST clients, batch pipelines).

> **Note for MCP session clients (Claude Desktop, ChatGPT connector):** Session clients can complete the `initialize` handshake without credentials and call `check_line_item` with no key. Auth is enforced per-tool: calling a gated tool without a key returns HTTP 200 with a `registration_required` payload; calling one with an invalid, expired, or revoked Bearer token returns HTTP 401 with `WWW-Authenticate: Bearer resource_metadata=…` (RFC 9728), triggering OAuth discovery. Supply a key to use the project tools — a key is no longer needed merely to connect.

### Token lifetimes (OAuth)

When authenticating via the OAuth 2.1 PKCE flow, tokens have the following lifetimes:

| Token | Lifetime | Notes |
|---|---|---|
| Access token | **1 hour** | Sent as `Authorization: Bearer` on every MCP request |
| Refresh token | **30 days** | Exchange for a new access token via `POST /oauth/token` with `grant_type=refresh_token` |
| Authorization code | **10 minutes** | One-time use; exchange immediately after the user approves the authorization request |

**Refreshing an access token:** When an access token expires the server returns HTTP 401 with a `WWW-Authenticate` header. Exchange the refresh token for a new access token before the 30-day window closes:

```http
POST /oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=refresh_token
&refresh_token=<your_refresh_token>
&client_id=<your_client_id>
```

The response includes a new `access_token` (and typically a rotated `refresh_token`). RFC 9728-compliant MCP clients (Claude Desktop, ChatGPT connector) handle this refresh cycle automatically when they receive a 401 with the `WWW-Authenticate` header.

VATBuild API keys (obtained via `authenticate_account` / `poll_authentication` or the web dashboard) do not expire and do not require a refresh flow.

---

## `check_line_item` *(public, no auth required)*

Classify a single construction invoice line item against UK VAT rules under HMRC Notice 708, without storing any data. Suitable for pre-flight checks, integrations, and batch pipelines that manage their own persistence.

**Daily call cap:** Unauthenticated callers and authenticated callers on the free or `self_build` plan are limited to **5 calls per 24 hours** (per IP address for anonymous callers; per API key for authenticated callers). Paid subscribers are exempt from the daily cap — `self_build` plan users are **not** exempt. When the limit is reached the response body contains `{ ok: false, error: "daily_limit_reached", upgradeUrl: "https://vatbuild.com/#pricing", retryAfterSecs }` (MCP) or HTTP 429 with the same JSON and a `Retry-After` header (REST). The per-minute endpoint cap (60 req/min) applies independently.

### Inputs

| Field | Type | Description |
|---|---|---|
| `context.projectType` | string | Type of construction project (e.g. new build, conversion) |
| `context.newDwelling` | `"yes"` \| `"no"` | Whether the project produces a new dwelling |
| `context.buildingType` | string | Building classification |
| `context.claimantRoute` | string | **Required.** The VAT reclaim route that applies to this project — determines which HMRC rules fire. This field must be present and non-null; omitting it or passing `null` returns `{ ok: false, error: "MISSING_CLAIMANT_ROUTE" }`. Valid values: `self_build_431nb` (new-build self-build; services zero-rated, materials 20% reclaimable via VAT431NB), `self_build_431c` (qualifying conversion; services 5% reclaimable via VAT431C), `self_build_standard` (standard renovation; no zero-rating or refund relief), `self_build_reduced` (renovation of empty dwelling; 5% reduced rate at source, no refund scheme). Additional routes (`developer`, `contractor`) are planned for a future release and are not yet accepted — submitting them returns a `ROUTE_NOT_SUPPORTED` error. |
| `item.lineText` | string | The invoice line description |
| `item.netAmount` | string (decimal) | Net amount on the line |
| `item.vatCharged` | string (decimal) | VAT amount charged |
| `item.supplyType` | string \| null | Nature of supply — see **supplyType values** table below. Null = unknown (engine uses heuristics) |
| `item.identifierName` | string \| null | Work category from the VATBuild taxonomy |
| `item.vatComplexTypeHint` | string \| null | Complex-VAT type hint — see **vatComplexTypeHint values** section below. Null = no hint (engine auto-detects from line text) |
| `item.esmStatus` | `"qualifying_esm"` \| `"ancillary_to_esm"` \| `null` | ESM status — see valid values below. Any other value is treated as null (no ESM treatment). |
| `item.relation` | string \| null | AI relation label; `"Likely not claimable"` soft-excludes the item |
| `item.confirmedAnswer` | boolean \| string \| null | Set this only after a previous `check_line_item` call returned `pending_complex_answer` for this item. Pass `null` on the first call — do not pre-fill a guess. Valid values: `true` = user answered "yes" to the confirmation question; `false` = user answered "no"; `"supply_only"` = user confirmed the item is supply-only (three-way question); `"construction"` = user confirmed the item is a construction service (three-way question). For vague-description answers (`"vague_labour"`, `"vague_materials"`, `"vague_professional"`, `"vague_other"`) see **confirmedAnswer values by vatComplexType** in `answer_vat_complex_question`. |
| `item.esmInvoiceCtx` | boolean | Invoice-level context flag: set to `true` when this invoice contains at least one qualifying ESM installation line (`esmStatus="qualifying_esm"`). This affects how other lines on the same invoice are classified — ancillary items follow the ESM zero-rate treatment. Pass `false` when there is no ESM line on this invoice, or when the invoice context is not known. |
| `item.saiInvoiceCtx` | boolean | Invoice-level context flag: set to `true` when this invoice contains at least one non-ESM supply-and-install line on a `431nb` or `431c` project. This affects how companion lines on the same invoice are classified. Pass `false` when there is no such line on this invoice, or when the invoice context is not known. |
| `verbose` | boolean | When `false`, the `rule` field (label, noticeRef, explanation) is omitted from the response. Defaults to `true` (rule annotation always included). Use `false` in batch pipelines where rule copy is not needed on every call — the annotation adds ~150 tokens per response. |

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

> **Important:** The following aliases are also accepted and map to the correct supply class:
> - `"materials_only"`, `"goods"` → treated as `"materials"` (materials class)
> - `"service"`, `"install"` → treated as `"labour"` (service/labour class)
>
> Any value that is **not** in the table above and **not** one of the aliases above (e.g. `"professional_fees"`, `"esm"`) is treated as `null` for the supply-class lookup but does **not** trigger heuristics — the item may be misclassified. Always prefer the exact canonical strings where possible.
>
> Professional fees (`"professional_services"`) are excluded from the VAT431NB and VAT431C schemes under Notice 708. They route to `not_reclaimable` regardless of whether VAT was charged. Do not send `"professional_fees"` — that value is not recognised.

### vatComplexTypeHint values

| Value | Behaviour | What it covers |
|---|---|---|
| `esm_install` | confirm | Energy-saving materials installation (insulation, solar panels, heat pumps, wind turbines, etc.) |
| `supply_and_install` | confirm | Supplier both supplies goods and installs them — routing depends on whether the installation is a qualifying construction service |
| `disability_adaptation` | confirm | Works for a disabled or chronically sick person under VATA 1994 s59/60 (stairlifts, grab rails, wet rooms, hoists, through-floor lifts, widened doorways, etc.) |
| `vague_description` | confirm | Line text too vague to classify without clarification (e.g. "labour", "works as agreed", "as per quote", "materials") |
| `fitted_furniture` | confirm | Fitted kitchen or basic fitted wardrobe — two qualifying paths exist under Notice 708 §13.5; see [Qualifying fitted furniture](#qualifying-fitted-furniture-notice-708-135) in the routing guide |
| `soft_landscaping` | confirm | Ornamental planting, trees, hedging — qualifies only if required by planning condition. Note: topsoil, grass seeding and plain turfing within the site curtilage auto-qualify as closely connected construction works (Notice 708 s3.3.4) and do not need this hint. |
| `hard_landscaping` | confirm | External paving, driveways, patios, retaining walls — qualifies only if required by planning condition or integral to construction |
| `garage_outbuilding` | confirm | Detached garage, garden room, or outbuilding — qualifies only if within planning permission scope |
| `av_installation` | confirm | Audio-visual equipment installation (speakers, screens, home cinema) — note: CCTV and video surveillance are auto-blocked before this gate fires (see text-auto-detected blocked categories below) |
| `utility_split` | confirm | Utility or broadband connection charge — may need apportioning between qualifying and non-qualifying use |
| `engineer_inspection` | confirm | Structural engineer inspection, stage sign-off, or structural calculations |
| `specialist_site_visit` | confirm | Party wall survey, ecology/bat survey, or protected-species assessment |
| `internal_decoration` | confirm | Internal decorating, cornice, dado rails, plaster mouldings |
| `plant_hire` | confirm | Plant hire — qualifies as a construction service only when erection labour is included, not hire-only |
| `carpet_flooring` | block | Carpets, soft flooring, underlay — always excluded under HMRC Notice 708 (no question asked; auto-routed to `not_reclaimable`) |
| `loft_ladder` | confirm | Loft ladder or loft hatch — disambiguation question: **"ladder"** (loft-access ladder or hatch fitting, excluded under Notice 708 §13.3 → `not_reclaimable`) or **"insulation"** (ESM insulation or draught-sealing works to the hatch opening, qualifying under Notice 708/6 §2.5.1 → routes as ESM supply-and-install) |

`block` types are auto-excluded with no question. `confirm` types return `pending_complex_answer` as the `claimRoute` until a `confirmedAnswer` is provided.

### Text-auto-detected blocked categories

The following categories are permanently blocked based on line-text matching alone — no `vatComplexTypeHint` is needed and no confirmation question is asked. Items matching these patterns are immediately routed to `not_reclaimable` regardless of supply type or project route, and each returns a specific `firedRuleId` with a plain-English HMRC-referenced explanation in `rule.explanation`.

| Category | Blocked items | HMRC basis | Carve-outs (not blocked) |
|---|---|---|---|
| Domestic appliances / white goods | Fridges, freezers, washing machines, dishwashers, tumble dryers, ovens, hobs, cookers, range cookers, and other domestic appliances | Notice 708 §§13.6, 13.9 | Boilers, heat pumps, and other heating appliances — these are qualifying items under Notice 708 and are not blocked |
| Outdoor leisure facilities | Outdoor swimming pools, hot tubs, jacuzzis, outdoor spas, tennis courts | Notice 708 §3.3.5 | Indoor pools or spa rooms forming part of the dwelling fabric |
| Garden water feature / ornamental pond | Ornamental ponds, wildlife ponds, garden ponds, water features, garden fountains, and decorative fountains | Notice 708 §3.3.5 | No carve-out — these decorative garden elements are not qualifying construction works regardless of how they are described |
| Electrically operated blinds | Motorised, electric, automated, or remote-controlled blinds and shutters | HMRC DIY disallowable list (updated March 2025) | None (manual blinds are separately blocked — see row below) |
| Window blinds / window covering goods | Roller blinds, vertical blinds, venetian blinds, Roman blinds, blackout blinds, made-to-measure blinds, window blinds (generic) | Notice 708 §13; HMRC DIY disallowable list | Pure blind-fitting / installation labour (no goods supply) — may qualify as a construction service |
| Purchased plant, tools, and equipment | Cement mixers, wheelbarrows, power tools, hand tools, and other equipment purchased for use during construction | HMRC DIY disallowable list | Plant hired with an operator — handled via the `plant_hire` vatComplexType route |
| Works before planning permission | Demolition or site investigation carried out before qualifying planning permission was granted | Notice 708 §3.3.6 | Demolition or site clearance after planning permission has been granted — zero-rated on 431NB |
| Soft furnishings and garden items | Curtains, drapes, voiles; garden and outdoor furniture (patio sets, chairs, tables, benches); standalone garden structures (gazebos, pergolas, summer houses, garden sheds) | HMRC DIY disallowable list; Notice 708 §3.3.5 | Curtain poles and tracks — handled via the `fitted_furniture` vatComplexType route; integral outbuilding/store rooms built concurrently with the dwelling — handled via the `garage_outbuilding` route |
| Freestanding furniture | Sofas, settees, couches, armchairs, chaise longues, chests of drawers, sideboards, bookcases, bookshelves; and items explicitly described as freestanding (freestanding wardrobe, freestanding cabinet, freestanding dresser, freestanding unit, freestanding storage) | HMRC DIY disallowable goods list; HMRC Notice 431NB | Fitted furniture installed by the same contractor (fitted wardrobes, built-in storage, bespoke joinery) — those are handled via the `fitted_furniture` vatComplexType confirmation question; freestanding baths and other plumbing fixtures are incorporated building materials and are not affected |
| Electric gate motor / automated gate | Electrically powered gate motors, actuators, remote controls, and intercoms | HMRC DIY disallowable goods list | Manual or pedestrian gates without powered components — these remain reclaimable as boundary works |
| Separately invoiced transport / haulage | Standalone haulage charges, freight, carriage charges, and separately invoiced transport or delivery lines | HMRC DIY disallowable goods list | Delivery included on the same invoice line as qualifying materials (e.g. "bricks with delivery included") — remains qualifying |
| Broadband / telecoms connection | Broadband installation, fibre connection, internet connection, and general telecoms connections | HMRC DIY disallowable goods list | First-time electricity, gas, and mains water connections for the building — these are qualifying utility connections |
| CCTV / video surveillance | CCTV cameras, NVR/DVR recorders, IP cameras, and video surveillance systems | Notice 708 §13.9 | Fire alarms, smoke alarms, carbon-monoxide detectors, intruder-alarm panels, and alarm bells — qualifying safety equipment |
| Artificial grass / astroturf | Artificial grass, astroturf, synthetic turf, and fake grass products | HMRC DIY scheme disallowable goods list | Natural turf, topsoil, and grass seeding — qualifying landscaping works closely connected to construction |
| Greenhouse / glasshouse | Greenhouses and glasshouses (including structures permanently fixed to a concrete base) | HMRC DIY scheme disallowable goods list | No carve-out for fixed installation — the specific greenhouse exclusion applies regardless of how the structure is attached |
| Temporary / portable site lighting | Temporary site lighting, portable lighting towers, mobile lighting rigs used during construction | HMRC DIY scheme disallowable goods list | Permanent exterior or garden lighting installed as part of the finished dwelling — not affected by this rule |
| Temporary / portable site heater | Freestanding fan heaters, portable site heaters, construction-site heaters, and other temporary heating equipment used during construction and removed on completion | HMRC DIY scheme disallowable goods list; Notice 708 §3.1 | Permanent heating appliances — boilers, heat pumps, underfloor heating, and central heating systems — are not affected by this rule |
| Post-completion maintenance | Annual boiler services, annual heating servicing, ongoing maintenance, maintenance contracts, service agreements, and work explicitly described as carried out after completion | Notice 708 §3.3.2 | Construction-phase installation, commissioning, and snagging work with no post-completion signal — not caught by this rule |
| Replacement / separately supplied light bulbs | Separately supplied LED bulbs, replacement lamps, spare bulbs, halogen bulbs, fluorescent tubes — consumables, not incorporated building materials | HMRC DIY scheme disallowable goods list | Complete light fittings and permanently installed luminaires — not affected by this rule |
| TV aerials, satellite dishes, and aerial amplifiers | TV aerials, TV masts, aerial masts, aerial amplifiers, satellite dishes, and freeview aerials are **qualifying incorporated building materials** under HMRC Notice 708 §13.8.1 — they are reclaimable via the 431NB / 431C claim at 20% VAT. Permanent aerial cabling (first-fix wiring inside walls) also qualifies. These items are **not blocked**; they route as standard-rated materials. | Notice 708 §13.8.1 | No carve-out required — the items are reclaimable in full |
| Television sets / TV sets | Televisions, flat-screen televisions, wall-mounted televisions, smart TVs — consumer electronic appliances, not incorporated building materials | HMRC DIY scheme disallowable goods list; Notice 708 §13.6 | TV back boxes, TV sockets, TV cable points, and TV cabling — permanent building infrastructure that may qualify; TV units/cabinets handled via the fitted-furniture question; wall-mounting brackets are a separately blocked category — see the "Wall-mounting bracket / display mount" row below |
| Extension leads / temporary site distribution | Extension leads, temporary distribution boards, temporary site distribution equipment, and gang sockets — temporary site equipment, not incorporated into the building | HMRC DIY scheme disallowable goods list | Permanent consumer units, permanent distribution boards, and fixed electrical installations — not affected by this rule |
| Temporary generator / genset hire | Temporary and portable generator hire — diesel generators, gensets, mobile generators, site generators, temporary power generators — hired during construction and not incorporated into the building | HMRC DIY scheme disallowable goods list; Notice 708 §3.1 | Permanently installed standby generators forming part of the completed building — not affected by this rule |
| Skip hire / waste skip | Skip hire, waste skip hire, mini skip hire, roll-on roll-off skip hire, grab lorry hire, and skip collection — waste removal services, not qualifying construction services | HMRC DIY scheme disallowable goods list | General site clearance or licensed waste disposal services described without skip hire language — not affected by this rule |
| Portable / site toilet hire | Portable toilet hire, portaloo hire, porta-loo hire, site toilet hire, chemical toilet hire — temporary welfare facilities, not incorporated building materials | HMRC DIY scheme disallowable goods list | Permanent sanitary fixtures (baths, basins, shower trays, WC pans) incorporated into the finished dwelling — not affected by this rule |
| Scaffolding equipment hire only | Bare hire of scaffolding tubes, boards, fittings, and clips — without erection or dismantling labour — hire of goods, not a qualifying construction service | Notice 708 §3.4.2 / VCONST02750 | Scaffolding erection and dismantling (strike) labour follows the main project rate and is not blocked by this rule; combined erection + hire descriptions continue to the scaffold split assessment |
| Temporary site-fencing hire | Hired temporary site fencing — Heras panel hire, Heras panels (without hire language), fencing hire, fencing rental, barrier hire (crowd-control barriers, site barriers), hoarding hire, and Heras fencing hire — hire of goods, not incorporated into the building | HMRC DIY scheme disallowable goods list; Notice 708 §3.4.2 | Permanent boundary fencing erected as a qualifying construction service (not described with hire or rental language) — not affected by this rule |
| Consumable heating fuel | Heating oil, central heating oil, fuel oil, kerosene, gas oil, and oil for commissioning — consumable fuels purchased to generate heat during construction; consumed in use, not incorporated into the building fabric | HMRC DIY scheme disallowable goods list; Notice 708 §13 | Oil-fired boilers and other permanently installed oil-heating appliances — qualifying heating plant under Notice 708 §13.6 and not blocked by this rule |
| EV charging appliance / wallbox | The EV charging appliance (wallbox, EVSE unit, EV charging unit) when named as the primary supply — supply and installation of the chargepoint box itself | Notice 708 §§13.2 and 13.6 (policy-pending VAT-specialist sign-off) | Dedicated fixed cabling, circuit, trunking, conduit, and isolator supporting the installation — these may qualify as part of first-fix electrical works and should be invoiced separately |
| EV charger — split invoice required | Invoice lines that name both the EV charging appliance (wallbox / EVSE unit) and dedicated fixed infrastructure (cabling, circuit, isolator) in the same description — a mixed supply where the disallowable appliance and potentially qualifying infrastructure cannot be separated | Notice 708 §§13.2 and 13.6 (policy-pending VAT-specialist sign-off) | Descriptions that cover only the dedicated cabling, circuit, or isolator with no appliance/unit noun — those route as potentially qualifying first-fix electrical works |
| Domestic battery storage / inverter | Home battery storage systems, domestic battery packs, energy storage systems, solar battery systems, battery inverters, solar inverters, and off-grid inverters — consumer goods, not incorporated building materials | HMRC DIY scheme disallowable goods list; Notice 708 §13.6 | Inverter heat pumps, heat pump inverters, and inverter boilers — permanent heating plant that qualifies under Notice 708 §13.6 and is not blocked by this rule |
| Barbed wire / razor wire | Barbed wire fencing, razor wire, barbed tape, and razor coil — perimeter-security accessories, not qualifying incorporated structural elements | HMRC DIY scheme disallowable goods list; Notice 708 §13 | No carve-out — barbed and razor wire are disallowable regardless of fencing context; qualifying boundary fencing works supplied on the same line must be reissued as a separate line |
| Retractable awning | Awnings (including patio awnings, motorised awnings, electric awnings) and explicitly retractable canopies — not permanently incorporated into the dwelling fabric | HMRC DIY scheme disallowable goods list; Notice 708 §13 | Fixed and permanent canopies (e.g. a steel or GRP porch canopy built into the structure) — these are not described as awnings or retractable canopies and are not matched by this rule |
| Wall-mounting bracket / display mount | Wall mounting brackets, wall mounting arms, monitor arms, monitor mounts, display mounts, and screen mounts — consumer accessories for hanging televisions, monitors, or displays, not incorporated building materials | HMRC DIY scheme disallowable goods list; Notice 708 §13.6 | Wall-mounting brackets used in a radiator or towel-rail installation context — legitimate heating-plant fixing components, not display mounts; structural brackets (joist hangers, beam brackets, shelf brackets, curtain-rail brackets) are not matched by this rule and are not affected |
| Security / driveway bollards | Security bollards, driveway bollards, parking bollards, and retractable bollards — removable or surface-mounted security accessories, not qualifying construction works or incorporated building materials | HMRC DIY scheme disallowable goods list; Notice 708 §13 | No carve-out — all bollard types are disallowable; qualifying hard-landscaping or driveway works supplied on the same line must be reissued as a separate line |
| Water system commissioning / pipe chlorination | Water system commissioning, pipe chlorination, legionella risk assessment, and water sampling — post-installation testing and disinfection services required by water regulations, not qualifying construction services | Notice 708 §3.3.2; Water Supply (Water Fittings) Regulations 1999 | The qualifying plumbing installation works that precede commissioning (first-fix pipework, second-fix plumbing) remain reclaimable and should be invoiced on a separate line |
| Reusable / portable tools and tool storage | Cordless drills, cordless screwdrivers, impact drivers, cordless circular saws, jigsaws, drill bits, saw blades, toolboxes, tool chests, tool bags, tool belts, and tool kits — self-purchased reusable tools and tool-storage items, not incorporated building materials | HMRC DIY scheme disallowable goods list; Notice 708 §13 | Hired plant and equipment (including plant hired with an operator) — handled via the `plant_hire` vatComplexType route; purchased cement mixers and wheelbarrows — separately blocked (see "Purchased plant, tools, and equipment" row above) |
| Removable consumer electronics | Wireless routers, Wi-Fi routers, Wi-Fi access points, wireless access points, mesh Wi-Fi systems and nodes, streaming receivers, streaming sticks, streaming media players, streaming devices, and set-top boxes — removable consumer goods, not incorporated building materials | HMRC DIY scheme disallowable goods list; Notice 708 §13.6 | First-fix data cabling, ethernet outlets, data points, and wired structured-cabling infrastructure installed as part of the building fabric — not affected by this rule; television sets are a separately blocked category (see "Television sets / TV sets" row above); wall-mounting brackets are a separately blocked category (see "Wall-mounting bracket / display mount" row above) |

> **Mixed-supply lines:** When a blocked-category item appears on the same invoice line as qualifying construction works, the entire combined line is blocked and `reclaimAmount` is `"0"`. The `rule.explanation` in the response instructs the supplier to reissue two separate lines so the qualifying portion can be assessed independently.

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
| `outcome` | Object containing the VAT classification result. Key sub-fields below. |
| `outcome.claimRoute` | VAT routing decision. One of: `hmrc_refund`, `input_tax`, `zero_at_source`, `reduced_at_source`, `supplier_correction`, `undercharged_vat`, `not_reclaimable`, `input_tax_blocked`, `pending`, `pending_complex_answer`. Branch on equality; treat an unrecognised value as "needs human review" rather than erroring. |
| `outcome.reviewStatus` | Review state: `pending`, `approved`, or `no_action`. `no_action` means the line needs no reviewer action — it is the normal value for `zero_at_source` and `reduced_at_source` items, where VAT was correctly charged at source and there is nothing to reclaim. |
| `outcome.claimantReclaimBasis` | Basis on which the claimant may reclaim, or `null` when there is nothing to reclaim (e.g. `zero_at_source`). Always present. |
| `outcome.supplierInvoiceRate` | VAT rate the supplier should have charged, or `null` when not applicable. Always present. |
| `outcome.noActionNote` | Explanatory note from the classification engine. **Always present**. Non-`null` only on `pending_complex_answer` outcomes, where it states the question to resolve (or a potential-overcharge warning). `null` on every other outcome, including all `no_action` ones. Never infer `reviewStatus` from this field. |
| `outcome.firedRuleId` | Same opaque rule token as `data.firedRuleId` — present on the outcome object as a convenience copy. |
| `reclaimAmount` | Reclaimable amount as a decimal string (e.g. `"200.00"`), `"0"` when nothing is reclaimable, or `null` when no amount can be confirmed yet. `null` when `invalidRateBand: true` — the correct amount is unknown until the supplier reissues at the right rate. Always `"0"` when `correctionType: "scaffold_split"` is present. Treat as unconfirmed when `provisional: true` is present. |
| `firedRuleId` | Stable opaque identifier of the rule that produced this outcome (e.g. `"rule_a8f3c2d1e4b7f209"`). The same rule always returns the same value across requests; branch on equality but do not parse or pattern-match the format. |
| `advisoryRuleIds` | Array of opaque identifiers for advisory conditions that don't override the primary routing decision (e.g. an unexpected VAT rate band). Absent when no advisories apply. |
| `correctionType` | Present when the line cannot be corrected or reclaimed as a single charge without first being split. Currently one value: `"scaffold_split"` — the line mixes scaffolding hire (20%, standard-rated) with erection (potentially zero-rated on 431NB), HMRC requires these to be separated. When present, `reclaimAmount` is always `"0"` — **do not treat this as a confirmed correction**. Absent when no split condition applies. |
| `splitHint` | Advisory hint present when a permanently-blocked line (R_BLOCKED_*) also contains a qualifying construction item alongside a conjunction ("and" / "with" / comma). Fields: `detected: true`, `qualifyingTerm` (the qualifying noun found), `message` (plain-English action step). Example: `"Kitchen units and integrated oven"` → `{ detected: true, qualifyingTerm: "kitchen units", message: "Ask the supplier to reissue the invoice with the qualifying and blocked items separately itemised on distinct lines, or issue separate invoices if the original cannot be amended." }`. When present: `claimRoute` stays `not_reclaimable` (no routing change); read `message` for the suggested action and ask the supplier to reissue the invoice with the qualifying and blocked items separately itemised on distinct lines, or issue separate invoices if the original cannot be amended. Absent when no qualifying noun is found or when the conjunction only connects service verbs (fitting, installation, supply, etc.). |
| `invalidRateBand` | Present and `true` when the charged VAT rate (vatCharged ÷ netAmount) is not a valid UK VAT band (0%, 5%, 20%). This is always a supplier invoicing error. When present: `remedy` is always `"supplier_correction"`, `reclaimAmount` is `null`, `actualVatRate` shows the real computed rate (not snapped), and `invalidRateBandNote` contains actionable guidance. Absent when the rate is valid. |
| `invalidRateBandNote` | Plain-English explanation of the invalid rate band condition — states the charged rate, confirms it is not a valid UK VAT band, and instructs you to request a corrected invoice before any reclaim. Present only when `invalidRateBand: true`. |
| `provisional` | Present and `true` when `outcome.reviewStatus` is `"pending"` — the routing outcome is an unconfirmed estimate awaiting human review. **Do not treat `reclaimAmount` or `claimRoute` as confirmed monetary values when this field is present.** Use the VATBuild web app to approve pending items first. Absent when the outcome is confirmed. |
| `provisionalNote` | Human-readable explanation of the provisional state. Present when `provisional` is `true`. |
| `remedy` | Agent-facing action: `"hmrc_claim"` (file 431NB/431C form), `"supplier_correction"` (request corrected invoice — also set when `invalidRateBand: true`), `"split_required"` (line must be split — see `correctionType`; **do not propose or calculate a split allocation — only the supplier can provide separated lines; instruct the claimant to request an amended invoice with the hire and erection charged as two separate lines**), or `"none"` (no action needed). Always present. A concise alternative to parsing `claimRoute` strings. |
| `expectedVatRate` | The VAT rate (%) HMRC expects for this item: `0`, `5`, `20`, or `null`. For `supplier_correction` items this is the rate the supplier *should* have charged. For `hmrc_claim` items the supplier correctly charged this rate. Also set for `not_reclaimable` items where the supplier charged the correct rate (e.g. architect fees or carpets at 20%) — lets you confirm no overcharge exists. When `invalidRateBand: true`, reflects the correct rate for the item type. `null` for `pending` and `pending_complex_answer` items. |
| `actualVatRate` | The effective VAT rate (%) actually charged. **Normal case:** `0`, `5`, `20`, or `null` — snapped to the nearest UK VAT band. **Invalid rate band** (`invalidRateBand: true`): the real computed rate to 1 dp (e.g. `12.5`) — snapping is suppressed so you see the actual anomaly. `null` when `netAmount` is zero or missing. **Always check `correctionType` first** — when `scaffold_split` is present this is a blended rate, not a reliable correction signal. |
| `supplierCorrectionAmount` | Decimal string amount the supplier must refund as a credit note. Only present when `outcome.claimRoute === "supplier_correction"` AND `context.claimantRoute === "self_build_431c"`. This is Step 1 of the two-step 431C outcome (supplier refunds the VAT overcharge). Equals `reclaimAmount` for backward compatibility — use this named field when communicating the outcome to the user. |
| `hmrcClaimAmountAfterCorrection` | Decimal string amount the claimant can reclaim via the HMRC VAT431C form after obtaining the supplier credit note. Only present alongside `supplierCorrectionAmount`. Step 2 of the two-step 431C outcome (claimant submits the corrected 5% VAT on the HMRC form). Total benefit = `supplierCorrectionAmount` + `hmrcClaimAmountAfterCorrection`. |
| `dualOutcomeNote` | Plain-English explanation of the two-step 431C outcome. Present alongside `supplierCorrectionAmount`. Describes Step 1 (supplier credit note) and Step 2 (HMRC 431C form submission). Use the named amount fields rather than parsing this string. |
| `vatPaidAtCorrectRate` | Decimal string VAT amount correctly paid at the 5% reduced rate — informational only, NOT reclaimable. Only present when `outcome.claimRoute === "reduced_at_source"` and `remedy === "none"` (supplier charged the correct rate on a `self_build_reduced` project). `reclaimAmount` is always `"0"` for these items. |
| `requiresClaimantAttestation` | Present and `true` when `outcome.claimRoute === "pending_complex_answer"`. Signals that the question in `question.text` must be answered by the claimant directly — **do not infer the answer from the invoice text**. Absent on all other outcomes. |
| `question` | Object present when `requiresClaimantAttestation` is `true`: `{ id, text, allowedAnswers }`. `id` is the stable question type (e.g. `"esm_install"`). `text` is the exact question to present to the claimant verbatim. `allowedAnswers` is the list of values you may pass as `item.confirmedAnswer` on the next call. |
| `agentInstruction` | Present when `requiresClaimantAttestation` is `true`. Default: `"Do not infer this answer from the invoice. Ask the claimant to confirm it directly."` Some question types (e.g. `av_installation`, `fitted_furniture`, `fitted_furniture_wardrobe`, `fitted_furniture_kitchen`) override this with a more permissive instruction that allows the agent to self-resolve clear-cut descriptions from the invoice without escalating to the claimant. **Read this field on every response — do not assume the default.** |
| `rule.label` | Short label for the VAT rule applied |
| `rule.noticeRef` | HMRC Notice 708 section reference |
| `rule.explanation` | Plain-English explanation of the ruling |
| `rulesVersion` | Semver version string of the VATBuild classification engine (e.g. `"1.5.0"`). Always present on every successful response. Re-run any cached classification results when this value changes, as rule updates may alter outcomes for previously-classified items. |
| `contractVersion` | Date string (`YYYY-MM-DD`) of the most recent change to the response shape, allowed input values, or question registry (e.g. `"2026-08-01"`). Always present on every successful response. Update your parsing logic when this value changes — new response fields, new allowed answer values, or new question types may have been added. Changes independently of `rulesVersion`: a pure rule-logic update leaves `contractVersion` unchanged; a schema-breaking change advances `contractVersion` but may not bump `rulesVersion`. |
| `warnings` | Array of non-fatal warning objects present when the request contained stale or deprecated input values, or when a response field requires special handling. Absent when no warnings apply. Each entry: `{ code: string, message: string }`. Check every `ok: true` response for this field. See **`warnings` — ESM_STATUS_V2_VALUE** and **`warnings` — ACTUAL_RATE_INFORMATIONAL_ONLY** below. |

#### Example response

Only `ok` and `warnings` are top-level. `outcome`, `reclaimAmount`, `firedRuleId`, and `rule` all live under `data`. Read `response.data.outcome`, not `response.outcome`.

```json
{
  "ok": true,
  "data": {
    "outcome": {
      "claimRoute": "zero_at_source",
      "claimantReclaimBasis": null,
      "supplierInvoiceRate": null,
      "reviewStatus": "no_action",
      "noActionNote": null,
      "firedRuleId": "rule_8ef846f004032fed"
    },
    "reclaimAmount": "0",
    "firedRuleId": "rule_8ef846f004032fed",
    "rule": {
      "label": "New build dwelling — labour zero-rated",
      "noticeRef": "Notice 708 §3.2",
      "explanation": "Bricklaying labour supplied in the course of constructing a new qualifying dwelling is zero-rated under VATA 1994 Schedule 8 Group 5 Item 2."
    }
  }
}
```

`reclaimAmount` is `"0"` here because the supplier correctly charged no VAT — there is nothing to reclaim. `zero_at_source` is the success case, not a rejection.

#### `warnings` — ESM_STATUS_V2_VALUE

A `warnings` entry with `code: "ESM_STATUS_V2_VALUE"` appears when `item.esmStatus` contains a stale v2 value (`"none"` or `"supply_and_install"`). The value is silently treated as `null` (non-ESM), which means ESM supply-and-install items will be **misclassified** until the pipeline is updated.

| Warning field | Value |
|---|---|
| `code` | `"ESM_STATUS_V2_VALUE"` |
| `message` | Human-readable explanation of the stale value and the corrective action |

**Action:** update your extraction pipeline to emit `"qualifying_esm"` for ESM supply-and-install items, or `null` / omit the field for non-ESM items.

#### `warnings` — ACTUAL_RATE_INFORMATIONAL_ONLY

A `warnings` entry with `code: "ACTUAL_RATE_INFORMATIONAL_ONLY"` appears when `correctionType` is `"scaffold_split"`. It signals that `actualVatRate` reflects a **blended** rate charged on a combined scaffolding hire+erection line and must not be used to compute a correction amount or claim value.

| Warning field | Value |
|---|---|
| `code` | `"ACTUAL_RATE_INFORMATIONAL_ONLY"` |
| `message` | Human-readable explanation stating that `actualVatRate` is informational-only for this line and that the correct split amounts are unknown until the supplier re-issues two separate lines |

**Action:** when this warning is present, do not attempt to derive a correction from `actualVatRate` or `expectedVatRate`. Inform the user that the supplier must re-issue two separate lines (one for scaffolding hire at 20%, one for erection at the applicable project rate) before the item can be routed.

When `outcome.claimRoute` is `pending_complex_answer`, the item cannot be fully classified until a follow-up question is answered. `rule.label` and `rule.explanation` describe which question to ask. Then either:
- Re-call `check_line_item` with `item.confirmedAnswer` set (stateless, no persistence), or
- Call `answer_vat_complex_question` to resolve and persist the answer for a stored project line item.

---

## `set_up_project` *(requires auth)*

Create a new VATBuild project for the authenticated user. The project is created in an **unconfirmed-profile** state — the full AI wizard assessment has not run yet. The tool returns a direct link to the project in the VATBuild web app where the user can confirm their profile and begin uploading invoices.

> **Project scope — one project per VAT regime**
>
> A VATBuild project represents a single VAT regime. Every invoice uploaded to a project is assessed under the same rules; the `claimantRoute` set at creation applies uniformly to all line items.
>
> Some builds span more than one VAT regime. The classic example is a self-builder who is both **converting a barn** and **constructing a new separate dwelling annexe** in the same garden:
> - The conversion → `self_build_431c` (services at 5%, reclaimable via VAT431C)
> - The new annexe → `self_build_431nb` (services zero-rated at 0%, materials via VAT431NB)
>
> Each regime requires its own VATBuild project. Suppliers whose invoices cover work on both elements must issue **separate invoices** for each portion before either can be uploaded; a single blended invoice cannot be split inside VATBuild.
>
> **VATBuild's built-in helpers:**
> - The **project setup wizard** (web app) identifies multi-regime builds during the profiling questions and prompts the user to create separate projects. Agents working with users who configured their project via the web app can rely on this having been handled.
> - The **VAT Actions workflow** (visible on each project) automatically surfaces action items prompting the user to contact suppliers and contractors to request split invoices for the correct regime. Direct users to the VAT Actions tab when supplier follow-up is needed.
>
> **For agents using MCP directly:** ask the user whether their build involves more than one VAT regime *before* calling `set_up_project`. If it does, call `set_up_project` once per scheme — each project has its own `claimantRoute` and must be assessed for eligibility separately via `assess_project_eligibility` before any invoices are uploaded.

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
| `_testingPassphrase` | string (optional) | For internal testing only — do not pass in production. When set to the correct value, bypasses the developer/contractor route block so internal testers can exercise those code paths. |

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

### Inputs

All inputs are optional.

| Field | Type | Description |
|---|---|---|
| `filter.outstandingActionsOnly` | boolean (optional) | When `true`, only return projects that have at least one VAT Actions badge with `status: "action"`. |
| `filter.journeyStatus` | string (optional) | Filter to projects at a specific stage: `"profile_setup"`, `"invoice_review"`, `"complete"`, or `"archived"`. Maps to the derived `journeyStage` field in the response. |
| `filter.minReadinessScore` | integer 0–100 (optional) | Exclude projects whose readiness score is below this threshold. Projects with a `null` readiness score are excluded when this filter is set. |

### Outputs

Response envelope: `{ ok: true, data: { projects: [...] } }`

Each object in `data.projects` contains:

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | Project identifier |
| `name` | string | Project name |
| `address` | string \| null | Site address |
| `buildingType` | string \| null | Building classification (e.g. `"detached house"`, `"barn conversion"`) |
| `claimantRoute` | string \| null | Internal route key (e.g. `"self_build_431nb"`) |
| `scheme` | string | Human-readable scheme label: `VAT431NB`, `VAT431C`, `developer`, `contractor`, or `none` |
| `journeyStatus` | string | Raw DB workflow stage: `"active"`, `"complete"`, or `"archived"` |
| `journeyStage` | string | Derived, agent-friendly stage: `"profile_setup"` (active + profile not confirmed), `"invoice_review"` (active + profile confirmed), `"complete"`, or `"archived"`. Use this instead of `journeyStatus` for workflow branching — it tells you whether the user needs to confirm their profile before invoices can be submitted. |
| `profileConfirmed` | boolean | Whether the AI assessment wizard has been completed |
| `vatActions` | array \| null | Array of VAT Actions badge objects, each with at least a `status` field (`"action"` = outstanding action needed, `"ok"` = no action). Use the `outstandingActionsOnly` filter on `list_projects` to return only projects with at least one `"action"` badge. `null` when no VAT Actions have been computed yet. |
| `hmrcReclaim` | string | VAT paid by the claimant that can be recovered **directly from HMRC** via a VAT431NB or VAT431C form (decimal string, GBP). Covers claim routes: `hmrc_refund`, `full_hmrc_refund`, `zero_at_source`, `esm_zero_rate`. **`reduced_at_source` is excluded** — that route means the supplier correctly charged the 5% reduced rate at source (`self_build_reduced`); `reclaimAmount` is always `"0"` for these items and there is nothing to reclaim from HMRC. Use this figure when advising on what to submit to HMRC. |
| `supplierCorrections` | string | VAT **overcharged** by suppliers at the wrong rate; the supplier must issue a corrected invoice or credit note before this can be recovered (decimal string, GBP). Covers claim route: `supplier_correction`. This is NOT directly claimable from HMRC — it requires supplier follow-up first. |
| `eligibleReclaim` | string | Total eligible reclaim amount — equals `hmrcReclaim + supplierCorrections` (decimal string, GBP). Retained for backward compatibility. |
| `netSpend` | string | Total net spend across all invoices (decimal string, GBP) |
| `readinessScore` | number \| null | 0–100 readiness score (HMRC schemes only; null for non-claim routes) |
| `invoiceCount` | number | Number of invoices uploaded to the project |
| `lineItemCounts.total` | number | Total line items across all invoices |
| `lineItemCounts.pending` | number | Line items with `reviewStatus = "pending"` (awaiting review) |
| `lineItemCounts.approved` | number | Line items with `reviewStatus = "approved"` **only**. Items with `reviewStatus` `"no_action"` or `"rejected"` are counted in neither bucket, so `pending + approved` can be less than `total`. Do **not** compute outstanding work as `total − approved` — use `lineItemCounts.pending`. |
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

## `generate_report` *(requires auth)*

Generate a structured claim-schedule report for a VATBuild project. Returns summary totals, an HMRC claim block, a per-supplier correction breakdown, and a readiness assessment.

This is the **"what can I claim and am I ready to submit?"** tool that completes the review workflow. It separates the two recovery streams — HMRC claim and supplier corrections — so agents can communicate clear next steps.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | The project to report on. Use `list_projects` to discover project IDs. |
| `includeLineItems` | boolean \| null | When `true`, include the full per-line-item schedule. Pass `false` or `null` for summary-only (default). |

### Outputs

Response envelope: `{ ok: true, data: { summary, hmrcClaim, supplierCorrections, readinessAssessment } }`

#### `data.summary`

| Field | Type | Description |
|---|---|---|
| `totalHmrcClaimAmount` | string (decimal GBP) | Total reclaimable directly from HMRC |
| `totalSupplierCorrectionAmount` | string (decimal GBP) | Total overcharge requiring supplier correction |
| `totalReclaimableAmount` | string (decimal GBP) | Sum of both streams |
| `itemCount` | integer | Number of approved reclaimable line items |
| `pendingItemCount` | integer | Items still awaiting review |
| `unresolvedItemCount` | integer | Items with no routing outcome yet |
| `reportGeneratedAt` | string (ISO 8601) | Timestamp when the report was generated |

#### `data.hmrcClaim`

The HMRC claim covers items routed via `hmrc_refund`, `full_hmrc_refund`, `input_tax`, `zero_at_source`, and `esm_zero_rate`. These are submitted directly to HMRC via VAT431NB or VAT431C forms. **`reduced_at_source` items are not included** — that route means the supplier correctly applied the 5% reduced rate at source and there is nothing further to reclaim from HMRC.

| Field | Type | Description |
|---|---|---|
| `amount` | string (decimal GBP) | Total HMRC claim amount |
| `invoiceCount` | integer | Number of invoices contributing to the HMRC claim |
| `lineItemCount` | integer | Number of line items in the HMRC claim |
| `readyToSubmit` | boolean | `true` when: project profile is confirmed, all items are resolved, and there is ≥1 reclaimable item |

#### `data.supplierCorrections` (array)

One entry per supplier with correction items (`supplier_correction` or `undercharged_vat` routes). These are amounts the supplier **overcharged** — the supplier must issue a corrected invoice or credit note before the user can recover the money.

| Field | Type | Description |
|---|---|---|
| `supplierName` | string \| null | Supplier name |
| `supplierVatNumber` | string \| null | Supplier VAT number |
| `correctionAmount` | string (decimal GBP) | Amount the supplier must correct |
| `invoiceCount` | integer | Number of invoices involved |
| `lineItemIds` | UUID[] | Line item IDs for the correction items |

#### `data.readinessAssessment`

| Field | Type | Description |
|---|---|---|
| `score` | number (0–100) | Readiness score — higher is better |
| `blockers` | string[] | Plain-English list of issues preventing HMRC submission. Empty when the project is ready. |

#### `data.lineItems` (when `includeLineItems: true`)

Full per-line-item schedule for all approved reclaimable items. Matches the `list_line_items` per-item shape exactly — same fields, same `remedy`/rate additions.

### Error responses

| `error` code | Meaning |
|---|---|
| `NOT_FOUND` | `projectId` does not exist or does not belong to the caller |
| `NO_ITEMS_CLASSIFIED` | No items have been classified yet — upload invoices and route pending items first |

### Example response

```json
{
  "ok": true,
  "data": {
    "summary": {
      "totalHmrcClaimAmount": "4250.00",
      "totalSupplierCorrectionAmount": "800.00",
      "totalReclaimableAmount": "5050.00",
      "itemCount": 12,
      "pendingItemCount": 0,
      "unresolvedItemCount": 0,
      "reportGeneratedAt": "2026-07-29T11:00:00.000Z"
    },
    "hmrcClaim": {
      "amount": "4250.00",
      "invoiceCount": 8,
      "lineItemCount": 10,
      "readyToSubmit": true
    },
    "supplierCorrections": [
      {
        "supplierName": "ABC Builders Ltd",
        "supplierVatNumber": "GB123456789",
        "correctionAmount": "800.00",
        "invoiceCount": 2,
        "lineItemIds": ["uuid-1", "uuid-2"]
      }
    ],
    "readinessAssessment": {
      "score": 95,
      "blockers": []
    }
  }
}
```

### Typical full workflow

```
set_up_project → submit_invoice_data (×N) → list_invoices (poll)
  ↓
list_line_items (status: "pending") → route each item
  ↓
generate_report({ projectId }) → present claim schedule to user
  ↓
if readyToSubmit: advise HMRC submission
if blockers: present blockers and ask user to resolve
if supplierCorrections: advise supplier contact for each entry
```

---

## `get_invoice` *(requires auth)*

Retrieve the full extracted document for a single invoice — header fields plus all extracted line items with their current VAT routing outcomes.

This is the **"did my upload work and what did it find?"** query agents need after `submit_invoice_data`. Rather than piecing together header data from `list_invoices` and line items from `list_line_items`, this tool returns everything for one document in a single call.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | The project that owns this invoice. Required for ownership verification. Use `list_projects` to discover project IDs. |
| `documentId` | UUID | The document to retrieve. Use `list_invoices` to discover document IDs. |

### Outputs

Response envelope: `{ ok: true, data: { document, lineItems } }`

#### `data.document` — invoice header

| Field | Type | Description |
|---|---|---|
| `documentId` | UUID | Document identifier |
| `filename` | string | Original uploaded filename |
| `supplierName` | string \| null | Extracted supplier name |
| `supplierVatNumber` | string \| null | Supplier VAT registration number |
| `invoiceRef` | string \| null | Invoice reference / number from the header |
| `invoiceDate` | string \| null | Invoice date |
| `totalNet` | string \| null | Sum of all line item `netAmount` values as a decimal string. `null` when no line items exist. |
| `totalVat` | string \| null | Sum of all line item `vatCharged` values as a decimal string. `null` when no line items exist. |
| `extractionStatus` | string \| null | Always `"extracted"` in a successful response |
| `invoiceValid` | boolean \| null | `true` = passed validation; `false` = validation problem detected; `null` = not yet assessed |
| `invalidReason` | string \| null | Reason for the validation failure (e.g. `"missing_vat_number"`, `"not_vat_registered"`) when `invoiceValid` is `false` |
| `analyzed` | boolean | Whether AI analysis has run |

#### `data.lineItems` — per-item array

Each item matches the `list_line_items` per-item shape exactly — same fields, same `remedy`/rate additions — so agents can use the same parsing logic for both tools.

| Field | Type | Description |
|---|---|---|
| `lineItemId` | UUID | Line item identifier — pass to `route_line_item` or `answer_vat_complex_question` |
| `description` | string \| null | Invoice line text |
| `category` | string \| null | Taxonomy identifier name |
| `supplierName` | string \| null | Supplier name (document-level; same for all items on this invoice) |
| `invoiceRef` | string \| null | Invoice reference |
| `invoiceDate` | string \| null | Invoice date |
| `netAmount` | string \| null | Net amount as decimal string |
| `vatCharged` | string \| null | VAT charged as decimal string |
| `claimRoute` | string \| null | VAT routing outcome — see `list_line_items` for full value list |
| `reclaimAmount` | string \| null | Reclaimable or correctable amount |
| `claimable` | boolean \| null | Whether this item is claimable |
| `reviewStatus` | string | `"pending"` \| `"approved"` \| `"no_action"` \| `"rejected"` |
| `vatComplexType` | string \| null | Complex-VAT type tag |
| `crossItemContextRequired` | boolean | `true` for ESM/supply-and-install items |
| `correctionType` | `"scaffold_split"` \| absent | Present when the line must be split before routing |
| `provisional` | `true` \| absent | Present when `reviewStatus` is `"pending"` — outcome is unconfirmed |
| `remedy` | string | Agent-facing action: `"hmrc_claim"`, `"supplier_correction"`, `"split_required"`, or `"none"`. Always present. |
| `expectedVatRate` | integer \| null | VAT rate (%) HMRC expects: `0`, `5`, `20`, or `null` |
| `actualVatRate` | integer \| null | Effective VAT rate (%) actually charged: `0`, `5`, `20`, or `null`. **Check `correctionType` first** — when `scaffold_split` is present this is a blended rate, not a reliable correction signal. |

### Error responses

| `error` code | Meaning |
|---|---|
| `NOT_FOUND` | `documentId` does not exist or does not belong to `projectId` |
| `EXTRACTION_IN_PROGRESS` | Extraction is not yet complete — poll `list_invoices` until `extractionStatus` is `"extracted"` before calling `get_invoice` |
| `EXTRACTION_FAILED` | Extraction failed — re-upload the file via `submit_invoice_data` |

### Typical workflow

```
submit_invoice_data → [receive documentId]
  ↓
list_invoices (poll until extractionStatus = "extracted")
  ↓
get_invoice({ projectId, documentId })
  ↓ for each pending item:
route_line_item / answer_vat_complex_question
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
| `claimRoute` | string \| null | Filter by claim route. `null` = no filter (returns all routes). Valid values: `hmrc_refund`, `full_hmrc_refund`, `zero_at_source`, `reduced_at_source`, `input_tax`, `supplier_correction`, `undercharged_vat`, `esm_zero_rate`, `not_reclaimable`, `input_tax_blocked`, `split_required`, `reverse_charge_cis`, `outside_scope`, `pending`, `pending_complex_answer`. Unrecognised values return a validation error. Accepts the full stored vocabulary. This is a superset of the values `check_line_item.outcome.claimRoute` can return, because stored items may also carry routes assigned by the scope/work-package pipeline. |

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
| `reviewStatus` | string | `"pending"`, `"approved"`, `"rejected"`, or `"no_action"`. `rejected` is set by a reviewer and is only present on stored items returned by this tool — it is never returned by `check_line_item`. |
| `vatComplexType` | string \| null | Set when the item requires a follow-up question (e.g. `"esm_install"`, `"scaffolding"`) |
| `crossItemContextRequired` | boolean | `true` for ESM and supply-and-install items — answering affects sibling items on the same invoice; call `reclassify_companion_items` with `documentId` after answering |
| `correctionType` | `"scaffold_split"` \| absent | Present when the line mixes scaffolding hire (20%) with erection (potentially zero-rated on 431NB) and cannot be corrected as a single charge. `reclaimAmount` is always `"0"` when present — **do not treat this as a confirmed correction**. The supplier must re-issue two separate lines before routing can proceed. Absent when no split is required. |
| `provisional` | `true` \| absent | Present and `true` when `reviewStatus` is `"pending"` — the routing outcome is an unconfirmed estimate. **Do not treat `reclaimAmount` or `claimRoute` as confirmed monetary values.** Use the VATBuild web app to approve pending items first. Absent when the outcome is confirmed (`"approved"` or `"no_action"`). |
| `remedy` | string | Agent-facing action: `"hmrc_claim"`, `"supplier_correction"`, `"split_required"`, or `"none"`. Always present. Same semantics as `check_line_item.remedy`. |
| `expectedVatRate` | integer \| null | VAT rate (%) HMRC expects for this item: `0`, `5`, `20`, or `null`. |
| `actualVatRate` | integer \| null | Effective VAT rate (%) actually charged: `0`, `5`, `20`, or `null`. **Check `correctionType` first** — when `scaffold_split` is present this is a blended rate, not a reliable correction signal. |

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
| `split_required` | Mixed supply — supplier must re-issue as separate lines. **Do not propose or calculate a split allocation.** Only the supplier can provide correctly separated lines. Instruct the claimant to request an amended or supplementary invoice from the supplier. |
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
| `item.lineText` | string | Human-readable description of the invoice line item exactly as it appears on the invoice. |
| `item.netAmount` | string (decimal) | Net amount (ex-VAT) as a decimal string, e.g. `"1000.00"`. Use `"0"` if unknown. |
| `item.vatCharged` | string (decimal) | VAT charged as a decimal string, e.g. `"200.00"`. Use `"0"` if no VAT was charged. |
| `item.supplyType` | string \| null | How the item is supplied — determines which VAT rules apply. Pass `null` if unknown. Valid values: `"materials"` (goods only, no installation), `"labour"` (labour-only service), `"subcontractor"` (subcontracted works billed as a combined package), `"supply_and_install"` (goods supplied and fitted by the same contractor), `"installation_service"` (installation of a specific product type, e.g. ESM product installation), `"professional_services"` (design, surveying, project management, or similar professional fees). See **supplyType values** under `check_line_item` for full details. |
| `item.identifierName` | string \| null | VATBuild taxonomy identifier name for matrix-rate lookup. Must be an exact string match (e.g. `"Electrical systems"`, `"Scaffolding erection"`). Pass `null` if unsure — do not guess. |
| `item.vatComplexTypeHint` | string \| null | Set only when the item is a special complex-VAT category requiring a confirmation question. Pass `null` for ordinary line items. Valid values: `"esm_install"`, `"supply_and_install"`, `"disability_adaptation"`, `"vague_description"`, `"fitted_furniture"`, `"soft_landscaping"`, `"hard_landscaping"`, `"garage_outbuilding"`, `"av_installation"`, `"utility_split"`, `"engineer_inspection"`, `"specialist_site_visit"`, `"internal_decoration"`, `"plant_hire"`, `"carpet_flooring"` (block), `"loft_ladder"` (confirm — ladder/insulation disambiguation). See **vatComplexTypeHint values** under `check_line_item` for full per-value descriptions. |
| `item.esmStatus` | string \| null | Whether this item is an ESM product. Pass `null` for non-ESM items (default). Valid values: `null` (not an ESM product), `"qualifying_esm"` (qualifying ESM product supplied and installed by the same contractor — was `"supply_and_install"` in v2), `"ancillary_to_esm"` (ancillary item on the same invoice as a qualifying ESM installation). **Breaking change from v2:** `"none"` and `"supply_and_install"` are no longer valid — sending old values is treated as `null`, causing ESM items to be misclassified. See **esmStatus values** under `check_line_item` for full details. |
| `item.relation` | string \| null | AI-assigned relation label. Only `"Likely not claimable"` has a routing effect (soft-excludes the item). All other values are informational. Pass `null` if none. |
| `item.confirmedAnswer` | boolean \| string \| null | Set only after a previous `route_line_item` call returned `pending_complex_answer` for this item. Pass `null` on the first call. Valid values: `true` (answered "yes"), `false` (answered "no"), `"supply_only"` (supply-only, three-way question), `"construction"` (construction service, three-way question). For vague-description string answers see **confirmedAnswer values by vatComplexType** under `answer_vat_complex_question`. |
| `item.esmInvoiceCtx` | boolean | Invoice-level context flag: set to `true` when this invoice contains at least one qualifying ESM installation line (`esmStatus="qualifying_esm"`). Affects classification of ancillary companion lines. Pass `false` when unknown or absent. |
| `item.saiInvoiceCtx` | boolean | Invoice-level context flag: set to `true` when this invoice contains at least one non-ESM supply-and-install line on a `431nb` or `431c` project. Affects classification of companion lines. Pass `false` when unknown or absent. |

### Outputs

Response envelope: `{ ok: true, warnings?: [...], data: { outcome, reclaimAmount, firedRuleId, rule } }`

Only `ok` and `warnings` are top-level. Everything else lives under `data`. Read
`response.data.outcome.claimRoute` — there is no `response.claimRoute` and no `data.claimRoute`.

| Field | Type | Description |
|---|---|---|
| `data.outcome` | object | Full `VatOutcome` object — see `check_line_item` → Outputs for every sub-field |
| `data.outcome.claimRoute` | string | Persisted VAT routing outcome (e.g. `"zero_at_source"`, `"supplier_correction"`, `"hmrc_refund"`, `"pending_complex_answer"`) |
| `data.outcome.reviewStatus` | string | Review status persisted for the line item: `"pending"`, `"approved"`, or `"no_action"` |
| `data.outcome.claimantReclaimBasis` | string \| null | Rate (%) on which the claimant reclaims (e.g. `"20"`, `"5"`) |
| `data.outcome.supplierInvoiceRate` | string \| null | Rate (%) the supplier should have charged (e.g. `"0"`, `"5"`) |
| `data.outcome.noActionNote` | string \| null | Same semantics as `check_line_item` → `outcome.noActionNote` |
| `data.outcome.firedRuleId` | string | Opaque masked rule token — convenience copy of `data.firedRuleId` |
| `data.reclaimAmount` | string | Persisted reclaimable/correctable amount as a decimal string (GBP) |
| `data.firedRuleId` | string | Opaque stable identifier of the rule that produced this outcome |
| `data.rule` | object | `{ label, noticeRef, explanation }` for the fired rule. Always present |
| `warnings` | array \| absent | **Top-level, not under `data`.** Non-fatal warnings when the request contained stale input values (same shape as `check_line_item` warnings). Check every response and update your pipeline if non-empty — a warning here means a **persisted** misclassification. See **`warnings` — ESM_STATUS_V2_VALUE** under `check_line_item`. |

When `data.outcome.claimRoute` is `"pending_complex_answer"`, the line item is stored but cannot be included in HMRC claim totals until the complex-VAT question is resolved. Call `answer_vat_complex_question` next.

---

## `answer_vat_complex_question` *(requires auth, write access)*

Submits a user or agent answer to a complex-VAT confirmation prompt. Resolves the `pending_complex_answer` claimRoute on a stored line item and persists the final VAT routing decision. If the answer also affects other line items on the same invoice, `data.crossItemContextRequired` is `true` — call `reclassify_companion_items` next.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | Target project |
| `lineItemId` | UUID | Line item with `claimRoute: "pending_complex_answer"` |
| `confirmedAnswer` | see table below | Answer to the VAT question — value depends on the item's `vatComplexType` |
| `answerSource` | `"claimant_attestation"` \| `"ai_evidence"` | *(optional)* Provenance of the answer. `"claimant_attestation"` (default): the claimant or their representative directly confirmed this answer. `"ai_evidence"`: the agent determined the answer from external documentary evidence (a specification, site survey, planning condition, or product data sheet) without a direct claimant statement. Omitting this field defaults to `"claimant_attestation"`. The value is echoed back in the response and persisted to the line item for audit purposes. |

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

**`fitted_furniture`** — type-selector question. The API returns `allowedAnswers: ["kitchen", "wardrobe", "cupboard", "bathroom", "other"]`. Submit the value that best describes the supply. Each non-terminal answer triggers a sub-question (the response will have `claimRoute: "pending_complex_answer"` again with a new `question.id`) — read `question.id` on each response to know which sub-question to answer next.

| `confirmedAnswer` | Meaning | Next step |
|---|---|---|
| `"kitchen"` | Bespoke fitted kitchen units, cabinetry, worktops, or kitchen storage | Sub-question: `fitted_furniture_kitchen` (same-contractor supply-and-fit?) |
| `"wardrobe"` | Built-in or fitted wardrobes, sliding wardrobe doors, walk-in wardrobe systems, bedroom fitted storage | Sub-question: `fitted_furniture_wardrobe` (meets all four HMRC basic-wardrobe criteria?) |
| `"cupboard"` | Airing cupboard, under-stair cupboard, utility room cupboard, or any building-fabric cupboard | Sub-question: `fitted_furniture_cupboard` (formed from building fabric?) |
| `"bathroom"` | Vanity units, basin support units, WC-enclosure units, mirror cabinets, bathroom storage | Sub-question: `fitted_furniture_bathroom` (see below) |
| `"other"` | Home office cabinetry, fitted study shelving, media units, laundry room cabinetry — not in any category above | `not_reclaimable` immediately (no sub-question) |

> **Agent guidance:** You may infer this answer from the invoice description when it is clear-cut — kitchen references → `"kitchen"`, wardrobe/fitted bedroom storage → `"wardrobe"`, airing/under-stair/utility cupboard → `"cupboard"`, bathroom units → `"bathroom"`, anything else fitted → `"other"`. Read `agentInstruction` on the response for per-question guidance. Ask the claimant to confirm only when the description is genuinely ambiguous.

**`fitted_furniture_wardrobe`** — sub-question reached after `"wardrobe"`. Tests all four HMRC Notice 708 §13.5 basic fitted wardrobe criteria: (1) wall-to-wall span, (2) room walls visible inside (no back panel), (3) only a hanging rail or shelf (no drawers, carcass panels, or internal divisions), (4) standalone (not part of a bedroom system).

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `"wardrobe_qualifying"` | All four criteria clearly met | Project rate applies (0% on 431NB, 5% on 431C) |
| `"wardrobe_not_qualifying"` | One or more criteria missing — e.g. carcass panels, drawer packs, shoe racks, mirrored panels, or described as a modular bedroom system | `not_reclaimable` |
| `"wardrobe_not_sure"` | Description is ambiguous — cannot determine from text alone whether all four criteria are met | Item remains `pending_complex_answer` for manual review |

**`fitted_furniture_kitchen`** — sub-question reached after `"kitchen"`. Tests whether the same contractor both supplied and permanently fitted the kitchen units.

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `"kitchen_fitted"` | Same contractor supplied and permanently fitted the units — true supply-and-install kitchen | Triggers `fitted_furniture_kitchen_appliances` sub-question (see below) |
| `"kitchen_not_fitted"` | Units supplied only, or fitted by a different contractor; not a qualifying supply-and-install kitchen | `not_reclaimable` |
| `"kitchen_not_sure"` | Description does not clearly confirm same-contractor supply-and-fit | Item remains `pending_complex_answer` for manual review |

> **Agent guidance:** Answer `"kitchen_fitted"` for descriptions like `"bespoke fitted kitchen — supply and install"` or `"kitchen units and worktops fitted by same contractor"`. Answer `"kitchen_not_fitted"` for `"kitchen units supply only"` or `"cabinets delivered — fitting by others"`. Note: `"kitchen_fitted"` always triggers a further appliances sub-question.

**`fitted_furniture_kitchen_appliances`** — sub-question reached after `"kitchen_fitted"`. Tests whether the kitchen invoice includes built-in appliances, which must be on a separate invoice line before the kitchen portion can be claimed under HMRC Notice 708 §13.9.

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `"kitchen_no_appliances"` | Invoice covers units, worktops, and installation only — no ovens, hobs, fridges, dishwashers, or similar | Project rate applies (0% on 431NB, 5% on 431C) |
| `"kitchen_has_appliances"` | Invoice includes one or more built-in electrical or gas appliances alongside the kitchen units | `split_required` — appliance line must be separated on a distinct invoice before either portion can be assessed |
| `"kitchen_appliances_not_sure"` | Cannot determine from the description whether appliances are included | Item remains `pending_complex_answer` — ask the claimant or request a clearer invoice |

**`fitted_furniture_cupboard`** — sub-question reached after `"cupboard"`. Tests whether the cupboard is structurally formed from the building fabric rather than a furniture-type unit placed against a wall.

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `"cupboard_qualifying"` | Structurally integrated with the building fabric — e.g. airing cupboard around a hot-water cylinder, under-stair cupboard enclosed by the staircase structure, utility room cupboard using the wall and floor as its sides | Project rate applies |
| `"cupboard_not_qualifying"` | Free-standing or furniture-type unit simply placed against a wall — not formed from the building fabric | `not_reclaimable` |
| `"cupboard_not_sure"` | Description does not clearly indicate whether the cupboard is formed from the building fabric | Item remains `pending_complex_answer` for manual review |

**`soft_landscaping` / `hard_landscaping`** — determines whether landscaping qualifies:

> **Topsoil, grass seeding and plain turfing** within the site curtilage qualify as closely connected construction works under Notice 708 s3.3.4 and s3.3.6 — no planning condition is required. Do not send `vatComplexTypeHint: "soft_landscaping"` for these; omit the hint and the classifier will route them directly.

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `true` | Required by a planning condition | Qualifies at project rate |
| `"construction"` | Integral to construction (e.g. boundary wall, essential access path) | Qualifies at project rate |
| `false` | General or decorative landscaping (ornamental planting, shrubs, trees without planning condition) | `not_reclaimable` |

**`fitted_furniture_bathroom`** — sub-question for bathroom units, reached after answering `"bathroom"` to the `fitted_furniture` type-selector. Determines whether the bathroom unit qualifies as an incorporated building material:

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `"bathroom_qualifying"` | Simple basin support unit — primary purpose is to support or enclose a plumbed basin, with only a small cupboard or shelf beneath. No significant storage function. | Project rate applies |
| `"bathroom_wc_qualifying"` | Back-to-wall WC unit — supports or encloses a back-to-wall toilet, concealing the cistern and pipework within the building fabric. Part of the sanitary installation, not a storage item. | Project rate applies |
| `"bathroom_not_qualifying"` | Larger vanity unit, mirror cabinet, or bathroom storage unit where the primary purpose is storage rather than supporting a plumbed fixture. | `not_reclaimable` |
| `"bathroom_not_sure"` | Description is ambiguous — cannot determine from the text alone which category applies. | Item remains `pending_complex_answer` |

> **Agent guidance:** You may infer this answer from the invoice description when it is clear-cut. Answer `"bathroom_qualifying"` for basin support units with a small cupboard beneath. Answer `"bathroom_wc_qualifying"` for back-to-wall WC enclosures or cistern housing units. Answer `"bathroom_not_qualifying"` for mirror cabinets, bathroom wall cabinets, or storage-primary units. Use `"bathroom_not_sure"` only when the description is genuinely ambiguous.

**`av_installation`** — determines whether AV works qualify as a construction service. The API returns `allowedAnswers: ["first_fix_infrastructure", "av_equipment", "mixed_line"]`.

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `"first_fix_infrastructure"` | First-fix AV cabling, conduit, back-boxes, speaker cable runs, HDMI trunking, or structured AV wiring embedded in the building fabric before plastering (Notice 708 §13.8) | Project rate applies |
| `"av_equipment"` | AV or electronic equipment supplied or installed — speakers, amplifiers, AV receivers, screens, projectors, CCTV cameras, or any named electronic device regardless of whether labour is included (Notice 708 §13.9) | `not_reclaimable` |
| `"mixed_line"` | Single invoice line covers both qualifying AV infrastructure AND excluded AV equipment | `split_required` — must be re-invoiced as two separate lines before either portion can be assessed |

> **Agent guidance:** You may infer this from the invoice. Lines referencing only conduit, back-boxes, cable runs, or structured AV wiring → `"first_fix_infrastructure"`. Lines referencing speakers, amplifiers, receivers, screens, projectors, CCTV cameras, or named AV products (Sonos, Sky Q, Apple TV, etc.) → `"av_equipment"`. Lines that clearly describe both types on one charge → `"mixed_line"`. Ask the claimant to confirm only when genuinely ambiguous.

**`merchant_vs_contractor`** — determines whether structural or building materials were purchased from a merchant (goods only) or supplied and installed by the same contractor. The API returns `allowedAnswers: ["materials_only", "contractor_installed", "not_sure"]`.

| `confirmedAnswer` | Meaning | Typical outcome |
|---|---|---|
| `"materials_only"` | The supplier is a builders' merchant or retailer who delivered goods only; no installation by the same party (e.g. 'roof trusses from ABC Timber Merchants', 'concrete blocks delivery') | Materials reclaimable via HMRC 431NB/431C at 20%; `hmrc_refund` for self-builders, `input_tax` for developers |
| `"contractor_installed"` | The same contractor both supplied the goods AND installed them as a single service (e.g. 'roof trusses — supply and erect', 'steelwork supply and fix') | Qualifies as a construction service at project rate — 0% new build / 5% conversion; `supplier_correction` if overcharged |
| `"not_sure"` | Cannot determine from the invoice or project correspondence whether the same party installed the goods | Item remains `pending_complex_answer` for manual review |

> **Agent guidance:** You may infer this answer from the invoice description when it is clear-cut. Invoices from named builders' merchants or material suppliers with no installation language → `"materials_only"`. Invoices with 'supply and erect', 'supply and fix', 'supply and install', or combined service language → `"contractor_installed"`. Use `"not_sure"` only when the invoice text genuinely does not reveal whether installation was included.

**All other `confirm` types** (`esm_install`, `supply_and_install`, `garage_outbuilding`, `utility_split`, `engineer_inspection`, `specialist_site_visit`, `internal_decoration`, `plant_hire`):

| `confirmedAnswer` | Meaning |
|---|---|
| `true` | Confirmed as qualifying — apply project-rate VAT rules |
| `false` | Not qualifying — routed to `not_reclaimable` or standard rate |

### Outputs

Response envelope: `{ ok: true, data: { outcome, reclaimAmount, firedRuleId, rule, crossItemContextRequired } }`

Read `response.data.outcome.claimRoute`. `firedRuleId` and `rule` are **always `null`** for this
tool — the answer path does not report a fired rule. Use `check_line_item` if you need the rule text.

| Field | Type | Description |
|---|---|---|
| `data.outcome.claimRoute` | string \| null | Final routing decision (e.g. `"supplier_correction"`, `"not_reclaimable"`, `"zero_at_source"`) |
| `data.outcome.reviewStatus` | string \| null | Review status persisted for the item: `"pending"`, `"approved"`, or `"no_action"` |
| `data.outcome.claimantReclaimBasis` | string \| null | Rate (%) on which the claimant reclaims |
| `data.outcome.supplierInvoiceRate` | string \| null | Rate (%) the supplier should have charged |
| `data.outcome.noActionNote` | string \| null | Explanatory note. Unlike `check_line_item`, this may be non-`null` on a resolved outcome — e.g. `"User identified as: … (original description was vague)"` after a `vague_description` answer |
| `data.reclaimAmount` | string | Updated reclaimable amount as a decimal string (GBP) |
| `data.firedRuleId` | `null` | Always `null` for this tool |
| `data.rule` | `null` | Always `null` for this tool |
| `data.crossItemContextRequired` | boolean | `true` when the answer affects other items on the same invoice; call `reclassify_companion_items` with the item's `documentId` next |

---

## Complex-VAT question agent workflow

When `claimRoute` is `pending_complex_answer`, the item cannot be classified until a
follow-up question is answered. How you obtain the question type depends on the tool:

**From `check_line_item`** (stateless — response has no `vatComplexType` field):
1. Read `data.outcome.claimRoute === "pending_complex_answer"`
2. Read `data.rule.label` and `data.rule.explanation` — these describe the question to ask
3. Ask the user, then re-call `check_line_item` with `item.vatComplexTypeHint` and
   `item.confirmedAnswer` set (no persistence), **or** call
   `answer_vat_complex_question` for a stored project line item

**From `list_line_items`** (stored items carry the type):
1. Read `vatComplexType` on the item (e.g. `"vague_description"`)
2. Ask the user the matching question (see answer tables above)
3. Call `answer_vat_complex_question` with the answer
4. If `crossItemContextRequired: true` → call `reclassify_companion_items` with `documentId`
5. Read the final `claimRoute` and `reclaimAmount` from the response

**Example — resolving a vague line item (via `check_line_item`):**

```json
// Step 1 — initial check_line_item returns pending
{
  "ok": true,
  "data": {
    "outcome": { "claimRoute": "pending_complex_answer", "reviewStatus": "pending", "noActionNote": "Complex VAT type 'vague_description' awaiting user confirmation" },
    "rule": { "label": "Vague line description", "explanation": "The line text does not clearly identify the type of supply. Confirm whether this is a construction service, materials, or a professional fee." }
  }
}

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
// → data.outcome.claimRoute: "hmrc_refund", data.reclaimAmount: "480.00"
```

**Example — resolving a disability adaptation item (via `check_line_item`):**

```json
// Step 1 — initial check_line_item returns pending (VAT was charged on a stairlift)
{
  "ok": true,
  "data": {
    "outcome": { "claimRoute": "pending_complex_answer", "reviewStatus": "pending", "noActionNote": "Potential overcharge: confirm whether supply is for a disabled/eligible person (VATA 1994 s59/60 — zero-rated if yes)" },
    "rule": { "label": "Disability adaptation", "explanation": "Confirm whether this supply is for a disabled or chronically sick person under VATA 1994 s59/60." }
  }
}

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
// → data.outcome.claimRoute: "supplier_correction", data.reclaimAmount: "500.00"
//   (supplier charged VAT on a zero-rated supply — corrected invoice needed)
```

---

## `assess_project_eligibility` *(requires auth)*

Run a lightweight HMRC VAT eligibility check on a VATBuild project **before uploading invoices**. Use this after `set_up_project` to confirm whether the chosen VAT scheme and building details genuinely qualify under HMRC Notice 708, before the user spends time uploading invoices to an ineligible project.

This is a **read-only** check — it does not confirm the project profile or start the AI wizard assessment. Profile confirmation still happens in the VATBuild web app.

> **Multi-regime builds:** If a build spans more than one VAT scheme — for example a barn conversion (431C) alongside a new annexe (431NB) — each project must be assessed independently. Eligibility criteria differ between schemes: a 431C conversion requires a previously non-residential building, while a 431NB new build requires a genuinely new dwelling. Call `assess_project_eligibility` once per project; a passing result on one project does not cover any other project.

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

Response envelope: `{ ok: true, data: { updated, skipped, items: [...] } }`

| Field | Type | Description |
|---|---|---|
| `data.updated` | number | Count of line items successfully re-routed and persisted |
| `data.skipped` | number | Count of items skipped — no applicable patch, or a persist error on that single item. Skipped items do **not** fail the call, so always compare `updated + skipped` against the item count you expected |
| `data.items` | array | One entry per updated item: `{ lineItemId, outcome: { claimRoute, reviewStatus, claimantReclaimBasis, supplierInvoiceRate, noActionNote }, reclaimAmount }` |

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

**Recommended next step:** once the user has clicked their confirmation link (activating the account), call `authenticate_account` with the same email address. This begins the device-code flow: `authenticate_account` returns a `user_code` and `request_id`; polling `poll_authentication` with that `request_id` delivers a `key_retrieval_url` once the user approves. The user opens that URL in their browser to retrieve their API key. Report generation and email-to-accountant actions require email verification, which the confirmation-link click satisfies.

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

1. Call `authenticate_account` → response includes `user_code`, `request_id`, and `poll_hint`.
2. Show the `user_code` to the user and ask them to check their email and click "Approve API access". On the approval page they will see the same code — they should only approve if it matches.
3. Poll `poll_authentication({ request_id })` every 3–5 seconds.
4. Once the user approves, poll returns `{ status: "ready", key_retrieval_url }`.
5. Give the user `key_retrieval_url` and ask them to open it in their browser — the page shows their API key and a ready-to-paste config snippet. **Do NOT display the key in the chat transcript.**

The `request_id` expires in 15 minutes. If it expires before the user clicks, call `authenticate_account` again to issue a fresh magic link and `request_id`.

### Inputs

| Field | Type | Description |
|---|---|---|
| `email` | string | Email address of the existing account (normalized to lowercase) |

### Outputs

On success (both registered and unregistered addresses — the response shape is always identical to prevent account enumeration):

```json
{
  "status": "magic_link_sent",
  "message": "An approval email has been sent to the user's inbox. Show them the user_code below and ask them to check their email. On the approval page they will see the same code — they should only approve if it matches what you displayed.",
  "user_code": "BCDF-GHJK",
  "request_id": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "poll_hint": "Call poll_authentication({ request_id }) every 3–5 seconds. Once the user clicks 'Approve API access', it will return { status: 'ready', key_retrieval_url }. Give the user key_retrieval_url and ask them to open it in their browser — the page shows their API key and the ready-to-paste config snippet. Do NOT display the key in this chat. If they click 'Deny', it returns { status: 'denied' }. The request_id expires in 15 minutes.",
  "request_expires_at": "2026-07-25T14:30:00.000Z"
}
```

Both paths (registered and unregistered address) always emit all five fields — `status`, `message`, `user_code`, `request_id`, and `request_expires_at`. For an unregistered address no email is sent and the phantom `request_id` will never resolve (polling returns `"expired"`), but the response is structurally identical to prevent callers from enumerating which addresses are registered.

If no email arrives, the address is not associated with a VATBuild account — call `create_account` to register.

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
| `{ status: "ready", key_retrieval_url, message }` | User clicked "Approve"; a one-time retrieval URL is returned **once** | Give the user `key_retrieval_url` and ask them to open it in their browser — the page shows their API key and the ready-to-paste config snippet. **Do NOT display the key in this chat.** The link expires after one use or 10 minutes. Once the user has pasted the key into their client config and fully restarted the client, call `check_account_status` to confirm the account is active. |
| `{ status: "denied" }` | User clicked "Deny" on the consent page | Inform the user the request was declined. Call `authenticate_account` again to start a fresh flow if the user changes their mind. |
| `{ status: "expired" }` | `request_id` is unknown, older than 15 minutes, or already consumed | Call `authenticate_account` again to issue a fresh link and `request_id` |

**Single-use:** Once `"ready"` is returned, the `request_id` is consumed. Subsequent polls for the same `request_id` return `"expired"`.

**Security:** The API key is never returned in the tool response — it is only shown on the browser page `key_retrieval_url` points to. This keeps the key out of LLM conversation transcripts and third-party chat logs.

---

## `check_account_status` *(requires auth)*

Return account status for the authenticated user. Use this after `create_account` / `authenticate_account` to confirm the key works before calling other tools. Also use it as the **required post-reconnect verification step** when switching accounts: after the user has fully quit and relaunched their MCP client with a new `api_key`, call this tool to confirm the expected account is now active. If it still returns the old account, the client was not fully quit — ask the user to quit completely and relaunch again.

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

## Centralised error retryability table

A consolidated reference for all error codes across every tool, with retryability guidance. HTTP-level errors (429, 503) are included alongside structured tool errors.

| Code / condition | Tool(s) | Retryable? | Action |
|---|---|---|---|
| **HTTP 429** — endpoint rate limit | All tools | ✅ Yes | Wait for `Retry-After` header value (seconds), then retry |
| **HTTP 503** — server cold start | All tools | ✅ Yes | Retry after 5 seconds |
| `daily_limit_reached` | `check_line_item` | ✅ Yes (after window) | Retry after `retryAfterSecs`; or upgrade plan to remove cap |
| `rate_limited` | `create_account`, `authenticate_account`, `check_account_status` | ✅ Yes | Retry after `retryAfterSeconds` |
| `RATE_LIMITED` | `submit_invoice_data`, write tools | ✅ Yes | Retry after `retryAfterSeconds` |
| `AI_UNAVAILABLE` | `assess_project_eligibility` | ✅ Yes | Retry after 10–30 seconds |
| `ASSESSMENT_FAILED` | `assess_project_eligibility` | ✅ Yes | Retry once; if still failing contact support |
| `QUEUE_ERROR` | `submit_invoice_data` | ✅ Yes | Invoice is saved; VATBuild reconciles automatically, but you may retry the upload |
| `email_delivery_failed` | `authenticate_account` | ✅ Yes | Retry after a few seconds |
| `EXTRACTION_IN_PROGRESS` | `get_invoice` | ✅ Yes | Poll `list_invoices` until `extractionStatus` is `"complete"` |
| `internal_error` | `create_account` | ✅ Yes (once) | Retry once; if still failing contact support |
| `PROFILE_NOT_CONFIRMED` | `submit_invoice_data`, `route_line_item` | 🔄 After user action | User must complete the AI wizard in the VATBuild web app and confirm their project profile first |
| `STALE_QUESTION_VERSION` | `answer_vat_complex_question` | 🔄 After refresh | The question has been superseded; call `list_line_items` to fetch the current `vatComplexType` and re-surface the question to the user |
| `registration_required` | All gated tools | 🔄 After auth | User must authenticate; see [Authentication](#authentication) |
| `INSUFFICIENT_SCOPE` | `route_line_item`, `answer_vat_complex_question`, `reclassify_companion_items`, `submit_invoice_data` | 🔄 After key update | API key is missing a required scope — user must update key scopes in **Account → API Keys** |
| `NOT_FOUND` | `get_invoice`, `generate_report`, `assess_project_eligibility`, `submit_invoice_data`, `route_line_item` | ❌ No | Wrong `projectId` or `documentId` — verify IDs via `list_projects` / `list_invoices` |
| `EXTRACTION_FAILED` | `get_invoice` | ❌ No (re-upload) | Re-upload the file via `submit_invoice_data` |
| `INVALID_MIME_TYPE` | `submit_invoice_data` | ❌ No | Fix `imageMimeType` — must be `image/jpeg`, `image/png`, `image/webp`, or `application/pdf` |
| `INVALID_IMAGE_DATA` | `submit_invoice_data` | ❌ No | Fix `imageData` — must be raw base64 with no `data:...;base64,` prefix |
| `IMAGE_TOO_LARGE` | `submit_invoice_data` | ❌ No | Compress or split the file; decoded size must be ≤ 10 MB |
| `INVALID_IMAGE_CONTENT` | `submit_invoice_data` | ❌ No | File magic bytes don't match declared MIME type — send the correct file |
| `ACCESS_DENIED` | `submit_invoice_data` | ❌ No | Authenticated user does not own the project |
| `ROUTE_NOT_SUPPORTED` | `check_line_item`, `route_line_item` | ❌ No | `developer` and `contractor` routes are not yet active (Phase 1A) |
| `INVALID_ANSWER` | `answer_vat_complex_question` | ❌ No (fix value) | `confirmedAnswer` is not in the permitted set for this `vatComplexType`; the error body includes `allowedAnswers` listing the valid values |
| `invalid_claimant_route` | `set_up_project` | ❌ No | Unrecognised value; `allowedClaimantRoutes` is included in the response |
| `plan_limit_reached` | `set_up_project` | ❌ No | Free/Self-Build plan already has 1 project; user must upgrade |
| `account_not_ready` | `set_up_project` | ❌ No (contact support) | Organisation not yet initialised — contact support |
| `NO_ITEMS_CLASSIFIED` | `generate_report` | ❌ No | Upload invoices and route pending items first |
| `unauthenticated` | `check_account_status` | ❌ No | Add `Authorization: Bearer vb_live_...` header |
| `email_not_configured` | `authenticate_account` | ❌ No (contact support) | Email service unavailable |
| `validation_error` | Various | ❌ No | Fix the invalid field value indicated in the error body |

> **`INVALID_ANSWER` with permitted values:** When `answer_vat_complex_question` returns this error, the response body contains `allowedAnswers: [...]` — an array of the valid `confirmedAnswer` strings for the item's `vatComplexType`. Re-present the question to the user using those exact values. Example: for `av_installation`, `allowedAnswers` will be `["first_fix_infrastructure", "av_equipment", "mixed_line"]`.

---

## Worked examples

### Example 1 — 431C two-step financial result

A qualifying barn conversion under `self_build_431c`. The contractor charged 20% on a labour-only service that should have been 5%.

**Step 1 — classify the line:**

```json
// check_line_item request
{
  "context": { "claimantRoute": "self_build_431c", "projectType": "conversion", "newDwelling": "yes", "buildingType": "barn conversion" },
  "item": { "lineText": "Structural steelwork and carpentry", "netAmount": "8000.00", "vatCharged": "1600.00", "supplyType": "labour", "identifierName": null, "vatComplexTypeHint": null, "esmStatus": null, "relation": null, "confirmedAnswer": null, "esmInvoiceCtx": false, "saiInvoiceCtx": false }
}

// Response
{
  "ok": true,
  "data": {
    "outcome": {
      "claimRoute": "supplier_correction",
      "reviewStatus": "pending",
      "claimantReclaimBasis": "5",
      "supplierInvoiceRate": "5"
    },
    "reclaimAmount": "1200.00",
    "remedy": "supplier_correction",
    "expectedVatRate": 5,
    "actualVatRate": 20,
    "rule": {
      "label": "431C labour — overcharged",
      "noticeRef": "Notice 708 s7",
      "explanation": "Construction services on a qualifying 431C conversion should be charged at 5%. The supplier charged 20%. The claimant should request a corrected invoice charging 5% (£400 VAT instead of £1,600). The net reclaim is the overcharge difference: £1,200."
    }
  }
}
```

**Interpretation for the user:**
- `claimRoute: "supplier_correction"` — the contractor charged the wrong rate
- `reclaimAmount: "1200.00"` — the overcharge to recover (difference between 20% charged and 5% owed)
- `expectedVatRate: 5, actualVatRate: 20` — 5% should have been charged; 20% was charged
- Next step: contact the contractor to request a corrected invoice at 5% (£400 VAT, not £1,600). Once a corrected invoice is received, the VAT overcharge falls away.

---

### Example 2 — reduced_at_source informational outcome

A renovation of a long-empty dwelling under `self_build_reduced`. The contractor correctly charged 5% at source.

```json
// check_line_item request
{
  "context": { "claimantRoute": "self_build_reduced", "projectType": "renovation", "newDwelling": "no", "buildingType": "Victorian terrace" },
  "item": { "lineText": "Full rewire and consumer unit replacement", "netAmount": "5000.00", "vatCharged": "250.00", "supplyType": "labour", "identifierName": null, "vatComplexTypeHint": null, "esmStatus": null, "relation": null, "confirmedAnswer": null, "esmInvoiceCtx": false, "saiInvoiceCtx": false }
}

// Response
{
  "ok": true,
  "data": {
    "outcome": {
      "claimRoute": "reduced_at_source",
      "reviewStatus": "no_action",
      "noActionNote": "Contractor correctly charged 5% reduced rate at source (Notice 708 s8, long-empty dwelling). No VAT refund is available via HMRC for self_build_reduced projects — the benefit is the reduced rate itself.",
      "claimantReclaimBasis": null,
      "supplierInvoiceRate": "5"
    },
    "reclaimAmount": "0.00",
    "remedy": "none",
    "expectedVatRate": 5,
    "actualVatRate": 5
  }
}
```

**Interpretation for the user:**
- `claimRoute: "reduced_at_source"` — the supplier correctly charged 5% instead of 20%
- `reclaimAmount: "0.00"` — nothing further to reclaim from HMRC; the benefit was the 5% rate itself
- `remedy: "none"` — no action needed; this is a correctly rated invoice
- **Important:** `reduced_at_source` items do **not** appear in `generate_report`'s `hmrcClaim` total — they are informational only. Do not advise the user to submit these to HMRC for a refund.

---

### Example 3 — fitted kitchen multi-step flow

A kitchen supply-and-install line item on a `self_build_431nb` project. This requires up to three sub-questions.

```json
// Step 1 — initial route_line_item (or check_line_item)
{
  "projectId": "uuid",
  "lineItemId": "uuid",
  "item": { "lineText": "Bespoke kitchen — supply and install", "netAmount": "25000.00", "vatCharged": "5000.00", "supplyType": "supply_and_install", "vatComplexTypeHint": "fitted_furniture", ... }
}
// Response: claimRoute: "pending_complex_answer", vatComplexType: "fitted_furniture"
// question: "What best describes this fitted furniture?" allowedAnswers: ["kitchen","wardrobe","cupboard","bathroom","other"]

// Step 2 — user selects "kitchen"
answer_vat_complex_question({ projectId, lineItemId, confirmedAnswer: "kitchen" })
// Response: claimRoute: "pending_complex_answer", question.id: "fitted_furniture_kitchen"
// question: "Did the same contractor both supply and permanently fit the units?"
// allowedAnswers: ["kitchen_fitted","kitchen_not_fitted","kitchen_not_sure"]

// Step 3 — user confirms "Yes, same contractor supplied and fitted"
answer_vat_complex_question({ projectId, lineItemId, confirmedAnswer: "kitchen_fitted" })
// Response: claimRoute: "pending_complex_answer", question.id: "fitted_furniture_kitchen_appliances"
// question: "Does this invoice include built-in appliances on the same line?"
// allowedAnswers: ["appliances_included","appliances_excluded","appliances_not_sure"]

// Step 4 — user confirms "No separate appliances on this line"
answer_vat_complex_question({ projectId, lineItemId, confirmedAnswer: "appliances_excluded" })
// Final response:
{
  "data": {
    "outcome": { "claimRoute": "supplier_correction", "claimantReclaimBasis": "0", "supplierInvoiceRate": "0" },
    "reclaimAmount": "5000.00"
  }
}
```

**Interpretation:** The kitchen qualifies as a supply-and-install fitted kitchen under Notice 708 §13.5. On a `self_build_431nb` project services should be zero-rated. The supplier charged 20% — `reclaimAmount: "5000.00"` is the overcharge to recover via a corrected invoice.

> **Agent guidance for kitchen flows:** Always read `question.id` on each intermediate `pending_complex_answer` response to know which sub-question you are on. Do not pre-fill answers — surface each question to the user in turn.

---

### Example 4 — not_sure / pending result

An item the agent cannot confidently answer on the user's behalf (fitted wardrobe with ambiguous description).

```json
// Step 1 — line item is pending_complex_answer with vatComplexType: "fitted_furniture"
// Agent selects "wardrobe" based on the invoice description "Built-in wardrobe system — bedroom 2"

answer_vat_complex_question({ projectId, lineItemId, confirmedAnswer: "wardrobe" })
// Response: pending_complex_answer, question.id: "fitted_furniture_wardrobe"
// question: "Does this wardrobe meet all four HMRC basic wardrobe criteria?
//   (1) wall-to-wall, (2) no back panel, (3) hanging rail/shelf only, (4) standalone)"
// allowedAnswers: ["wardrobe_qualifying","wardrobe_not_qualifying","wardrobe_not_sure"]

// Agent cannot determine from "Built-in wardrobe system — bedroom 2" alone whether it's wall-to-wall
// or contains drawer packs / carcass panels — presents question to user

// User is uncertain: "I'm not sure — it was described as a 'bedroom system'"
answer_vat_complex_question({ projectId, lineItemId, confirmedAnswer: "wardrobe_not_sure" })

// Response:
{
  "data": {
    "outcome": {
      "claimRoute": "pending_complex_answer",
      "reviewStatus": "pending",
      "noActionNote": "Item marked for manual review — wardrobe criteria could not be confirmed from available information."
    },
    "reclaimAmount": "0.00"
  }
}
```

**Interpretation:**
- `claimRoute: "pending_complex_answer"` persists — the item is held for manual review in the VATBuild web app
- `reclaimAmount: "0.00"` — pending items contribute nothing to claim totals until resolved
- **Next step:** Direct the user to review this item in the web app (**vatbuild.com/projects/{projectId}**) where they can inspect the invoice image, check the wardrobe specification, and approve or reject it manually
- **Do not** guess `wardrobe_qualifying` or `wardrobe_not_qualifying` when the description is genuinely ambiguous — `wardrobe_not_sure` is the correct answer and preserves the ability for the user to correctly resolve it later

---

## `list_plan_items` *(requires auth)*

List confirmed plan items for a VATBuild project. Returns all items with status `"assessed"` or `"added"`, ordered by `sort_order`. Suggested items (`status: "suggested"`) are not included.

No internal library keys (`libraryUid`, `libraryRef`) are exposed — only agent-facing presentation fields are returned.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | UUID of the project whose confirmed plan items to list. |

### Outputs

On success:

```json
{
  "ok": true,
  "data": {
    "items": [
      {
        "itemId": "uuid",
        "name": "Structural steelwork",
        "categoryHeading": "Structure",
        "vatTreatment": "Zero-rated",
        "claimRoute": "zero_at_source",
        "vatComplex": false,
        "status": "assessed",
        "notes": null,
        "sortOrder": 0
      }
    ]
  }
}
```

| Field | Type | Description |
|---|---|---|
| `itemId` | UUID | Stable identifier for this plan item. Pass to `confirm_plan_item`, `update_plan_item`, or `remove_plan_item`. |
| `name` | string | Display name of the work item. |
| `categoryHeading` | string | Category grouping (e.g. `"Structure"`, `"Finishes"`, `"External works"`). |
| `vatTreatment` | string | Human-readable VAT treatment description (e.g. `"Zero-rated"`, `"20% standard-rate"`, `"Not reclaimable"`). |
| `claimRoute` | string | VAT claim route (e.g. `zero_at_source`, `hmrc_refund`, `not_reclaimable`). |
| `vatComplex` | boolean | `true` when this item involves a complex-VAT question that must be resolved before it can be classified. |
| `status` | string | `"assessed"` (confirmed from a suggestion) or `"added"` (added via the web app). |
| `notes` | string \| null | Free-text notes set by the user or agent. |
| `sortOrder` | integer | Sort position (lower = earlier in the list). |

Error codes: `NOT_FOUND`, `ACCESS_DENIED`.

---

## `suggest_plan_items` *(requires auth)*

Generate suggested plan items for a VATBuild project from a plain-English description. The assessment pipeline matches the description to library work-package items, computes a VAT assessment for each match, and persists the results as `project_plan_items` rows with `status: "suggested"`.

No internal library keys are exposed in any response field.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | UUID of the project to generate plan item suggestions for. |
| `description` | string (10–2000 chars) | Plain-English description of the project or body of work. Example: `"4-bed timber frame new build with underfloor heating, oak flooring, and a detached garage"`. Do not include internal library keys — plain English only. |
| `documentIds` | UUID[] (optional, max 10) | UUIDs of project set-up documents (planning notices, scope of works, drawings, etc.) to include as additional context. Either `description` or `documentIds` (or both) must be provided. |

### Outputs

On success:

```json
{
  "ok": true,
  "data": {
    "items": [
      {
        "itemId": "uuid",
        "name": "Structural steelwork",
        "categoryHeading": "Structure",
        "assessedVatTreatment": "Zero-rated under HMRC Notice 708 s3.2",
        "claimRoute": "zero_at_source",
        "likelihood": "high",
        "considerations": ["Applies only to qualifying construction services"],
        "caveats": [],
        "assessmentNotes": null,
        "status": "suggested"
      }
    ]
  }
}
```

| Field | Type | Description |
|---|---|---|
| `itemId` | UUID | Stable identifier. Pass to `confirm_plan_item` or `remove_plan_item`. |
| `name` | string | Display name of the suggested work item. |
| `categoryHeading` | string | Category grouping. |
| `assessedVatTreatment` | string | VAT treatment description including HMRC reference. |
| `claimRoute` | string | Assessed VAT claim route. |
| `likelihood` | `"high"` \| `"medium"` \| `"low"` | Confidence that this item applies to the described project. |
| `considerations` | string[] | Conditions or nuances the agent or user should be aware of. |
| `caveats` | string[] | Situations where the assessment may not apply. |
| `assessmentNotes` | string \| null | Additional context from the assessment pipeline. |
| `status` | `"suggested"` | Always `"suggested"` — not yet confirmed. |

Error codes: `NOT_FOUND`, `ACCESS_DENIED`, `PIPELINE_NOT_AVAILABLE`.

### Suggest → confirm loop

```
// Step 1 — describe the project scope
suggest_plan_items({ projectId, description: "4-bed new build with underfloor heating and oak flooring" })
// → returns list of suggested items, each with status "suggested"

// Step 2 — for each suggestion the user accepts:
confirm_plan_item({ projectId, itemId: "<suggested-item-id>" })
// → item transitions to status "assessed", appears in list_plan_items

// Step 3 — for each suggestion the user rejects:
remove_plan_item({ projectId, itemId: "<suggested-item-id>" })
// → item is permanently deleted

// Step 4 — review confirmed plan
list_plan_items({ projectId })
// → returns only assessed/added items
```

---

## `confirm_plan_item` *(requires auth)*

Confirm a suggested plan item, transitioning it from `"suggested"` to `"assessed"`. Confirmed items appear in `list_plan_items` results and are considered part of the project's planned scope.

Only items with `status: "suggested"` can be confirmed. To reject a suggestion instead, call `remove_plan_item`.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | UUID of the project that owns this plan item. |
| `itemId` | UUID | UUID of the suggested plan item to confirm. Must have status `"suggested"`. |

### Outputs

On success:

```json
{
  "ok": true,
  "data": {
    "itemId": "uuid",
    "status": "assessed"
  }
}
```

Error codes: `NOT_FOUND`, `ACCESS_DENIED`, `INVALID_STATUS` (item is not in `"suggested"` state).

---

## `update_plan_item` *(requires auth)*

Update user-editable fields on a plan item. Assessment fields (`vatTreatment`, `claimRoute`, etc.) cannot be changed via this tool — they are set by the assessment pipeline.

All fields are optional — omit a field to leave it unchanged. Pass `notes: null` to clear notes.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | UUID of the project that owns this plan item. |
| `itemId` | UUID | UUID of the plan item to update. |
| `name` | string (1–500 chars, optional) | New display name. Omit to leave unchanged. |
| `notes` | string \| null (optional) | Free-text notes. Pass `null` to clear. Omit to leave unchanged. |
| `sortOrder` | integer ≥ 0 (optional) | Sort position (0-based, lower appears first). Omit to leave unchanged. |

### Outputs

On success:

```json
{
  "ok": true,
  "data": {
    "itemId": "uuid",
    "name": "Updated name",
    "notes": "Added by agent based on survey notes",
    "sortOrder": 2
  }
}
```

Error codes: `NOT_FOUND`, `ACCESS_DENIED`.

---

## `remove_plan_item` *(requires auth)*

Hard-delete a plan item from a project. Works for both suggested items (`status: "suggested"`) and confirmed items (`status: "assessed"` or `"added"`). This operation is permanent — deleted items cannot be recovered.

Use this to reject a suggestion or remove an unwanted item from the confirmed plan.

### Inputs

| Field | Type | Description |
|---|---|---|
| `projectId` | UUID | UUID of the project that owns this plan item. |
| `itemId` | UUID | UUID of the plan item to delete. Works for both suggested and confirmed items. |

### Outputs

On success:

```json
{
  "ok": true,
  "data": {
    "removed": true
  }
}
```

Error codes: `NOT_FOUND`, `ACCESS_DENIED`.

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

`check_line_item` is the one tool that never returns this error — it is always publicly accessible via stateless HTTP.

---

## Notes

- The VATBuild taxonomy identifier list (`identifierName` values) is available separately under a VATBuild licence and is not published here.
- Internal rule engine identifiers and the AI classification pipeline are proprietary and not exposed through this API.
- The `check_line_item` tool does not persist any data and carries no side effects; it is safe to call speculatively.
- All monetary fields (`netAmount`, `vatCharged`, `reclaimAmount`) are decimal strings, not floats, to preserve precision.
- **Optional fields:** Many fields accept `null` or can be omitted entirely — both are treated as "no value". In `create_account`, the fields `lastName`, `projectType`, and `referrer` are optional; omit them or pass `null`. In `set_up_project`, the fields `planningRef`, `estimatedCompletion`, `previousUse`, and `vacancyPeriod` are optional in the same way. Fields that are always required (e.g. `email`, `claimantRoute`, `projectId`) must be present and non-null. For `list_line_items`, `limit` and `offset` default to `100` and `0` respectively when omitted.
