#!/usr/bin/env bash
# VATBuild API — curl examples
#
# Prerequisites:
#   - curl (any recent version)
#   - jq (optional, for pretty-printing responses): https://jqlang.github.io/jq/
#
# For authenticated endpoints, set your API key:
#   export VATBUILD_API_KEY="vb_live_<your-64-hex-key>"
#
# Base URL: https://api.vatbuild.com

BASE="https://api.vatbuild.com"

# ── (a) POST /mcp — check_line_item (no auth) ─────────────────────────────────
#
# Classifies a line item via the MCP endpoint. No authentication required.
# Returns the result as a JSON text content block inside the MCP response.

echo "=== MCP check_line_item (no auth) ==="
curl -s -X POST "$BASE/mcp" \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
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
  }' | jq .

echo ""

# ── (b) POST /api/v1/check-line-item (no auth) ────────────────────────────────
#
# REST equivalent of check_line_item. Simpler response format.
# No authentication required.

echo "=== REST check-line-item (no auth) ==="
curl -s -X POST "$BASE/api/v1/check-line-item" \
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
      "identifierName": "Structural works",
      "vatComplexTypeHint": null,
      "esmStatus": null,
      "confirmedAnswer": null,
      "esmInvoiceCtx": false,
      "saiInvoiceCtx": false
    }
  }' | jq .

echo ""

# ── (c) GET /api/v1/reference/routes (no auth) ────────────────────────────────
#
# Returns all claimant-route configurations.
# Fully public — no authentication or entitlement required.
# Cached publicly for 1 hour.

echo "=== GET /api/v1/reference/routes (no auth) ==="
curl -s "$BASE/api/v1/reference/routes" | jq .

echo ""

# Optional: fetch a specific library type for the work-package reference
echo "=== GET /api/v1/reference/work-packages?libraryType=new_build (no auth — lite tier) ==="
curl -s "$BASE/api/v1/reference/work-packages?libraryType=new_build" | jq .

echo ""

# ── (d) POST /mcp — route_line_item (bearer auth) ─────────────────────────────
#
# Classifies and PERSISTS the routing decision to a VATBuild project.
# Requires a Bearer API key with line_items:write scope.
# Replace PROJECT_ID and LINE_ITEM_ID with real UUIDs.

PROJECT_ID="550e8400-e29b-41d4-a716-446655440000"
LINE_ITEM_ID="661f9511-f30c-52e5-b827-557766551111"

echo "=== MCP route_line_item (bearer auth) ==="
curl -s -X POST "$BASE/mcp" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $VATBUILD_API_KEY" \
  -d "{
    \"jsonrpc\": \"2.0\",
    \"id\": 2,
    \"method\": \"tools/call\",
    \"params\": {
      \"name\": \"route_line_item\",
      \"arguments\": {
        \"projectId\": \"$PROJECT_ID\",
        \"lineItemId\": \"$LINE_ITEM_ID\",
        \"item\": {
          \"lineText\": \"Structural brickwork and blockwork\",
          \"netAmount\": \"5000.00\",
          \"vatCharged\": \"0.00\",
          \"supplyType\": \"labour\",
          \"identifierName\": \"Structural works\",
          \"vatComplexTypeHint\": null,
          \"esmStatus\": null,
          \"confirmedAnswer\": null,
          \"esmInvoiceCtx\": false,
          \"saiInvoiceCtx\": false
        }
      }
    }
  }" | jq .

echo ""

# ── Bonus: create a project (bearer auth, projects:write scope) ───────────────
echo "=== POST /api/v1/projects (bearer auth) ==="
curl -s -X POST "$BASE/api/v1/projects" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $VATBUILD_API_KEY" \
  -d '{
    "name": "Oak Lane New Build",
    "projectType": "New build dwelling",
    "claimantRoute": "self_build_431nb",
    "newDwelling": "yes"
  }' | jq .

echo ""

# ── Bonus: list projects (bearer auth) ────────────────────────────────────────
echo "=== GET /api/v1/projects (bearer auth) ==="
curl -s "$BASE/api/v1/projects" \
  -H "Authorization: Bearer $VATBUILD_API_KEY" | jq .
