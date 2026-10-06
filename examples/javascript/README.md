# VATBuild JavaScript Examples

Node.js scripts for classifying UK construction invoice line items via the VATBuild REST API.

## Prerequisites

- **Node.js 18 or later** — the scripts use the built-in `fetch` API, which requires Node 18+.
- No npm packages required.

Check your Node version:

```bash
node --version
# Should print v18.x.x or higher
```

No API key is needed for `POST /api/v1/check-line-item` — it is a public endpoint.

For authenticated endpoints, set:

```bash
export VATBUILD_API_KEY="vb_live_<your-64-hex-key>"
```

## Scripts

### `basic_query.js`

Classifies a single invoice line item and prints the outcome, reclaimable amount, HMRC rule reference, and suggested action.

```bash
node basic_query.js
```

Expected output:

```
Classifying line item...
  Line:  Structural brickwork and blockwork
  Net:   £5000.00   VAT charged: £0.00
  Route: self_build_431nb

=== Classification result ===
  Claim route:     zero_at_source
  Reclaim amount:  £0.00
  Rule fired:      rule_4a7f3c8e2b916d05
  Rule label:      431NB qualifying service — zero-rated
  HMRC reference:  Notice 708 s3.1

  Explanation: Contractor services on a qualifying 431NB new build are zero-rated at source — no VAT to reclaim.

  ACTION: No action needed — correctly zero-rated at source.
```

## Customising

Edit the `context` and `item` objects at the bottom of `basic_query.js`:

```js
const context = {
  claimantRoute: "self_build_431c", // Change to your route
  newDwelling: "yes",
  buildingType: "barn conversion", // Required for 431C routing
};

const item = {
  lineText: "Structural steelwork",
  netAmount: "12000.00",
  vatCharged: "600.00",
  supplyType: "subcontractor",
  identifierName: "Structural works",
};
```

## Claimant routes

| `claimantRoute`       | Project type                    | Expected service VAT rate |
| --------------------- | ------------------------------- | ------------------------- |
| `self_build_431nb`    | New build — VAT431NB            | 0%                        |
| `self_build_431c`     | Qualifying conversion — VAT431C | 5%                        |
| `self_build_standard` | Standard renovation             | 20%                       |
| `self_build_reduced`  | Empty dwelling (2+ years)       | 5% at source              |
| `developer`           | Developer input-tax recovery    | Varies                    |
| `contractor`          | Contractor input-tax recovery   | Varies                    |

## Supply types

| `supplyType`            | Description                        |
| ----------------------- | ---------------------------------- |
| `labour`                | Labour-only service                |
| `materials`             | Self-purchased materials           |
| `subcontractor`         | Subcontractor services             |
| `supply_and_install`    | Combined supply and installation   |
| `installation_service`  | Installation service only          |
| `professional_services` | Architect, surveyor, engineer fees |

## Rate limits

`POST /api/v1/check-line-item` allows 60 requests per minute per IP. If you receive a 429 response, the `Retry-After` header tells you how many seconds to wait. The `checkLineItem` function in `basic_query.js` throws an error with the retry interval — you can add a retry loop for batch use.

```js
// Simple retry wrapper
async function checkWithRetry(context, item, maxRetries = 3) {
  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      return await checkLineItem(context, item);
    } catch (err) {
      const match = err.message.match(/Retry after (\d+) seconds/);
      if (match) {
        const delay = parseInt(match[1], 10) * 1000;
        await new Promise((r) => setTimeout(r, delay));
        continue;
      }
      throw err;
    }
  }
  throw new Error("Exceeded maximum retries");
}
```

## See also

- [../../routing-guide.md](../../routing-guide.md) — full claimant route and outcome reference
- [../../openapi.yaml](../../openapi.yaml) — complete OpenAPI 3.1 specification
- [../curl/examples.sh](../curl/examples.sh) — curl one-liners for all endpoints
