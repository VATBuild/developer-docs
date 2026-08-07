"""
VATBuild API — invoice_check.py

Classify a list of UK construction invoice line items and print a summary table.

Prerequisites:
    pip install requests

Usage:
    python invoice_check.py

No API key required — POST /api/v1/check-line-item is a public endpoint.
"""

import time
import requests

BASE_URL = "https://api.vatbuild.com"

# ── Example invoice line items ────────────────────────────────────────────────
# Replace these with your actual invoice lines.
CONTEXT = {
    "claimantRoute": "self_build_431nb",
    "newDwelling": "yes",
    "projectType": "New build dwelling",
}

LINE_ITEMS = [
    {
        "lineText": "Structural brickwork and blockwork",
        "netAmount": "12500.00",
        "vatCharged": "0.00",
        "supplyType": "labour",
        "identifierName": "Structural works",
    },
    {
        "lineText": "Roof tiles — 300 m2",
        "netAmount": "4200.00",
        "vatCharged": "840.00",
        "supplyType": "materials",
        "identifierName": "Roofing",
    },
    {
        "lineText": "UPVC windows and doors — supply and fit",
        "netAmount": "8000.00",
        "vatCharged": "0.00",
        "supplyType": "supply_and_install",
        "identifierName": "Windows and doors",
    },
    {
        "lineText": "Architect fees — design and planning",
        "netAmount": "6000.00",
        "vatCharged": "1200.00",
        "supplyType": "professional_services",
        "identifierName": "Professional fees",
    },
    {
        "lineText": "Kitchen units and worktops — supply only",
        "netAmount": "9500.00",
        "vatCharged": "1900.00",
        "supplyType": "materials",
        "identifierName": "Fitted furniture",
    },
]


def check_line_item(context: dict, item: dict, retries: int = 3) -> dict:
    """
    Call POST /api/v1/check-line-item with retry on rate-limit (429).
    """
    payload = {
        "context": context,
        "item": {
            "lineText": item.get("lineText", ""),
            "netAmount": item.get("netAmount", "0"),
            "vatCharged": item.get("vatCharged", "0"),
            "supplyType": item.get("supplyType"),
            "identifierName": item.get("identifierName"),
            "vatComplexTypeHint": item.get("vatComplexTypeHint"),
            "esmStatus": item.get("esmStatus"),
            "confirmedAnswer": item.get("confirmedAnswer"),
            "esmInvoiceCtx": item.get("esmInvoiceCtx", False),
            "saiInvoiceCtx": item.get("saiInvoiceCtx", False),
        },
    }

    for attempt in range(retries):
        response = requests.post(
            f"{BASE_URL}/api/v1/check-line-item",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=30,
        )

        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", "5"))
            print(f"    Rate limited — waiting {retry_after}s before retry...")
            time.sleep(retry_after)
            continue

        response.raise_for_status()
        result = response.json()

        if not result.get("ok"):
            error = result.get("error", {})
            return {
                "error": True,
                "code": error.get("code", "UNKNOWN"),
                "message": error.get("message", ""),
            }

        return result["data"]

    return {"error": True, "code": "RATE_LIMITED", "message": "Exceeded retry limit"}


def format_currency(amount_str: str) -> str:
    try:
        return f"£{float(amount_str):>9.2f}"
    except (ValueError, TypeError):
        return f"{'N/A':>10}"


def claim_route_label(claim_route: str) -> str:
    labels = {
        "hmrc_refund": "Reclaimable (431 form)",
        "full_hmrc_refund": "Fully Reclaimable (431 form)",
        "zero_at_source": "Zero-rated (correct)",
        "reduced_at_source": "5% at source (correct)",
        "input_tax": "Input tax (VAT return)",
        "supplier_correction": "CORRECTION NEEDED",
        "undercharged_vat": "UNDERCHARGED — check",
        "not_reclaimable": "Not reclaimable",
        "input_tax_blocked": "Blocked",
        "split_required": "Split required",
        "esm_zero_rate": "ESM zero-rate",
        "reverse_charge_cis": "Reverse charge (CIS)",  # stored-only: not returned by check_line_item or route_line_item
        "pending": "Pending (more context needed)",
        "pending_complex_answer": "Awaiting confirmation",
        "outside_scope": "Outside scope",
    }
    return labels.get(claim_route, claim_route)


