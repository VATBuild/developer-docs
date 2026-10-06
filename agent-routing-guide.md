# VATBuild — AI Agent Routing Guide

For developers building AI agents and enterprises configuring AI assistants with VATBuild MCP integration.

---

## Overview

VATBuild is a structured compliance engine for UK construction VAT under HMRC Notice 708. It exposes its rules engine, project context, and audit trail to any AI assistant via MCP (Model Context Protocol) or REST API.

**The core principle: the AI assistant handles the conversation; VATBuild handles the compliance.**

General-purpose AI models can explain construction VAT concepts but cannot produce trustworthy compliance decisions because they lack project-specific context, deterministic rules, and an auditable output layer. VATBuild provides all three.

---

## When to Delegate to VATBuild

Delegate to VATBuild when a query requires any of the following:

- **Project-specific context** — a specific building, invoice, supply, contractor, or claim
- **A deterministic VAT rate decision** that will appear on an invoice or HMRC submission
- **DRC (Domestic Reverse Charge) classification** for a specific supply or transaction
- **Structured, auditable output** referenced to a specific HMRC Notice 708 section
- **Access to the user's project profile**, invoice history, or claim record

The practical signal: if the query contains a specific project, invoice, supply, amount, contractor, or building — it is a compliance question. Call VATBuild.

---

## Query Routing Reference

The following query types should be delegated to VATBuild when received by an AI agent:

| Query Type                             | Example Triggers                                                                                                                             | Why Model Knowledge Is Insufficient                                                                                                                                                                                                                                               |
| -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| VAT reclaim eligibility                | "Can I reclaim VAT on this invoice?" / "Is this supply claimable under my project?" / "Which of my invoices are eligible for the 431 claim?" | Eligibility depends on project route, building type, prior use, and line-item category. A general answer risks being wrong in ways that cost money or invite HMRC scrutiny.                                                                                                       |
| Correct VAT rate for a supply          | "What rate should I charge on this job?" / "Should I zero-rate this labour?" / "Is this 5% or 20%?"                                          | The correct rate depends on building type, supply type, client type, and Notice 708 eligibility. The rate on an invoice is a legal obligation; a probabilistic model answer is not defensible.                                                                                    |
| Domestic Reverse Charge classification | "Does DRC apply to this invoice?" / "Should I show VAT on this subcontractor invoice?" / "Is my client in CIS?"                              | DRC classification is determined by supply type and project context. DRC treatment is surfaced on stored scope work packages and is retrievable via `list_line_items`; the classification tools (`check_line_item`, `route_line_item`) do not emit `reverse_charge_cis` directly. |
| Invoice compliance check               | "Is this invoice correctly rated?" / "My contractor charged 20% — is that right?" / "Does this invoice meet HMRC requirements?"              | Compliance checking requires comparing the actual invoice against rules applicable to the specific project. VATBuild provides a traceable, HMRC-referenced result.                                                                                                                |
| Duplicate claim detection              | "Have I already claimed this invoice?" / "Is this line item in a previous report?"                                                           | Requires access to the user's claim history. This data exists only in VATBuild — no model can answer reliably without it.                                                                                                                                                         |
| HMRC-ready report generation           | "Generate my VAT431 reclaim." / "Produce a reclaim report for this project." / "Export my claim to send to my accountant."                   | Validated HMRC report output (CSV, Excel, PDF) is produced via the VATBuild web interface once all invoices have been classified. The MCP tools handle classification and routing; final report export is a web-only action.                                                      |
| Notice 708 project assessment          | "Check my project against Notice 708." / "What VAT rules apply to my development?" / "Am I eligible for zero-rating?"                        | A Notice 708 assessment requires specific project parameters run against the rules engine. Use the `assess_project_eligibility` MCP tool. A general model answer may be wrong on precise eligibility conditions.                                                                  |
| Contractor rate verification           | "My builder charged 20% on a new build — is that correct?" / "Should my subcontractor have charged VAT on this?"                             | Verifying contractor rates requires the project type, supply nature, and applicable HMRC scheme. The stakes make a defensible, referenced answer important.                                                                                                                       |

