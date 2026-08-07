/**
 * VATBuild API — basic_query.js
 *
 * Classify a single UK construction invoice line item against HMRC Notice 708 rules.
 *
 * Prerequisites: Node.js 18+ (uses the built-in fetch API — no dependencies required)
 *
 * Usage:
 *   node basic_query.js
 *
 * No API key required — POST /api/v1/check-line-item is a public endpoint.
 */

const BASE_URL = "https://api.vatbuild.com";

/**
 * Classify a single invoice line item.
 *
 * @param {object} context - Project context
 * @param {string} context.claimantRoute - VAT scheme (e.g. "self_build_431nb")
 * @param {string} [context.newDwelling] - "yes" or "no"
 * @param {string} [context.buildingType] - e.g. "barn conversion"
 * @param {string} [context.projectType] - e.g. "New build dwelling"
 *
 * @param {object} item - Invoice line item
 * @param {string} item.lineText - Invoice line description
 * @param {string} item.netAmount - Net amount as decimal string (e.g. "5000.00")
 * @param {string} item.vatCharged - VAT charged as decimal string (e.g. "250.00")
 * @param {string|null} [item.supplyType] - "labour", "materials", "subcontractor", etc.
 * @param {string|null} [item.identifierName] - Work category from VATBuild taxonomy
 * @param {string|null} [item.vatComplexTypeHint] - e.g. "esm_install", "scaffolding"
 * @param {boolean|string|null} [item.confirmedAnswer] - Resolves pending_complex_answer
 * @param {boolean} [item.esmInvoiceCtx] - Invoice-level ESM context flag
 * @param {boolean} [item.saiInvoiceCtx] - Invoice-level supply-and-install context flag
 *
 * @returns {Promise<object>} Parsed API data (the .data field of the response)
 */
async function checkLineItem(context, item) {
  const response = await fetch(`${BASE_URL}/api/v1/check-line-item`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      context,
      item: {
        lineText: item.lineText ?? "",
        netAmount: item.netAmount ?? "0",
        vatCharged: item.vatCharged ?? "0",
        supplyType: item.supplyType ?? null,
        identifierName: item.identifierName ?? null,
        vatComplexTypeHint: item.vatComplexTypeHint ?? null,
        esmStatus: item.esmStatus ?? null,
        relation: item.relation ?? null,
        confirmedAnswer: item.confirmedAnswer ?? null,
        esmInvoiceCtx: item.esmInvoiceCtx ?? false,
        saiInvoiceCtx: item.saiInvoiceCtx ?? false,
      },
    }),
  });

  if (response.status === 429) {
    const retryAfter = response.headers.get("Retry-After") ?? "5";
    throw new Error(
      `Rate limited. Retry after ${retryAfter} seconds. (HTTP 429)`
    );
  }

  if (!response.ok) {
    throw new Error(`HTTP error ${response.status}: ${response.statusText}`);
  }

  const result = await response.json();

  if (!result.ok) {
    const { code, message } = result.error ?? {};
    throw new Error(`API error ${code}: ${message}`);
  }

  return result.data;
}

/** Return a plain-English action string for a given claimRoute */
function actionForClaimRoute(claimRoute) {
  const actions = {
    hmrc_refund: "Include in your HMRC VAT431 claim form.",
    full_hmrc_refund: "Include in full in your HMRC VAT431 claim form.",
    zero_at_source: "No action needed — correctly zero-rated at source.",
    reduced_at_source: "No action needed — 5% correctly applied at source.",
    input_tax: "Include on your periodic VAT return.",
    supplier_correction: "Request a corrected invoice from your supplier.",
    undercharged_vat:
      "Notify your supplier — do not claim until a corrected invoice is issued.",
    not_reclaimable: "This VAT cannot be reclaimed.",
    input_tax_blocked: "Input tax is blocked — cannot be reclaimed.",
    split_required: "Apportion this line item before claiming.",
    esm_zero_rate: "Qualifying ESM installation — zero-rated.",
    reverse_charge_cis: "Apply domestic reverse charge under CIS rules.", // stored-only: not returned by check_line_item or route_line_item
    pending_complex_answer:
      "A complex-VAT confirmation question must be answered before this can be classified.",
    outside_scope: "Outside the scope of UK VAT — no action needed.",
  };
  return actions[claimRoute] ?? `Review required (claimRoute: ${claimRoute})`;
}

async function main() {
  const context = {
    claimantRoute: "self_build_431nb",
    newDwelling: "yes",
    projectType: "New build dwelling",
  };

  const item = {
    lineText: "Structural brickwork and blockwork",
    netAmount: "5000.00",
    vatCharged: "0.00",
    supplyType: "labour",
    identifierName: "Structural works",
  };

  console.log("Classifying line item...");
  console.log(`  Line:  ${item.lineText}`);
  console.log(`  Net:   £${item.netAmount}   VAT charged: £${item.vatCharged}`);
  console.log(`  Route: ${context.claimantRoute}`);
  console.log();

  const data = await checkLineItem(context, item);
  const { outcome, reclaimAmount, firedRuleId, rule } = data;

  console.log("=== Classification result ===");
  console.log(`  Claim route:     ${outcome.claimRoute}`);
  console.log(`  Reclaim amount:  £${reclaimAmount}`);
  console.log(`  Rule fired:      ${firedRuleId}`);
  console.log(`  Rule label:      ${rule.label}`);
  console.log(`  HMRC reference:  ${rule.noticeRef}`);
  console.log();
  console.log(`  Explanation: ${rule.explanation}`);
  console.log();
  console.log(`  ACTION: ${actionForClaimRoute(outcome.claimRoute)}`);
}

main().catch((err) => {
  console.error("Error:", err.message);
  process.exit(1);
});
