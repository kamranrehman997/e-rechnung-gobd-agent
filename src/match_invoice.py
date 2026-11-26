import json
import sys
from decimal import Decimal
from pathlib import Path

from read_invoice import read_invoice

PO_FILE = Path("data/purchase_orders.json")


def load_purchase_orders() -> list[dict]:
    """Load all purchase orders from the JSON file."""
    with PO_FILE.open(encoding="utf-8") as f:
        return json.load(f)


def match_invoice(invoice_path: Path) -> None:
    """Compare an invoice against purchase orders and report the result."""
    invoice = read_invoice(invoice_path)
    orders = load_purchase_orders()

    # Step 1: find orders for the same buyer reference
    candidates = [
        po for po in orders
        if po["buyer_reference"] == invoice["buyer_reference"]
    ]

    if not candidates:
        print("Result: MISMATCH")
        print(f"Reason: no purchase order found for buyer reference {invoice['buyer_reference']}")
        return

    # Step 2: look for a candidate whose net total equals the invoice's net total.
    # Decimal comparison means "1000" and "1000.00" are treated as equal.
    for po in candidates:
        if Decimal(po["net_total"]) == invoice["net"]:
            print("Result: MATCHED")
            print(f"Invoice {invoice['invoice_number']} matches {po['po_number']}")
            print(f"Net total: {invoice['net']} EUR")
            return

    # Step 3: nothing agreed, so explain against the first candidate
    po = candidates[0]
    difference = invoice["net"] - Decimal(po["net_total"])
    print("Result: MISMATCH")
    print(f"Invoice {invoice['invoice_number']} net total is {invoice['net']} EUR")
    print(f"Purchase order {po['po_number']} expects {po['net_total']} EUR")
    print(f"Difference: {difference} EUR")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 src/match_invoice.py <invoice-file>")
        sys.exit(1)
    match_invoice(Path(sys.argv[1]))