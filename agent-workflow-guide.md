# Using VATBuild MCP

## Project licences

Connecting through MCP does not unlock paid project features. Check the `moduleAccess` flags from `list_projects`. Planning covers work packages and project evidence; Invoice + Spend covers invoice operations. `generate_report` requires HMRC Claim for 431NB/431C, Input Tax for developer/contractor routes, or Invoice + Spend for non-claim self-build routes, matching the app.

If a tool returns `MODULE_LOCKED`, explain the named module and ask the user to open that project in VATBuild to purchase it. An Advisor subscription includes Planning only; existing individual purchases and legacy licences are recognised by the same app policy. Do not tell every locked user to buy a full subscription. Financial summary fields that are locked are `null`, not zero. Basic project discovery/setup/assessment and the existing standalone VAT-check allowance remain available.

Use VATBuild to assess verified project and invoice facts, then help the user
act on the returned results. The [MCP Tool Reference](/docs/public/mcp-tool-reference)
is the operational source for tool contracts, authentication, limits and errors.
Discover current tools and their `inputSchema` through live `tools/list`; do not
reconstruct VAT classification rules from this guide or question identifiers.

## Connect and choose a tool

Follow the setup guide for [Claude](/docs/claude-integration),
[ChatGPT](/docs/chatgpt-integration) or [Gemini](/docs/gemini-integration).
Use the host's supported authentication flow for account and project tools.
Keep credentials in secure client configuration, never in tool arguments or chat.
Use `check_account_status` to check access and returned pending actions.

- `check_line_item`: a public, stateless assessment of one invoice line; it does
  not save an item to a project.
- `list_projects`: find the user's existing project and its returned readiness.
- `set_up_project`: create a project only with the user's approval of its details.
  `assess_project_eligibility` provides advisory findings, not guaranteed eligibility.
- `submit_invoice_data`, `list_invoices`, `get_invoice` and `list_line_items`:
  upload invoices and retrieve their processing status and saved results.
- `route_line_item`: assess and save an existing item using verified facts, not
  guessed answers. See the reference before using any write tool.
- `generate_report`: retrieve the structured report and its actual readiness.

Classification supports `self_build_431nb`, `self_build_431c`,
`self_build_standard` and `self_build_reduced`. Generic `self_build`, developer
and contractor classification are not supported. Do not substitute a different
route to bypass `ROUTE_NOT_SUPPORTED`. Use one project per VAT regime.

## Project readiness and invoices

The user must complete and confirm the project profile in the VATBuild web
wizard before invoice processing; an agent cannot confirm it for them.
Use the returned `projectId`, `profileConfirmed`, `journeyStage` and `nextStep`.
Direct the user to `/projects/{projectId}` in the VATBuild web app and wait for
`profileConfirmed: true` before uploading.

Send raw base64 without a data-URL prefix. Files must be at most 10 MB decoded,
with bytes matching `image/jpeg`, `image/png`, `image/webp` or `application/pdf`.
Send PDF bytes directly; do not render pages to images first.

After upload, retain the returned document ID. Poll `list_invoices` every
5–10 seconds, with backoff for long-running processing.
`extractionStatus: "extracted"` means extraction has finished; `"complete"`
means processing has finished. A missing, `null`, `"pending"`, `"extracting"`
or `"pending_classification"` status is not success; continue waiting.
On `"failed"`, review the returned error and use web review or a deliberate
re-upload, not an automatic duplicate-upload loop.

Retrieve the invoice with `get_invoice` after extraction, or use `list_line_items`
for project results. Follow pagination in the reference so a single page is not
mistaken for the full project. Inspect errors, validation flags, warnings and
review state, even when HTTP returns 200.
`get_invoice` accepts `"extracted"` or `"complete"`; stop polling on either
status and retrieve the saved results, including invalid or empty invoices.
Inspect `invoiceValid`, `invalidReason` and each item's `reviewStatus`.
Processing completion is not validation or review approval.

## Questions and user review

Legally significant declarations require **explicit user confirmation**.
Present the exact question and allowed answers supplied by the interface;
submit only what the user confirms and record provenance accurately.
Do not label agent inference as claimant attestation.

`check_line_item` can return structured `question` metadata, including text and
`allowedAnswers`. Use those returned values and the live input schema for any
stateless follow-up; do not assume every answer value works in every tool.

Saved-item tools `list_line_items` and `get_invoice` do not return question text
or allowed answers. `route_line_item` does not supply a question;
`answer_vat_complex_question` returns results and provenance, not the next
question or its allowed answers. Neither `vatComplexType` nor `questionId`
supplies user-readable question wording.

When exact metadata for the current saved item or a follow-up question is
unavailable, direct the user to invoice review in the VATBuild web app, then
refresh the saved results. Do not infer questions from type identifiers, assume
boolean answers, probe write tools with speculative answers, or use a stateless
question to invent a saved item's next step.

If a confirmed answer returns `crossItemContextRequired: true`, call
`reclassify_companion_items` for the relevant document as described in the
reference, then refresh the affected results. Do not infer this requirement.

## Amounts, supplier action and reports

- Pending or `provisional: true` items are **not confirmed claim amounts**.
  Only `reviewStatus: "approved"` items may enter confirmed totals, and provisional
  amounts must still be excluded.
- Supplier corrections are **not direct HMRC refunds**. Keep supplier-correction
  and HMRC-claim amounts separate and follow the returned instructions.
- `split_required` items need supplier-issued corrections. Only the supplier may
  separate invoice lines and amounts; do not calculate or invent a split.
  Have the amended invoice's actual lines assessed again.
- Read report figures, readiness and blockers from the actual `generate_report`
  result. Do not reconstruct them from rates, combined savings or assumed approval.
  Help the user resolve returned blockers and complete outstanding web review.
- `generate_report` supplies a structured report, not downloadable submission
  files. The user accesses final forms and schedules in the VATBuild web app.

For detailed tool use and error handling, return to the
[MCP Tool Reference](/docs/public/mcp-tool-reference).
