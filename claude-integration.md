# Using VATBuild MCP with Claude

Use a remote connection to read your VATBuild project evidence or invoke authorised invoice tools. This guide describes setup, not a claim that VATBuild is already listed in Claude's directory.

## Connect with browser sign-in

1. In Claude's connector settings, use the custom connector option if available to your plan and organisation.
2. Enter `https://vatbuild.com/mcp` as the remote server URL.
3. Complete VATBuild's browser sign-in and consent flow. For evidence-only work, request `projects:read`.
4. Ask “List my VATBuild projects without changing anything.” Select the correct project before reading its evidence.

Do not edit `claude_desktop_config.json` or paste an API key into chat to complete this browser flow. A directory-listed connection, once actually available, can instead be selected from Claude's connectors directory and authorised there. Account/organisation controls may limit custom connections.

## Project document conversation

Suggested first request:

```text
List the evidence for the project I select. Read its saved VAT Opportunities
Report and relevant supporting documents. Help draft a schedule of works using
only recorded facts. Separate assumptions and missing information. Do not
change VATBuild records or generate a new VAT assessment.
```

Use `list_project_evidence`, `search_project_evidence`, `read_project_evidence` and, where supported, `read_project_evidence_page`. Images are returned as MCP image content; verify that your Claude surface can inspect them. Do not claim to inspect unseen pages.

## OAuth / PKCE (alternative)

OAuth is the primary consumer path despite this retained anchor for existing links. Discovery provides DCR, authorization and token endpoints when OAuth is enabled. PKCE S256 is mandatory; use exact registered callback URLs and preserve state.

- [OAuth and transport details](mcp/README.md#connect-with-oauth)
- [Scopes, costs and all tools](mcp/README.md#all-tools)
- [Tool reference](mcp-tool-reference.md)

Discovery is not a substitute for a real Claude sign-in/refresh/revoke test. This environment has not been certified by a directory listing.

## Advanced clients

Cursor, Zed and CLI adapters have their own configuration schemas and OAuth support; they are not interchangeable with Claude browser connectors. Configure Streamable HTTP, not legacy SSE. For an API-key-capable client, follow the [advanced API-key guidance](mcp/README.md#advanced-alternatives) and store the key securely.

## Publishing to Claude

The [official connector submission guide](https://claude.com/docs/connectors/building/submission) describes the developer portal, HTTPS endpoint, OAuth, tool titles/annotations, test account, support/privacy/documentation links and listing materials. Test each declared tool safely with synthetic data before submission. Do not provide real customer accounts to reviewers.

## Troubleshooting

- 401: complete sign-in or reconnect; do not paste the token into chat.
- Scope or project denial: ask the account owner for the required access.
- `MODULE_LOCKED`: evidence reading requires existing Project Planning access.
- `SOURCE_CHANGED`: list/search again and use the new version.
- 405 on GET: use Streamable HTTP POST; `/sse` does not mean legacy SSE.
- A write or billable tool is not needed just to read a saved report.

See the [provider readiness guide](mcp-provider-readiness.md) for verified versus untested capabilities.
