# Developer Hub — Build with VATBuild

Integrate the VATBuild UK construction VAT routing engine into your own tools, accountancy software, or AI agent workflows. REST and MCP interfaces are both available — the routing endpoint is public for direct REST and stateless HTTP calls.

## Integration paths

| Method | Endpoint                  | Best for                                                       |
| ------ | ------------------------- | -------------------------------------------------------------- |
| `POST` | `/api/v1/check-line-item` | Server-side integrations, accountancy software, batch scripts  |
| `POST` | `/mcp`                    | AI agents, Claude Desktop, MCP-capable tools                   |
| `GET`  | `/api-docs`               | Interactive Swagger UI — explore and test without writing code |

---

## Quick start — REST

Check a single invoice line item with `POST /api/v1/check-line-item`.

**Request**

```bash
curl -X POST https://vatbuild.com/api/v1/check-line-item \
  -H "Content-Type: application/json" \
  -d '{
    "context": {
      "claimantRoute": "self_build_431c",
      "buildingType": "barn conversion",
      "newDwelling": "yes"
    },
    "item": {
      "lineText": "Structural steelwork",
      "netAmount": "12000.00",
      "vatCharged": "600.00",
      "supplyType": "subcontractor",
      "identifierName": "Structural works"
    }
  }'
```

**Response**

```json
{
  "ok": true,
  "data": {
    "outcome": {
      "claimRoute": "hmrc_refund",
      "claimantReclaimBasis": "5",
      "supplierInvoiceRate": "5",
      "noActionNote": null
    },
    "reclaimAmount": "600.00",
    "firedRuleId": "rule_9c2e5a1f7b843d0e",
    "rule": {
      "label": "431C conversion — correct 5% service charge",
      "noticeRef": "Notice 708 s3.3",
      "explanation": "Contractor services on a qualifying 431C conversion are correctly charged at 5% and are fully reclaimable via the VAT431C scheme."
    }
  }
}
```

---

## Quick start — MCP

Send a JSON-RPC 2.0 call to `POST /mcp`. No authentication required for this call or
for the `initialize` handshake. **MCP session clients** (Claude Desktop, Gemini CLI,
Copilot Chat, Zed) can connect and call `check_line_item` with no key — see the
[MCP Setup Guide](mcp/README.md) for the full setup.

```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "check_line_item",
    "arguments": {
      "context": {
        "claimantRoute": "self_build_431nb",
        "newDwelling": "yes",
        "projectType": "New build dwelling",
        "buildingType": null
      },
      "item": {
        "lineText": "Structural brickwork and blockwork",
        "netAmount": "5000.00",
        "vatCharged": "0.00",
        "supplyType": "labour",
        "identifierName": "Structural works",
        "vatComplexTypeHint": null,
        "esmStatus": null,
        "relation": null,
        "confirmedAnswer": null,
        "esmInvoiceCtx": false,
        "saiInvoiceCtx": false
      }
    }
  }
}
```

For Claude Desktop, use the ready-to-paste config in [`docs/public/mcp/claude-config.json`](mcp/claude-config.json) and the full setup walkthrough in [`docs/public/mcp/README.md`](mcp/README.md).

---

## Documentation

| Document                                                | Description                                                                                                         |
| ------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| [API Reference](README.md)                              | Full endpoint docs: request/response schemas, all fields, error codes, and rate-limit notes                         |
| [VAT Routing Guide](routing-guide.md)                   | How the routing engine classifies line items — all claim routes, supply types, rule IDs, and HMRC notice references |
| [MCP Setup Guide](mcp/README.md)                        | Connect Claude Desktop or any MCP-capable agent to VATBuild over Streamable HTTP                                    |
| [OpenAPI 3.1 YAML](openapi.yaml)                        | Machine-readable spec — import into Postman, Insomnia, or generate a typed client automatically                     |
| [Interactive Swagger UI](https://vatbuild.com/api-docs) | Explore and test every endpoint in the browser                                                                      |

---

## Auth & rate limits

`/api/v1/check-line-item` is **public** — no API key is required for direct REST calls. `/mcp` is also public for direct stateless HTTP calls (as shown in the quick start above). **MCP session clients** (Claude Desktop, Gemini CLI, Copilot Chat, Zed) can complete the `initialize` handshake without credentials and call `check_line_item` with no key. A key is needed only to use the project tools. See the [MCP Setup Guide](mcp/README.md) for how to get one. All requests are subject to standard IP rate-limiting. For high-volume or production integrations, contact us about API key access (available from Account Settings → API Keys once signed in).

---

## Reference

- **HMRC Notice 708 — Buildings and Construction**: <https://www.gov.uk/government/publications/vat-notice-708-buildings-and-construction>  
  The HMRC source of truth for UK construction VAT rules that the routing engine implements.

- **GitHub**: Public examples and SDK stubs coming soon.