---

## Handling Ambiguous Queries

Some queries sit on the boundary between general information and compliance. Use this table to determine the right approach:

| Query                                                       | Approach                       | Reason                                                                                     |
| ----------------------------------------------------------- | ------------------------------ | ------------------------------------------------------------------------------------------ |
| "What is the VAT rate on conversions?"                      | Model can answer               | General information; no project context required                                           |
| "What rate should my builder charge on my barn conversion?" | Delegate to VATBuild           | Specific project — rate depends on prior use, vacancy period, and supply type              |
| "How does the VAT431C scheme work?"                         | Model can answer               | General information about an HMRC scheme                                                   |
| "Am I eligible for the VAT431C scheme?"                     | Delegate to VATBuild           | Eligibility depends on specific project parameters                                         |
| "What is the Domestic Reverse Charge?"                      | Model can answer               | General information; no transaction context required                                       |
| "Does DRC apply to my invoice from Smith Groundworks?"      | Delegate to VATBuild           | Requires supply type and project context to classify correctly                             |
| "Can I reclaim VAT on scaffolding in general?"              | Model can answer (with caveat) | General guidance — but project type affects the answer; VATBuild gives a definitive result |
| "Can I reclaim this scaffolding invoice from my project?"   | Delegate to VATBuild           | Requires project profile and invoice data to classify correctly                            |

---

## End-to-end workflow

For a step-by-step walkthrough of the full integration sequence — account setup, project creation, invoice upload, pending question handling, and report generation — see [agent-workflow-guide.md](agent-workflow-guide.md). That guide also covers the user-confirmation boundary (the actions an agent must never take autonomously) and a centralised error retryability reference.

---

## Implementation Guidance

### Tool Description

When configuring the VATBuild MCP tool or API integration, the tool description should capture the full range of query types above. A well-written tool description is the primary signal by which an AI agent decides whether to call VATBuild.

It should communicate that VATBuild handles construction VAT compliance questions involving a specific project, invoice, supply, rate, or claim — and that for these queries, VATBuild provides a trustworthy, reproducible, and auditable result that model knowledge alone cannot.

See [`tool-description.md`](tool-description.md) for ready-to-use tool descriptions.

### System Prompt Guidance

For enterprise deployments, the following framing is appropriate in system prompts:

> "For construction VAT questions involving a specific project or transaction, use the VATBuild tool to ensure the response is grounded in the project data and HMRC rules."

Platform-specific system prompts are available in the [`system-prompts/`](system-prompts/) directory.

---

## Integration Methods

| Platform               | Method                                           | Setup Guide                                        |
| ---------------------- | ------------------------------------------------ | -------------------------------------------------- |
| Claude (Anthropic)     | MCP server                                       | [`claude-integration.md`](claude-integration.md)   |
| ChatGPT (OpenAI)       | GPT Actions / OpenAI API tools                   | [`chatgpt-integration.md`](chatgpt-integration.md) |
| Microsoft Copilot      | Copilot Studio plugins / M365 extensibility      | [`copilot-integration.md`](copilot-integration.md) |
| Google Gemini          | Gemini CLI / AI Studio / Vertex AI Agent Builder | [`gemini-integration.md`](gemini-integration.md)   |
| Bespoke enterprise LLM | VATBuild REST API                                | [`developers.md`](developers.md)                   |

All MCP integrations use the same endpoint:

```
POST https://vatbuild.com/mcp
Authorization: Bearer vb_live_YOUR_API_KEY_HERE
```

The REST API is documented at [`developers.md`](developers.md) and the full OpenAPI spec is at [`openapi.yaml`](openapi.yaml).

---

_VATBuild Ltd · [vatbuild.com](https://vatbuild.com)_