def main():
    print(f"VATBuild Invoice Line Item Classifier")
    print(f"Claimant route: {CONTEXT['claimantRoute']}")
    print(f"Processing {len(LINE_ITEMS)} line items...")
    print()

    results = []
    total_net = 0.0
    total_vat_charged = 0.0
    total_reclaimable = 0.0

    for i, line_item in enumerate(LINE_ITEMS, 1):
        print(f"  [{i}/{len(LINE_ITEMS)}] {line_item['lineText'][:50]}...", end="", flush=True)
        data = check_line_item(CONTEXT, line_item)

        if data.get("error"):
            print(f" ERROR: {data['code']}")
            results.append({**line_item, "error": True, "errorCode": data["code"]})
            continue

        claim_route = data["outcome"]["claimRoute"]
        reclaim_amount = data.get("reclaimAmount", "0.00")
        rule = data.get("rule", {})

        print(f" → {claim_route}")

        try:
            total_net += float(line_item.get("netAmount", 0))
            total_vat_charged += float(line_item.get("vatCharged", 0))
            total_reclaimable += float(reclaim_amount)
        except (ValueError, TypeError):
            pass

        results.append({
            **line_item,
            "claimRoute": claim_route,
            "reclaimAmount": reclaim_amount,
            "firedRuleId": data.get("firedRuleId", ""),
            "ruleLabel": rule.get("label", ""),
            "noticeRef": rule.get("noticeRef", ""),
            "explanation": rule.get("explanation", ""),
        })

    # Print summary table
    print()
    print("=" * 100)
    print(f"{'Line Item':<40} {'Net':>10} {'VAT':>10} {'Reclaim':>10}  {'Outcome':<28}")
    print("-" * 100)

    for r in results:
        if r.get("error"):
            line = r["lineText"][:38]
            print(f"  {line:<40} {'':>10} {'':>10} {'':>10}  ERROR: {r['errorCode']}")
        else:
            line = r["lineText"][:38]
            net = format_currency(r.get("netAmount", "0"))
            vat = format_currency(r.get("vatCharged", "0"))
            reclaim = format_currency(r.get("reclaimAmount", "0.00"))
            outcome = claim_route_label(r["claimRoute"])[:27]
            print(f"  {line:<40} {net} {vat} {reclaim}  {outcome:<28}")

    print("-" * 100)
    print(f"  {'TOTALS':<40} {format_currency(str(total_net))} {format_currency(str(total_vat_charged))} {format_currency(str(total_reclaimable))}")
    print("=" * 100)
    print()
    print(f"  Total net spend:       £{total_net:,.2f}")
    print(f"  Total VAT charged:     £{total_vat_charged:,.2f}")
    print(f"  Total reclaimable:     £{total_reclaimable:,.2f}")
    print()

    # Flag items needing action
    corrections = [r for r in results if not r.get("error") and r.get("claimRoute") == "supplier_correction"]
    pending = [r for r in results if not r.get("error") and r.get("claimRoute") == "pending_complex_answer"]

    if corrections:
        print(f"  ⚠  {len(corrections)} line item(s) require a corrected invoice from the supplier:")
        for r in corrections:
            print(f"     - {r['lineText'][:60]}")
        print()

    if pending:
        print(f"  ℹ  {len(pending)} line item(s) need a complex-VAT confirmation before they can be classified:")
        for r in pending:
            print(f"     - {r['lineText'][:60]}")
        print()


if __name__ == "__main__":
    main()
