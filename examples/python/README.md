# VATBuild Python Examples

Python scripts for classifying UK construction invoice line items via the VATBuild REST API.

## Prerequisites

- Python 3.8 or later
- `requests` library

Install dependencies:

```bash
pip install requests
```

No API key is needed for `POST /api/v1/check-line-item` — it is a public endpoint. For authenticated endpoints (`route_line_item`, project management), set:

```bash
export VATBUILD_API_KEY="vb_live_<your-64-hex-key>"
```

## Scripts

### `basic_query.py`

Classifies a single invoice line item and prints the outcome, reclaimable amount, HMRC rule reference, and suggested action.

```bash
python basic_query.py
```

Output:

```
Classifying line item...
  Line: Structural brickwork and blockwork
  Net:  £5000.00  VAT charged: £0.00
  Route: self_build_431nb

=== Classification result ===
  Claim route:      zero_at_source
  Reclaim amount:   £0.00
  Rule fired:       rule_4a7f3c8e2b916d05
  Rule label:       431NB qualifying service — zero-rated
  HMRC reference:   Notice 708 s3.1

  Explanation: Contractor services on a qualifying 431NB new build are zero-rated at source — no VAT to reclaim.

  ACTION: No action needed — correctly rated at source.
```

### `invoice_check.py`

Classifies a batch of line items and prints a formatted summary table with totals. Handles rate-limiting with automatic retry.

```bash
python invoice_check.py
```

Output example:

```
VATBuild Invoice Line Item Classifier
Claimant route: self_build_431nb
Processing 5 line items...

  [1/5] Structural brickwork and blockwork... → zero_at_source
  [2/5] Roof tiles — 300 m2... → hmrc_refund
  ...

====================================================================================================
Line Item                                     Net        VAT    Reclaim  Outcome
----------------------------------------------------------------------------------------------------
  Structural brickwork and blockwork          £12500.00  £   0.00  £   0.00  Zero-rated (correct)
  Roof tiles — 300 m2                        £ 4200.00  £ 840.00  £ 840.00  Reclaimable (431 form)
  ...
----------------------------------------------------------------------------------------------------
  TOTALS                                      £40200.00  £3940.00  £2740.00

  Total net spend:       £40,200.00
  Total VAT charged:     £3,940.00
  Total reclaimable:     £2,740.00
```

## Customising the scripts

Edit the `CONTEXT` and `LINE_ITEMS` variables in `invoice_check.py` to match your project:

```python
CONTEXT = {
    "claimantRoute": "self_build_431c",  # Change to your route
    "newDwelling": "yes",
    "buildingType": "barn conversion",   # Required for 431C
}

LINE_ITEMS = [
    {
        "lineText": "Your invoice line description",
        "netAmount": "1000.00",          # Decimal string
        "vatCharged": "50.00",           # Decimal string
        "supplyType": "labour",          # See routing-guide.md for valid values
    },
    # ... add more lines
]
```

## Supply types

| `supplyType`            | When to use                        |
| ----------------------- | ---------------------------------- |
| `labour`                | Labour-only service                |
| `materials`             | Materials purchased directly       |
| `subcontractor`         | Subcontractor services             |
| `supply_and_install`    | Combined supply and installation   |
| `installation_service`  | Installation service only          |
| `professional_services` | Architect, surveyor, engineer fees |

## Claimant routes

| `claimantRoute`       | Project type                               |
| --------------------- | ------------------------------------------ |
| `self_build_431nb`    | New build dwelling — VAT431NB scheme       |
| `self_build_431c`     | Qualifying conversion — VAT431C scheme     |
| `self_build_standard` | Standard renovation — no relief scheme     |
| `self_build_reduced`  | Empty dwelling — 5% reduced rate at source |
| `developer`           | Developer — input tax recovery             |
| `contractor`          | Contractor — input tax recovery            |

See [../../routing-guide.md](../../routing-guide.md) for full details.

## Rate limits

`POST /api/v1/check-line-item` is limited to 60 requests per minute per IP. `invoice_check.py` handles 429 responses automatically by waiting for the `Retry-After` interval.

For large batches, consider adding a small `time.sleep(0.1)` between calls to stay well within limits.
