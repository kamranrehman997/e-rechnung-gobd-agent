import sys
from pathlib import Path

from archive_invoice import archive_invoice
from read_invoice import check_tax_math, read_invoice


def process_invoice(path: Path) -> None:
    """Archive an invoice first, then read it and check the tax math."""
    # 1. Archive first, so the original is preserved before anything else happens
    archive_invoice(path)

    # 2. Read the key fields
    invoice = read_invoice(path)

    print()
    print(f"Invoice number:   {invoice['invoice_number']}")
    print(f"Issue date:       {invoice['issue_date']}")
    print(f"Buyer reference:  {invoice['buyer_reference']}")
    print(f"Net:              {invoice['net']} EUR")
    print(f"VAT:              {invoice['vat']} EUR")
    print(f"Gross:            {invoice['gross']} EUR")

    # 3. Check the math
    if check_tax_math(invoice):
        print("Tax math check:   PASS")
    else:
        print("Tax math check:   FAIL")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 src/process_invoice.py <invoice-file>")
        sys.exit(1)
    process_invoice(Path(sys.argv[1]))