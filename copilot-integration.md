# Using VATBuild MCP with GitHub Copilot

VATBuild's MCP server is directly compatible with GitHub Copilot Chat (VS Code
extension), Copilot Studio plugins, and Microsoft 365 extensibility. This guide
covers all three entry points, the OAuth 2.1 PKCE flow, a recommended agent
workflow, and a troubleshooting reference.

**Endpoint:** `POST https://vatbuild.com/mcp`  
**Protocol:** Streamable HTTP, JSON-RPC 2.0, stateless  
**Auth:** `Authorization: Bearer <api-key>` (for VS Code / direct) or OAuth 2.1
with PKCE (for Copilot Studio connectors)

---

## Contents

1. [Getting an API key](#getting-an-api-key)
2. [GitHub Copilot Chat — VS Code extension](#github-copilot-chat--vs-code-extension)
3. [Copilot Studio plugin](#copilot-studio-plugin)
4. [Microsoft 365 extensibility](#microsoft-365-extensibility)
5. [Canonical agent workflow](#canonical-agent-workflow)
6. [Scopes reference](#scopes-reference)
7. [Rate limits](#rate-limits)
8. [OAuth 2.1 PKCE — user-delegated auth](#oauth-21-pkce--user-delegated-auth)
9. [Troubleshooting](#troubleshooting)

---

## Getting an API key

**Option A — OAuth 2.1 with PKCE (recommended for Copilot Studio):**  
VATBuild supports OAuth 2.1 with PKCE. Copilot Studio custom connectors and M365
plugins that implement RFC 9728 auto-discover the auth endpoints and drive the
PKCE flow per user — no static key required. See
[OAuth 2.1 PKCE — user-delegated auth](#oauth-21-pkce--user-delegated-auth)
for discovery URLs, authorization server metadata, and the four-step PKCE flow.

**Option B — Web dashboard (bearer key):**  
Log in at [vatbuild.com](https://vatbuild.com), navigate to **Settings → API Keys**,
and create a key. Tick the scopes you need (see [Scopes reference](#scopes-reference)).
Keys are shown only once — copy and store them securely.

**Option C — Device-code flow via MCP (new or existing account):**  
`create_account` and `authenticate_account` are public tools (no key required).

- **New account:** Call `create_account` — VATBuild sends a confirmation email. **No
  API key is returned and no account is created until the user clicks the link.** Once
  confirmed, call `authenticate_account` to begin the device-code flow.
- **Existing account:** Call `authenticate_account` directly with your email address.

Both paths complete the same way: `authenticate_account` returns a `user_code` and
`request_id`. Display the `user_code` to the user, ask them to check their email and
click "Approve API access", then poll `poll_authentication` with the `request_id`
every 3–5 seconds. Once approved, the tool returns `{ status: "ready", key_retrieval_url }` —
give the user `key_retrieval_url` and ask them to open it in their browser. The page
shows their API key and the ready-to-paste config snippet. Never display the key in
the chat and never pass it as a tool argument.

---

## GitHub Copilot Chat — VS Code extension

GitHub Copilot Chat in VS Code supports MCP servers through a
`mcp.json` configuration file (or via the VS Code settings UI from VS Code 1.99+).
This connects VATBuild tools directly into the Copilot Chat agent mode.

> **Note:** MCP server support in Copilot Chat requires VS Code 1.99 or later and
> GitHub Copilot Chat extension v0.26 or later. If you do not see an **MCP** section
> under **GitHub Copilot** in settings, update both.

### Option A — VS Code settings UI (recommended)

1. Open the Command Palette (`Ctrl+Shift+P` / `Cmd+Shift+P`) and run
   **MCP: Add Server**.
2. Choose **HTTP (Streamable HTTP)** as the transport type.
3. Enter the URL: `https://vatbuild.com/mcp`
4. Enter a server name: `vatbuild`
5. VS Code creates or updates `.vscode/mcp.json` in your workspace automatically.

Add your Bearer key to the generated config:

```json
{
  "servers": {
    "vatbuild": {
      "url": "https://vatbuild.com/mcp",
      "headers": {
        "Authorization": "Bearer vb_live_YOUR_API_KEY_HERE"
      }
    }
  }
}
```

### Option B — Edit `.vscode/mcp.json` directly

Create or open `.vscode/mcp.json` in your workspace root and add the VATBuild
server block:

```json
{
  "servers": {
    "vatbuild": {
      "url": "https://vatbuild.com/mcp",
      "headers": {
        "Authorization": "Bearer vb_live_YOUR_API_KEY_HERE"
      }
    }
  }
}
```

To keep the key out of source control, use an environment variable:

```json
{
  "servers": {
    "vatbuild": {
      "url": "https://vatbuild.com/mcp",
      "headers": {
        "Authorization": "Bearer ${env:VATBUILD_API_KEY}"
      }
    }
  }
}
```

Set `VATBUILD_API_KEY` in your shell profile (`~/.zshrc`, `~/.bashrc`, or the
Windows system environment variables), then reload VS Code.

Once configured, open Copilot Chat in **Agent mode** (the sparkle/agent icon in the
chat panel). VATBuild tools are available immediately — try:

```
@vatbuild Use check_line_item to classify "Supply and fit underfloor heating" for a
new-build detached house under VAT431NB rules.
```

### Minimal setup (read-only, no project data)

`check_line_item` is a public tool and requires no key — a keyless config connects
successfully and can call `check_line_item`. The `headers` block is required only for
the project tools (routing, invoices, reports); a key with no scopes is sufficient for
`check_line_item`-only access.

### Full setup (end-to-end workflow)

For the full workflow — account creation, project setup, invoice submission,
line-item routing — the key needs all five scopes. When creating the key in the
dashboard, tick:

- `projects:read`
- `projects:write`
- `line_items:write`
- `jobs:read`
- `invoices:write`

---

## Copilot Studio plugin

Copilot Studio lets you build custom topics and actions that call external APIs via
**Custom Connectors** in Power Automate. Use this approach to give a Copilot Studio
agent access to VATBuild VAT routing.

### Step 1 — Create a Custom Connector in Power Automate

1. Open [make.powerautomate.com](https://make.powerautomate.com) and navigate to
   **Data → Custom connectors → + New custom connector → Create from blank**.
2. Name the connector **VATBuild**.
3. Under **General**:
   - **Scheme**: HTTPS
   - **Host**: `vatbuild.com`
   - **Base URL**: `/`
4. Under **Security**, choose the auth type appropriate for your deployment:
   - **No authentication** — for `check_line_item` only (public endpoint).
   - **API Key** — for authenticated tools (`route_line_item`,
     `answer_vat_complex_question`, full workflow). Set **Header name** to
     `Authorization` and prefix your key with `Bearer ` when entering it.
   - **OAuth 2.0** — for user-delegated auth (see
     [OAuth 2.1 PKCE](#oauth-21-pkce--user-delegated-auth)).
5. Under **Definition**, add the operations you need:

   **Operation: classify_line_item**
   - Verb: `POST`
   - URL: `/api/v1/check-line-item`
   - Request body: import from `https://vatbuild.com/docs/openapi.yaml` or paste the
     JSON schema from [openapi.yaml](openapi.yaml).

   **Operation: route_line_item (auth-gated)**
   - Verb: `POST`
   - URL: `/mcp`
   - This operation sends a JSON-RPC 2.0 envelope to the MCP endpoint. For a Copilot
     Studio flow, it is often simpler to call `POST /api/v1/check-line-item` (REST)
     for classification and route the result into a Copilot topic response.

6. Click **Create connector**, then **Test** using the built-in test console.

### Step 2 — Create a Power Automate flow

1. In Power Automate, create a new **Instant cloud flow** or **Automated cloud flow**.
2. Add an action: **VATBuild → classify_line_item**.
3. Map the `context` and `item` inputs from the flow's trigger (e.g. a Copilot Studio
   adaptive card or a Teams message entity extraction).
4. Parse the response JSON and surface `outcome.claimRoute`, `reclaimAmount`, and
   `rule.explanation` to the user.

### Step 3 — Wire the flow into Copilot Studio

1. In [Copilot Studio](https://copilotstudio.microsoft.com), open your agent.
2. Under **Topics**, create a new topic triggered by VAT-related phrases such as:
   - "classify this invoice"
   - "check my VAT on this line"
   - "is this item reclaimable"
3. Add a **Call an action** node and select the Power Automate flow you created.
4. Map the user's collected entities (line description, amount, project type) to the
   flow's input parameters.
5. Add a **Message** node with the flow's output variables:
   - `Claim route: {claimRoute}`
   - `Reclaimable amount: {reclaimAmount}`
   - `Rule: {rule_explanation}`
6. Publish the agent and test in the Copilot Studio emulator.

> **Tip:** For the `pending_complex_answer` outcome, add a branching node that
> asks the user a follow-up clarification question (from `vatComplexType`), then calls
> `answer_vat_complex_question` via a second flow action before presenting the final
> result.

---

## Microsoft 365 extensibility

VATBuild can be surfaced in Microsoft 365 Copilot (Teams, Word, Outlook) through a
**declarative agent** or a **Teams message extension** built with the Teams AI Library
or the Microsoft 365 Agents SDK.

### Declarative agent (M365 Copilot)

A declarative agent adds VATBuild as an API plugin within M365 Copilot. The agent
manifest references the VATBuild OpenAPI spec and the VATBuild MCP endpoint.

1. Scaffold a declarative agent project using
   [Teams Toolkit](https://aka.ms/teams-toolkit) or the
   [Microsoft 365 Agents SDK](https://aka.ms/m365-agents-sdk).
2. In `declarativeAgent.json`, add VATBuild as an action:

```json
{
  "version": "v1.0",
  "name": "VATBuild VAT Agent",
  "description": "Routes UK construction VAT queries through VATBuild.",
  "instructions": "For any question about VAT on a construction invoice or project, use the VATBuild tools to classify the line item and return the HMRC-referenced result. Do not guess VAT rates.",
  "actions": [
    {
      "id": "vatbuild",
      "file": "vatbuild-openapi.json"
    }
  ]
}
```

3. Download `https://vatbuild.com/docs/openapi.yaml` and convert it to
   `vatbuild-openapi.json`, or reference it directly if Teams Toolkit supports remote
   specs in your version.
4. In `vatbuild-openapi.json`, set `servers[0].url` to `https://vatbuild.com` and
   add the `securitySchemes` entry for Bearer token auth.
5. Package and sideload the app via Teams Admin Center or Toolkit.

### Teams message extension

A message extension with action commands lets users classify a line item directly from
a Teams message by right-clicking and selecting a VATBuild action.

See the [Microsoft Teams message extensions documentation](https://learn.microsoft.com/en-us/microsoftteams/platform/messaging-extensions/what-are-messaging-extensions)
for the full setup. The VATBuild endpoint (`POST /api/v1/check-line-item`) is called
from the extension's backend using a Bearer key stored in Azure Key Vault or the
Teams App Service configuration.

---

## Canonical agent workflow

The recommended end-to-end flow for a new VATBuild user via a Copilot agent:

```
Step 1 — create_account → authenticate_account → poll_authentication
  create_account input:  { "firstName": "Jane", "email": "jane@example.com" }
  Output: { "status": "verification_email_sent", "verified": false, "nextStep": "check_email" }
  → No API key returned. Tell the user a confirmation email has been sent.
    The account only activates when they click the link.

  Once confirmed, call authenticate_account:
  Input:  { "email": "jane@example.com" }
  Output: { "status": "magic_link_sent", "user_code": "BCDF-7823", "request_id": "..." }
  → Display user_code to the user. Ask them to check their inbox and click
    "Approve API access" — the approval page shows the same code for verification.

  Poll poll_authentication every 3–5 s until status is "ready":
  Input:  { "request_id": "..." }
  Output: { "status": "ready", "key_retrieval_url": "https://vatbuild.com/..." }
  → Give the user key_retrieval_url and ask them to open it in their browser.
    The page shows the API key and the ready-to-paste config snippet.
    Do NOT display the key in the chat. Never pass the key as a tool argument.

Step 2 — set_up_project
  Input:  { "claimantRoute": "self_build_431nb", "buildingType": "detached house",
            "address": "12 Elm Lane, Bristol" }
  Output: { "projectId": "uuid", "profileConfirmed": false, "projectUrl": "..." }
  → Surface projectUrl so the user can confirm their profile in the VATBuild web app.
    Profile confirmation is required before invoices can be submitted.

Step 3 — assess_project_eligibility (optional, recommended)
  Input:  { "projectId": "uuid" }
  Output: { "eligibilityStatus": "likely_eligible", "keyFindings": [...] }
  → Surface any "warning" or "blocker" findings to the user before they proceed.

Step 4 — submit_invoice_data (once profile is confirmed in the web app)
  Input:  { "projectId": "uuid", "imageData": "<base64>", "imageMimeType": "image/jpeg",
            "supplierName": "ABC Builders Ltd", "invoiceRef": "INV-042" }
  Output: { "documentId": "uuid", "status": "extracting" }
  → VATBuild queues AI extraction in the background.
  → imageMimeType accepts "image/jpeg", "image/png", "image/webp", or "application/pdf".
  → For PDFs, pass the raw PDF bytes as base64 — do not render pages to images first.

Step 5 — Poll list_invoices until extractionStatus = "complete"
  Input:  { "projectId": "uuid" }
  → Check each item's extractionStatus. Repeat every 5–10 seconds.
  → Once complete, proceed to step 6.

Step 6 — list_line_items
  Input:  { "projectId": "uuid", "status": "pending" }
  Output: array of line items; each item has a lineItemId, claimRoute, and vatComplexType.
  → lineItemId is required for route_line_item and answer_vat_complex_question.
    Always obtain lineItemId from this response (or from check_line_item output) —
    do not construct or guess it.

Step 7a — route_line_item (for items WITHOUT a pending_complex_answer)
  Input:  { "projectId": "uuid", "lineItemId": "uuid",
            "item": { "lineText": "...", "netAmount": "...", "vatCharged": "...",
                      "supplyType": "labour" } }
  Output: { "data.outcome.claimRoute": "zero_at_source", "data.reclaimAmount": "0" }

Step 7b — answer_vat_complex_question (for items WITH claimRoute: "pending_complex_answer")
  Use this — not route_line_item — when an item requires a specific complex-VAT
  confirmation. It resolves the vatComplexType question and persists the decision.
  Input:  { "projectId": "uuid", "lineItemId": "uuid", "confirmedAnswer": true }
  Output: { "data.outcome.claimRoute": "supplier_correction", "data.crossItemContextRequired": false }
  → If data.crossItemContextRequired is true, call reclassify_companion_items next.

Step 8 — reclassify_companion_items (when crossItemContextRequired = true)
  Input:  { "projectId": "uuid", "documentId": "uuid" }
  → Re-routes sibling items on the same invoice using updated context.
```

For full details on handling `pending_complex_answer` items, see
[mcp-tool-reference.md](mcp-tool-reference.md).

---

## Scopes reference

When creating an API key, grant only the scopes the agent needs.

| Scope              | MCP tools covered                                                                                         | REST endpoints                                        |
| ------------------ | --------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| _(none)_           | `check_line_item`, `create_account`, `authenticate_account`                                               | `GET /api/v1/check-line-item`                         |
| `projects:read`    | `check_account_status`, `list_projects`, `list_line_items`, `list_invoices`, `assess_project_eligibility` | `GET /api/v1/projects`, `GET /api/v1/line-items`      |
| `projects:write`   | `set_up_project`                                                                                          | `POST /api/v1/projects`                               |
| `line_items:write` | `route_line_item`, `answer_vat_complex_question`, `reclassify_companion_items`, `submit_invoice_data`     | —                                                     |
| `jobs:read`        | —                                                                                                         | `GET /api/v1/jobs/{jobId}`                            |
| `invoices:write`   | `submit_invoice_data` (upload-only)                                                                       | `POST /api/v1/invoices`, `POST /api/v1/invoices/lock` |

**Recommended scope sets:**

| Use case                           | Scopes            |
| ---------------------------------- | ----------------- |
| Read-only analysis (classify only) | _(none required)_ |
| Read-only project access           | `projects:read`   |
| Full end-to-end workflow           | All five scopes   |

---

## Rate limits

| Request type                                                                                                        | Limit             |
| ------------------------------------------------------------------------------------------------------------------- | ----------------- |
| All requests per API key or IP                                                                                      | 60 per minute     |
| Write tools (`route_line_item`, `answer_vat_complex_question`, `reclassify_companion_items`, `submit_invoice_data`) | 10 per minute     |
| `create_account` / `authenticate_account`                                                                           | 3 per hour per IP |

Responses that exceed the limit return HTTP 429 with a `Retry-After` header.
Implement exponential back-off when polling `list_invoices` after `submit_invoice_data`.

---

## OAuth 2.1 PKCE — user-delegated auth

For multi-tenant Copilot Studio deployments where each end-user holds their own
VATBuild account, OAuth 2.1 with PKCE is the recommended authentication approach
instead of a static API key.

**Discovery:**

```
GET https://vatbuild.com/.well-known/oauth-authorization-server
GET https://vatbuild.com/.well-known/oauth-protected-resource
```

Both endpoints return RFC 8414 / RFC 9728 metadata and are always live.

**Authorization server metadata (key fields):**

```json
{
  "issuer": "https://vatbuild.com",
  "authorization_endpoint": "https://vatbuild.com/oauth/authorize",
  "token_endpoint": "https://vatbuild.com/oauth/token",
  "registration_endpoint": "https://vatbuild.com/oauth/register",
  "scopes_supported": [
    "projects:read",
    "projects:write",
    "line_items:write",
    "jobs:read",
    "invoices:write"
  ],
  "code_challenge_methods_supported": ["S256"],
  "pkce_required": true,
  "grant_types_supported": ["authorization_code", "refresh_token"]
}
```

**PKCE flow (four steps):**

1. **Dynamic registration** — `POST /oauth/register` with your client metadata
   (`redirect_uris`, `client_name`). Receive `client_id`. Enter this `client_id` in
   the Power Automate Custom Connector OAuth configuration.

2. **Authorization** — The connector redirects the user to:

   ```
   https://vatbuild.com/oauth/authorize
     ?client_id=<your_client_id>
     &response_type=code
     &scope=projects:read projects:write line_items:write
     &redirect_uri=<your_redirect_uri>
     &code_challenge=<S256_challenge>
     &code_challenge_method=S256
     &state=<csrf_state>
   ```

   The user logs in to VATBuild (or creates an account) and grants consent.

3. **Token exchange** — `POST /oauth/token` with the auth code and `code_verifier`.
   Receive `access_token` and `refresh_token`.

4. **MCP calls** — The connector sends `Authorization: Bearer <access_token>` on all
   `/mcp` requests on behalf of the user.

**Configuring OAuth in Power Automate Custom Connector:**

| Field               | Value                                                                    |
| ------------------- | ------------------------------------------------------------------------ |
| Authentication type | OAuth 2.0                                                                |
| Identity provider   | Generic OAuth 2                                                          |
| Client ID           | (from dynamic registration)                                              |
| Authorization URL   | `https://vatbuild.com/oauth/authorize`                                   |
| Token URL           | `https://vatbuild.com/oauth/token`                                       |
| Refresh URL         | `https://vatbuild.com/oauth/token`                                       |
| Scope               | `projects:read projects:write line_items:write jobs:read invoices:write` |

> **Prerequisite:** The VATBuild deployment must have `MCP_OAUTH_ENABLED=true` for
> the `/oauth/authorize`, `/oauth/token`, and `/oauth/register` endpoints to be
> active. The discovery endpoints (`/.well-known/...`) are always live regardless of
> this flag. Contact the VATBuild operator if the OAuth endpoints return 404.

For Copilot Studio agents with a single shared service account, the static API key
approach (Bearer token in the connector's auth header) is simpler and equally secure.

---

## Troubleshooting

| Symptom                                                  | Cause                                   | Fix                                                                                               |
| -------------------------------------------------------- | --------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Tool calls return `registration_required`                | Bearer key missing or wrong header name | Confirm the header is `Authorization: Bearer vb_live_...` (not `X-Api-Key`)                       |
| HTTP 429 on tool calls                                   | Rate limit exceeded                     | Wait for `Retry-After` seconds; reduce polling frequency                                          |
| HTTP 403 on a specific tool                              | API key lacks the required scope        | Regenerate the key with the missing scope ticked                                                  |
| OAuth redirect returns 404                               | `MCP_OAUTH_ENABLED` not set             | Contact the VATBuild operator to enable the OAuth endpoints                                       |
| `submit_invoice_data` returns `ASSESSMENT_NOT_CONFIRMED` | Profile wizard not completed            | User must visit `projectUrl` in the VATBuild web app and confirm their profile                    |
| VS Code shows no VATBuild tools in Copilot Chat          | Extension or VS Code version too old    | Update to VS Code 1.99+ and Copilot Chat extension v0.26+                                         |
| VS Code agent mode not available                         | Copilot Chat agent mode not enabled     | In VS Code settings, search for `github.copilot.chat.agent.enabled` and set it to `true`          |
| Power Automate connector test returns 401                | Bearer key not prefixed with `Bearer `  | Ensure the Authorization header value is `Bearer vb_live_...` with the literal `Bearer ` prefix   |
| Power Automate connector test returns 400                | Request body schema mismatch            | Check that `context` and `item` are nested objects, not flattened top-level fields                |
| Copilot Studio topic does not trigger                    | Trigger phrases too narrow              | Add more trigger phrase variants covering "VAT", "invoice", "reclaim", "zero rate"                |
| Teams declarative agent returns no tools                 | OpenAPI spec not valid                  | Validate `vatbuild-openapi.json` with the [Teams Toolkit validator](https://aka.ms/teams-toolkit) |
| MCP server not listed in VS Code MCP panel               | `mcp.json` syntax error                 | Validate `.vscode/mcp.json` with a JSON linter; check `servers` key is present                    |
