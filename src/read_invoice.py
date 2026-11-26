from decimal import Decimal
from pathlib import Path

from lxml import etree

# XML namespaces: these tell lxml which "vocabulary" each tag belongs to
NS = {
    "cbc": "urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
    "cac": "urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2",
}


def read_text(root, xpath: str) -> str:
    """Return the text of the first element matching the XPath, or raise if missing."""
    matches = root.xpath(xpath, namespaces=NS)
    if not matches:
        raise ValueError(f"Missing field: {xpath}")
    return matches[0].text.strip()


def read_invoice(path: Path) -> dict:
    """Read the key fields from a UBL invoice XML file."""
    tree = etree.parse(str(path))
    root = tree.getroot()

    return {
        "invoice_number": read_text(root, "/*/cbc:ID"),
        "issue_date": read_text(root, "/*/cbc:IssueDate"),
        "buyer_reference": read_text(root, "/*/cbc:BuyerReference"),
        "net": Decimal(read_text(root, "/*/cac:LegalMonetaryTotal/cbc:TaxExclusiveAmount")),
        "vat": Decimal(read_text(root, "/*/cac:TaxTotal/cbc:TaxAmount")),
        "gross": Decimal(read_text(root, "/*/cac:LegalMonetaryTotal/cbc:TaxInclusiveAmount")),
    }


def check_tax_math(invoice: dict) -> bool:
    """Return True if net + VAT equals the gross total."""
    return invoice["net"] + invoice["vat"] == invoice["gross"]


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python3 src/read_invoice.py <invoice-file>")
        sys.exit(1)

    invoice = read_invoice(Path(sys.argv[1]))

    print(f"Invoice number:   {invoice['invoice_number']}")
    print(f"Issue date:       {invoice['issue_date']}")
    print(f"Buyer reference:  {invoice['buyer_reference']}")
    print(f"Net:              {invoice['net']} EUR")
    print(f"VAT:              {invoice['vat']} EUR")
    print(f"Gross:            {invoice['gross']} EUR")

    if check_tax_math(invoice):
        print("Tax math check:   PASS (net + VAT = gross)")
    else:
        print("Tax math check:   FAIL (net + VAT != gross)")