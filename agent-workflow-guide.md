# VATBuild MCP — End-to-End Agent Workflow Guide

A consolidated reference for AI agents integrating VATBuild. Covers the complete sequence from initial classification through to claim report, with decision points and the user-confirmation boundary clearly marked.

---

## Overview

VATBuild exposes two levels of functionality:

| Level | Tools | Purpose |
|---|---|---|
| **Stateless classification** | `check_line_item` | Classify any invoice line against HMRC Notice 708 — no account, no persistence |
| **Full project workflow** | All other tools | Manage projects, upload invoices, route line items, generate claim reports |

For a stateless classification-only pipeline (pre-flight checks, batch integrations, quoting tools), only `check_line_item` is needed. For a full VAT reclaim workflow, follow the 12 steps below.

---

## Phase 1A constraints (read before starting)

- **Self-builders only.** `developer` and `contractor` claimant routes are not yet active. `check_line_item` returns `ROUTE_NOT_SUPPORTED` for these values.
- **One project per VAT regime.** A multi-regime build (e.g. 431C conversion + 431NB annexe) requires a separate project per regime.
- **Pending ≠ confirmed.** Never sum or present `reclaimAmount` values from `reviewStatus: "pending"` items as confirmed figures.
- **User-confirmation boundary.** See [Step 8](#step-8--present-questions-to-the-user-and-collect-answers) — an agent must never answer VAT questions on the user's behalf.

---

## The 12-step workflow

### Step 1 — Stateless pre-flight check (optional)

Call `check_line_item` on individual invoice lines before committing to a full project. No auth required.

```
check_line_item(context, item)
  → outcome.claimRoute           // routing outcome
  → outcome.reviewStatus         // "pending" | "approved" | "no_action"
  → reclaimAmount                // estimated reclaimable amount
  → remedy                       // "hmrc_claim" | "supplier_correction" | "split_required" | "none"
```

Use this to:
- Answer "can I reclaim this invoice?" without creating a project
- Pre-screen a batch of lines before upload
- Power a standalone classification widget

If the response is `pending_complex_answer`, a follow-up question is needed — see [Step 8](#step-8--present-questions-to-the-user-and-collect-answers).

---

### Step 2 — Authenticate

If the user does not yet have a Bearer key, use one of these flows:

**OAuth 2.1 / PKCE (recommended for Claude Desktop, ChatGPT, Gemini CLI):**
The MCP client drives the browser-based flow automatically via RFC 9728 discovery. No agent intervention needed — the client injects the token.

**Device-code flow (for custom / scripted clients):**
1. `create_account` → user clicks confirmation email
2. `authenticate_account` → returns `request_id`
3. User clicks magic link in email
4. `poll_authentication({ request_id })` every 3–5 s → returns `{ status: "ready", key_retrieval_url }`
5. Give the user `key_retrieval_url` to open in their browser — shows the API key and config snippet; never pass the key as a tool argument

**Web dashboard:**
User copies key from **Account → API Keys** and pastes into client config out-of-band.

Confirm the key works:
```
check_account_status()
  → verified: true
  → plan: "full_annual" | "full_monthly" | "pro" | "self_build" | "free"
  → pendingActions: []
```

---

### Step 3 — Create a project

Ask the user for their building details and VAT scheme before calling `set_up_project`. Key questions:

- Is this a new build or a conversion? (→ `self_build_431nb` vs `self_build_431c`)
- Does the build span more than one VAT regime? (→ create one project per regime)
- What is the building type and address?

```
set_up_project({
  claimantRoute: "self_build_431nb",
  buildingType: "detached house",
  address: "...",
  planningRef: "..."
})
  → projectId
  → profileConfirmed: false    // always false — user must complete wizard in web app
  → nextStep: "visit_vatbuild_to_confirm_profile_and_upload_invoices"
```

> **Multi-regime builds:** Call `set_up_project` once per scheme. Each project is independent and must be assessed separately.

---

### Step 4 — Run an eligibility check (recommended)

Before uploading invoices, confirm the project details qualify under HMRC Notice 708.

```
assess_project_eligibility({
  projectId,
  buildingUse: "primary residence",
  previousUse: "barn",
  planningConditions: "full planning permission granted"
})
  → eligibilityStatus: "likely_eligible" | "needs_review" | "likely_ineligible"
  → keyFindings: [{ severity, finding, hmrcRef }]
  → suggestedNextSteps: [...]
```

If `eligibilityStatus` is `"likely_ineligible"` or there are `"blocker"` findings, surface these to the user before proceeding.

---

### Step 5 — Profile confirmation (web app — user action required)

🛑 **User action required — agent cannot complete this step.**

The project AI wizard assessment runs in the VATBuild web app. Direct the user to:

```
https://vatbuild.com/projects/{projectId}
```

They must complete the wizard and confirm their project profile before invoices can be processed. The agent should wait; `profileConfirmed` on the project will flip to `true` once done.

Check readiness:
```
list_projects()
  → projects[0].profileConfirmed: true
  → projects[0].journeyStage: "invoice_review"   // not "profile_setup"
```

> **Do not upload invoices to a project where `profileConfirmed: false`.** The project rules are not finalised until the wizard is complete.

---

### Step 6 — Upload invoices

```
submit_invoice_data({
  projectId,
  imageData: "<base64>",
  imageMimeType: "application/pdf",
  supplierName: "ABC Builders Ltd",    // optional hint
  invoiceRef: "INV-042"                // optional hint
})
  → documentId
  → status: "extracting"
```

Notes:
- Pass raw base64 — no `data:...;base64,` prefix
- PDF invoices: pass as-is; do not render to images first
- Maximum 10 MB per file
- Repeat for each invoice

---

### Step 7 — Poll for extraction completion

```
// Poll every 5–10 seconds until extractionStatus is no longer null or "pending"
list_invoices({ projectId })
  → items[n].extractionStatus: "complete" | "failed"
  → items[n].lineItemCount: N
```

When `extractionStatus: "complete"`, the AI has extracted and classified all line items on the invoice.

If `extractionStatus: "failed"`, re-upload the file with `submit_invoice_data`. If the same file fails repeatedly, contact support.

---

### Step 8 — Retrieve pending line items

```
list_line_items({ projectId, status: "pending" })
  → items: [{ lineItemId, description, claimRoute, vatComplexType, remedy, provisional, ... }]
```

Filter to items requiring action:
- `remedy: "hmrc_claim"` or `remedy: "supplier_correction"` → present to user for review
- `remedy: "split_required"` → inform user the supplier must re-issue the invoice
- `claimRoute: "pending_complex_answer"` → a VAT question needs answering (see Step 9)
- `provisional: true` → outcome is an unconfirmed estimate

---

### Step 9 — Present questions to the user and collect answers

⚠️ **User-confirmation boundary — do not cross this line autonomously.**

When `claimRoute: "pending_complex_answer"`, the item has a `vatComplexType` that requires a specific answer before it can be classified. The answer is a legally significant declaration — the agent must present the question to the user and submit only what the user confirms.

**How to identify the question:**

From `list_line_items`, read `vatComplexType`:
- `"vague_description"` → Ask: "Is this a construction service, a materials supply, a professional fee, or something else?" → answer: `"vague_labour"` / `"vague_materials"` / `"vague_professional"` / `"vague_other"`
- `"esm_install"` → Ask: "Confirm this is a qualifying ESM installation (insulation, heat pump, solar panels, etc.)?" → answer: `true` / `false`
- `"supply_and_install"` → Ask: "Confirm the supplier both supplied and installed these goods?" → answer: `true` / `false`
- `"fitted_furniture"` → Multi-step type-selector (kitchen / wardrobe / cupboard / bathroom / other) — read `allowedAnswers` on each response; sub-questions follow
- `"av_installation"` → Ask: first-fix AV infrastructure, AV equipment, or mixed? → answer: `"first_fix_infrastructure"` / `"av_equipment"` / `"mixed_line"`
- All other confirm types → Ask: "Does this qualify?" → answer: `true` / `false`

For multi-step types (`fitted_furniture`), the response will return `claimRoute: "pending_complex_answer"` again with a new `question.id` until all sub-questions are resolved.

**Submit the answer:**
```
answer_vat_complex_question({
  projectId,
  lineItemId,
  confirmedAnswer: "vague_labour",   // value confirmed by the user
  answerSource: "claimant_attestation"
})
  → data.outcome.claimRoute: "hmrc_refund"
  → data.reclaimAmount: "480.00"
  → data.crossItemContextRequired: true | false
```

---

### Step 10 — Re-classify companion items (if needed)

If `answer_vat_complex_question` returns `crossItemContextRequired: true`, the answer affects other line items on the same invoice (e.g. ESM ancillary items).

```
reclassify_companion_items({
  projectId,
  documentId    // from list_line_items → item.documentId
})
  → data.updated: N
  → data.skipped: M
  → data.items: [{ lineItemId, outcome, reclaimAmount }]
```

---

### Step 11 — Handle split-required items

When `remedy: "split_required"` or `correctionType: "scaffold_split"`, the supplier must re-issue the invoice as two separate lines before routing can proceed.

🛑 **Do not propose or calculate split amounts yourself.** Only the supplier can provide correctly separated lines. Instruct the user to contact the supplier and request an amended or supplementary invoice.

Once the user has the split invoice, re-upload it with `submit_invoice_data` and repeat from Step 7.

---

### Step 12 — Generate the claim report

When all items are reviewed and no pending items remain:

```
generate_report({
  projectId,
  includeLineItems: false    // true for full per-line schedule
})
  → data.summary.totalHmrcClaimAmount: "4250.00"
  → data.summary.totalSupplierCorrectionAmount: "800.00"
  → data.hmrcClaim.readyToSubmit: true
  → data.supplierCorrections: [{ supplierName, correctionAmount, invoiceCount }]
  → data.readinessAssessment.score: 95
  → data.readinessAssessment.blockers: []
```

**After the report:**

| Condition | Agent action |
|---|---|
| `hmrcClaim.readyToSubmit: true` | Advise user to download and submit their VAT431NB/431C form from vatbuild.com |
| `readinessAssessment.blockers` non-empty | Present each blocker to the user and help resolve it |
| `supplierCorrections` non-empty | For each supplier entry, advise the user to contact the supplier and request a corrected invoice or credit note — this amount cannot be reclaimed from HMRC until the supplier corrects it |
| `summary.pendingItemCount > 0` | Do not present claim totals until pending items are approved — direct user to review them in the web app |

---

## Quick-reference decision tree

```
User asks a construction VAT question
  │
  ├─ General / educational question → answer from model knowledge
  │
  └─ Specific project or invoice → call VATBuild
        │
        ├─ No project yet?
        │     → Step 3: set_up_project
        │     → Step 4: assess_project_eligibility
        │     → Step 5: user confirms profile in web app (wait for profileConfirmed: true)
        │
        ├─ Project exists, no invoices yet?
        │     → Step 6: submit_invoice_data
        │     → Step 7: poll list_invoices until extractionStatus = "complete"
        │
        ├─ Invoices uploaded, items pending?
        │     → Step 8: list_line_items (status: "pending")
        │     → Step 9: for each pending_complex_answer, ask user and answer_vat_complex_question
        │     → Step 10: if crossItemContextRequired, reclassify_companion_items
        │     → Step 11: for split_required, instruct user to get split invoice from supplier
        │
        └─ All items reviewed?
              → Step 12: generate_report → present claim schedule
```

---

## User-confirmation boundary — summary

The following actions require **explicit user confirmation before the agent calls the tool**:

| Tool | Why confirmation is required |
|---|---|
| `answer_vat_complex_question` | Persists a legally significant VAT routing decision; the claimant is responsible for accuracy to HMRC |
| `set_up_project` | Creates a project under the user's account; irreversible without web-app action |
| Any tool that presents monetary figures to the user | Only `reviewStatus: "approved"` items may be cited as confirmed amounts |

The following actions do **not** require confirmation (they are read-only or low-stakes):

| Tool | Reason |
|---|---|
| `check_line_item` | Stateless — no persistence, no side effects |
| `list_projects`, `list_invoices`, `list_line_items` | Read-only |
| `assess_project_eligibility` | Read-only advisory check |
| `generate_report` | Read-only summary |

---

## Error retryability quick reference

See the [centralised error retryability table](mcp-tool-reference.md#centralised-error-retryability-table) in `mcp-tool-reference.md` for a full listing of error codes with retry guidance.

---

## See also

- [mcp-tool-reference.md](mcp-tool-reference.md) — full per-tool input/output schemas and error codes
- [agent-routing-guide.md](agent-routing-guide.md) — when to delegate to VATBuild vs. answer from model knowledge
- [claude-integration.md](claude-integration.md), [chatgpt-integration.md](chatgpt-integration.md), [gemini-integration.md](gemini-integration.md) — per-client setup guides
