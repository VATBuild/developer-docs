# Using VATBuild MCP with Microsoft Copilot

“Copilot” names several products. Microsoft 365 Copilot, Copilot Studio and GitHub Copilot do not share one connection or public listing.

## Microsoft 365 Copilot

Microsoft's [federated connector distribution guide](https://learn.microsoft.com/en-us/microsoft-365/copilot/connectors/submit-federated-connector) describes remote HTTPS MCP connectors, certification and customer tenant-administrator approval.

VATBuild is not claiming an approved gallery listing. An individual user should not expect to paste a URL into every consumer Copilot chat. Availability depends on the Microsoft product, tenant policy, licensing and rollout.

For a supported connection, the administrator/integrator should configure the remote endpoint `https://vatbuild.com/mcp`, browser OAuth and minimal permissions. `projects:read` is the VATBuild scope for evidence; existing Planning access is still required.

## Copilot Studio

Builders can follow Microsoft's [MCP tools and resources guidance](https://learn.microsoft.com/en-us/microsoft-copilot-studio/mcp-add-components-to-agent) to connect a compatible server to an agent. This is an administrator/builder integration, not automatic Microsoft 365 gallery distribution.

Use Streamable HTTP and test the actual authentication flow. Do not embed a user API key into a shared agent or package.

## GitHub Copilot Chat — VS Code extension

VS Code has its own [MCP configuration guidance](https://code.visualstudio.com/docs/copilot/customization/mcp-servers). Add a remote HTTP server through **MCP: Add Server** or configure `.vscode/mcp.json`:

```json
{
  "servers": {
    "vatbuild": {
      "type": "http",
      "url": "https://vatbuild.com/mcp"
    }
  }
}
```

Follow the host's OAuth sign-in prompts. This developer connection does not establish support in consumer Copilot or Microsoft 365.

## Evidence-first use

Ask the connected agent to list projects, choose one, discover evidence and read the saved VAT Opportunities Report. Document generation can occur in the external assistant without authorising VATBuild writes.

The server offers `list_project_evidence`, `search_project_evidence`, `read_project_evidence` and `read_project_evidence_page`. Microsoft's federated connector guidance calls for read-only search/fetch tools; the current custom tool names and version-bound contracts have not been adapted or certified for that interface. A separate, scoped adapter and host test are needed before claiming federated-search compatibility.

## Public listing preparation

Prepare the publisher account, logos, support/privacy/documentation URLs, synthetic reviewer account and sample prompts required by Microsoft. Do not relabel mutating tools as read-only to pass a directory check.

See [provider readiness](mcp-provider-readiness.md) for outstanding checks and [all tools](mcp/README.md#all-tools) for the existing mixed read/write interface.
