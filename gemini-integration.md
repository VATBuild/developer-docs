# Using VATBuild MCP with Gemini

Gemini Apps, Gemini CLI and API-built agents are different products. MCP support in one does not establish availability in another.

## Gemini Apps

Google's [custom connected-app instructions](https://support.google.com/gemini/answer/17209137?hl=en) currently describe adding an MCP URL through the Gemini web app's Connected Apps settings. Once connected, it can be available on web and mobile.

At the documentation review date, Google specifies: age 18+, in the US, personal Google account, English and Keep Activity enabled; work/school accounts are excluded from this custom-app path. These restrictions can change. Do not promise availability for UK VATBuild users outside the supported rollout.

Where eligible:

1. Open Gemini web → Settings → Connected Apps → add a custom app.
2. Enter `https://vatbuild.com/mcp`.
3. Complete VATBuild browser sign-in and review requested permissions; prefer `projects:read` for evidence.
4. Ask to list your projects, select one and read its saved evidence without modifying records.

Do not paste credentials into chat. Use the provider's current instructions if labels change.

## Gemini CLI

The CLI has a separate [MCP configuration guide](https://geminicli.com/docs/tools/mcp-server/). Configure a remote Streamable HTTP server using its `httpUrl` field and the CLI's supported OAuth flow:

```json
{
  "mcpServers": {
    "vatbuild": {
      "httpUrl": "https://vatbuild.com/mcp"
    }
  }
}
```

This example is for Gemini CLI, not Claude Desktop or the consumer app. Use the CLI's `/mcp` commands to inspect connection/authentication status. API keys, if used in a supported configuration, belong in secure local credentials, never source control or prompts.

## OAuth / PKCE (alternative)

OAuth is recommended. VATBuild supports discovery, dynamic registration and PKCE S256. Use `projects:read` to read evidence; additional write scopes are not necessary for that use case. No real Gemini OAuth journey has been certified by the local tests.

## Reading evidence

Use the [four evidence tools](mcp/README.md#read-project-evidence) with explicit project IDs and source versions. Saved VAT Opportunities Reports are read without regeneration. Search is literal over retained text; pages can be inspected only where the host supports returned MCP image content.

Existing invoice tools remain separate. Do not invoke `assess_project_eligibility`, upload invoices or mutate planning items just to retrieve a saved document.

## Public distribution

Google's [Connected Apps Platform](https://developers.google.com/connected-apps) describes preview applications and Connected Console registration, testing, review and publishing. Custom URL access is not the same as public distribution approval.

API-built Gemini/Vertex agents require developer integration and are not a consumer directory listing. No universal Gemini app availability or platform approval is claimed here.

See [provider readiness](mcp-provider-readiness.md), [all tools](mcp/README.md#all-tools) and the [tool reference](mcp-tool-reference.md).
