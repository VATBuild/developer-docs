"""
VATBuild API — basic_query.py

Classify a single UK construction invoice line item against HMRC Notice 708 rules.

Prerequisites:
    pip install requests

Usage:
    python basic_query.py

No API key required — POST /api/v1/check-line-item is a public endpoint.
"""

import json
import requests

BASE_URL = "https://api.vatbuild.com"


def check_line_item(context: dict, item: dict) -> dict:
    """
    Classify a single invoice line item.

    Args:
        context: Project context (claimantRoute, newDwelling, buildingType, projectType)
        item: Line item fields (lineText, netAmount, vatCharged, supplyType, etc.)

    Returns:
        The parsed JSON response from the API.

    Raises:
        requests.HTTPError: if the request fails at the HTTP level.
        ValueError: if the API returns ok=false.
    """
    response = requests.post(
        f"{BASE_URL}/api/v1/check-line-item",
        json={"context": context, "item": item},
        headers={"Content-Type": "application/json"},
        timeout=30,
    )
    response.raise_for_status()
    result = response.json()

    if not result.get("ok"):
        error = result.get("error", {})
        raise ValueError(
            f"API error {error.get('code', 'UNKNOWN')}: {error.get('message', '')}"
        )

    return result


def main():
    context = {
        "claimantRoute": "self_build_431nb",
        "newDwelling": "yes",
        "projectType": "New build dwelling",
    }

    item = {
        "lineText": "Structural brickwork and blockwork",
        "netAmount": "5000.00",
        "vatCharged": "0.00",
        "supplyType": "labour",
        "identifierName": "Structural works",
        "vatComplexTypeHint": None,
        "esmStatus": None,
        "confirmedAnswer": None,
        "esmInvoiceCtx": False,
        "saiInvoiceCtx": False,
    }

    print("Classifying line item...")
    print(f"  Line: {item['lineText']}")
    print(f"  Net:  £{item['netAmount']}  VAT charged: £{item['vatCharged']}")
    print(f"  Route: {context['claimantRoute']}")
    print()

    result = check_line_item(context, item)
    data = result["data"]
    outcome = data["outcome"]
    rule = data["rule"]

    print("=== Classification result ===")
    print(f"  Claim route:      {outcome['claimRoute']}")
    print(f"  Reclaim amount:   £{data['reclaimAmount']}")
    print(f"  Rule fired:       {data['firedRuleId']}")
    print(f"  Rule label:       {rule['label']}")
    print(f"  HMRC reference:   {rule['noticeRef']}")
    print()
    print(f"  Explanation: {rule['explanation']}")
    print()

    # Suggested action based on claimRoute
    claim_route = outcome["claimRoute"]
    if claim_route in ("hmrc_refund", "full_hmrc_refund"):
        print("  ACTION: Include in your HMRC VAT431 claim form.")
    elif claim_route in ("zero_at_source", "reduced_at_source"):
        print("  ACTION: No action needed — correctly rated at source.")
    elif claim_route == "supplier_correction":
        print("  ACTION: Request a corrected invoice from your supplier.")
    elif claim_route in ("not_reclaimable", "input_tax_blocked"):
        print("  ACTION: This VAT cannot be reclaimed.")
    elif claim_route == "input_tax":
        print("  ACTION: Include on your periodic VAT return.")
    elif claim_route == "pending_complex_answer":
        print("  ACTION: A complex-VAT question must be answered before this can be classified.")
    else:
        print(f"  ACTION: Review required (claimRoute: {claim_route})")


if __name__ == "__main__":
    main()
