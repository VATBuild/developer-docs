# Using VATBuild MCP with ChatGPT

Connect ChatGPT to VATBuild using a remote MCP connection with browser OAuth, where your ChatGPT plan and workspace permit it. This page does not claim VATBuild is already in the public directory.

VATBuild provides automated UK construction project VAT analysis for informational and administrative purposes only — it does not provide professional tax, accounting, or legal advice. Confirm complex or borderline positions with a qualified VAT adviser or HMRC.

## Connect a custom MCP app

1. Open ChatGPT's app/connector settings and developer-mode custom MCP options, if available. Labels and access vary by plan, workspace policy and provider updates.
2. Add `https://vatbuild.com/mcp` with OAuth discovery.
3. Complete sign-in on VATBuild's own page and review permissions. Use `projects:read` for evidence-only work.
4. Ask “List my VATBuild projects; do not create or edit anything.”
5. Choose the project and ask for its saved VAT Opportunities Report and supporting evidence.

Never enter passwords or keys into the conversation. Ordinary Custom GPT Actions use REST/OpenAPI, not this MCP transport, and are not a substitute for directory publication.

## Read and draft from evidence

The four project-evidence tools discover sources, search retained text, read versioned chunks and return supported PDF/image pages. They require existing Planning access in addition to project permissions.

```text
Use my selected project's saved VAT Opportunities Report and supporting
documents to draft a contractor briefing. Cite the sources you actually read,
identify unknowns and do not generate a new assessment or change any records.
```

Host support for MCP image blocks and file handling varies. Word/Excel/ZIP originals are not visually rendered. A VATBuild authenticated browser link is not a public file download that ChatGPT can necessarily fetch.

## OAuth 2.1 PKCE — user-delegated auth

Discovery, PKCE S256 and dynamic registration are implemented; authorization and token routes require OAuth to be enabled. An anonymous protected tool call returns HTTP 401 with a resource-metadata challenge. Exact callback registration and state handling remain the client's responsibility.

Use VATBuild scopes such as `projects:read`, not assumed `openid`/`profile` scopes. Existing write/billable tools remain available only under their permissions and must not be invoked merely to read evidence.

- [Full setup, scopes and inventory](mcp/README.md)
- [Tool contracts and limits](mcp-tool-reference.md)
- [Provider readiness](mcp-provider-readiness.md)

## Public distribution

OpenAI's [current submission documentation](https://developers.openai.com/plugins/deploy/submission) describes plugin packaging with an MCP connection, publisher/domain verification, OAuth setup, tool scanning, reviewer scenarios and review before publication. Recheck the portal requirements when submitting; do not rely on old “Beta features → Connectors” instructions.

API keys are an advanced option only for clients that actually support them. Do not put a token in a public package or server headers to bypass directory OAuth requirements.

## Troubleshooting

If custom apps are unavailable, check workspace administrator settings and the provider's current plan requirements. A failed OAuth flow needs diagnosis, not repeated account creation. `MODULE_LOCKED` indicates missing Planning access; `SOURCE_CHANGED` means rediscover the source. No real ChatGPT OAuth journey or directory approval is asserted by the local protocol tests.
