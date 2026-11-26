import sys
from decimal import Decimal
from pathlib import Path

from match_invoice import load_purchase_orders
from read_invoice import check_tax_math, read_invoice

# Each status has a fixed recommended action
ACTIONS = {
    "MATCHED": "Approve for payment.",
    "PRICE_VARIANCE": "Ask the supplier for a corrected invoice or a credit note, or check whether the order was amended.",
    "NO_PO": "Do not pay. Confirm with the buyer whether this order exists.",
    "VALIDATION_FAILED": "Do not pay. Ask the supplier to correct the invoice.",
}


def reconcile(invoice_path: Path) -> dict:
    """Return a status, a reason, and a suggested action for an invoice."""
    invoice = read_invoice(invoice_path)

    # Rule 1: the invoice must be internally consistent
    if not check_tax_math(invoice):
        return {
            "invoice_number": invoice["invoice_number"],
            "status": "VALIDATION_FAILED",
            "reason": f"net + VAT does not equal gross ({invoice['net']} + {invoice['vat']} vs {invoice['gross']})",
            "action": ACTIONS["VALIDATION_FAILED"],
        }

    candidates = [
        po for po in load_purchase_orders()
        if po["buyer_reference"] == invoice["buyer_reference"]
    ]

    # Rule 2: an order must exist for this buyer
    if not candidates:
        return {
            "invoice_number": invoice["invoice_number"],
            "status": "NO_PO",
            "reason": f"no purchase order for buyer reference {invoice['buyer_reference']}",
            "action": ACTIONS["NO_PO"],
        }

    # Rule 3: an order must agree on the net total
    for po in candidates:
        if Decimal(po["net_total"]) == invoice["net"]:
            return {
                "invoice_number": invoice["invoice_number"],
                "status": "MATCHED",
                "reason": f"matches {po['po_number']} at {invoice['net']} EUR",
                "action": ACTIONS["MATCHED"],
            }

    # Rule 4: orders exist, but none agree on the amount
    po = candidates[0]
    difference = invoice["net"] - Decimal(po["net_total"])
    return {
        "invoice_number": invoice["invoice_number"],
        "status": "PRICE_VARIANCE",
        "reason": f"invoice is {invoice['net']} EUR, {po['po_number']} expects {po['net_total']} EUR (difference {difference} EUR)",
        "action": ACTIONS["PRICE_VARIANCE"],
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 src/reconcile.py <invoice-file>")
        sys.exit(1)

    result = reconcile(Path(sys.argv[1]))
    print(f"Invoice:  {result['invoice_number']}")
    print(f"Status:   {result['status']}")
    print(f"Reason:   {result['reason']}")
    print(f"Action:   {result['action']}")