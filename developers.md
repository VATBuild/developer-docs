# Developer Hub — Build with VATBuild

Integrate the VATBuild UK construction VAT routing engine into your own tools, accountancy software, or AI agent workflows. REST and MCP interfaces are both available — no authentication is required for the routing endpoint.

## Integration paths

| Method | Endpoint | Best for |
|---|---|---|
| `POST` | `/api/v1/check-line-item` | Server-side integrations, accountancy software, batch scripts |
| `POST` | `/mcp` | AI agents, Claude Desktop, MCP-capable tools |
| `GET` | `/api-docs` | Interactive Swagger UI — explore and test without writing code |

---

## Quick start — REST

Check a single invoice line item with `POST /api/v1/check-line-item`.

**Request**

```bash
curl -X POST https://vatbuild.com/api/v1/check-line-item \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Timber frame erection",
    "amount": 12000,
    "vatCharged": 0,
    "projectType": "new_build",
    "claimantRoute": "hmrc_refund",
    "supplyType": "service"
  }'
```

**Response**

```json
{
  "outcome": "zero_rated",
  "reclaimAmount": 0,
  "firedRuleId": "rule_7d3f9a2c4e8b1506",
  "rule": {
    "label": "New build contractor service — correctly zero-rated",
    "noticeRef": "HMRC Notice 708, s3.3",
    "explanation": "Contractor services for a qualifying new dwelling are zero-rated at source. No VAT should be charged; no reclaim needed."
  }
}
```

---

## Quick start — MCP

Send a JSON-RPC 2.0 call to `POST /mcp`. No authentication required.

```json
{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "check_line_item",
    "arguments": {
      "description": "Timber frame erection",
      "amount": 12000,
      "vatCharged": 0,
      "projectType": "new_build",
      "claimantRoute": "hmrc_refund",
      "supplyType": "service"
    }
  }
}
```

For Claude Desktop, use the ready-to-paste config in [`docs/public/mcp/claude-config.json`](mcp/claude-config.json) and the full setup walkthrough in [`docs/public/mcp/README.md`](mcp/README.md).

---

## Documentation

| Document | Description |
|---|---|
| [API Reference](README.md) | Full endpoint docs: request/response schemas, all fields, error codes, and rate-limit notes |
| [VAT Routing Guide](routing-guide.md) | How the routing engine classifies line items — all claim routes, supply types, rule IDs, and HMRC notice references |
| [MCP Setup Guide](mcp/README.md) | Connect Claude Desktop or any MCP-capable agent to VATBuild over Streamable HTTP |
| [OpenAPI 3.1 YAML](openapi.yaml) | Machine-readable spec — import into Postman, Insomnia, or generate a typed client automatically |
| [Interactive Swagger UI](https://vatbuild.com/api-docs) | Explore and test every endpoint in the browser |

---

## Auth & rate limits

`/api/v1/check-line-item` and `/mcp` are **public** — no API key is required. Requests are subject to standard IP rate-limiting. For high-volume or production integrations, contact us about API key access (available from Account Settings → API Keys once signed in).

---

## Reference

- **HMRC Notice 708 — Buildings and Construction**: <https://www.gov.uk/government/publications/vat-notice-708-buildings-and-construction>  
  The HMRC source of truth for UK construction VAT rules that the routing engine implements.

- **GitHub**: Public examples and SDK stubs coming soon.
