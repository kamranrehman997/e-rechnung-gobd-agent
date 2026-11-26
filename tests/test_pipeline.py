from pathlib import Path

import pytest

from archive_invoice import sha256_of
from read_invoice import check_tax_math, read_invoice
from reconcile import reconcile

# A minimal invoice template. Tests fill in only the values they care about.
INVOICE_TEMPLATE = """<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"
         xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"
         xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:ID>{number}</cbc:ID>
  <cbc:IssueDate>2026-11-20</cbc:IssueDate>
  <cbc:BuyerReference>{buyer}</cbc:BuyerReference>
  <cac:TaxTotal>
    <cbc:TaxAmount currencyID="EUR">{vat}</cbc:TaxAmount>
  </cac:TaxTotal>
  <cac:LegalMonetaryTotal>
    <cbc:TaxExclusiveAmount currencyID="EUR">{net}</cbc:TaxExclusiveAmount>
    <cbc:TaxInclusiveAmount currencyID="EUR">{gross}</cbc:TaxInclusiveAmount>
  </cac:LegalMonetaryTotal>
</Invoice>
"""


def make_invoice(tmp_path: Path, *, number="RE-TEST-1", buyer="04011000-12345-67",
                 net="1000.00", vat="190.00", gross="1190.00") -> Path:
    """Write a test invoice to a temporary folder and return its path."""
    path = tmp_path / "invoice.xml"
    path.write_text(
        INVOICE_TEMPLATE.format(number=number, buyer=buyer, net=net, vat=vat, gross=gross),
        encoding="utf-8",
    )
    return path


# --- Reconciliation statuses -------------------------------------------------

def test_matched(tmp_path):
    result = reconcile(make_invoice(tmp_path))
    assert result["status"] == "MATCHED"


def test_price_variance(tmp_path):
    # Consistent invoice at 1050.00 net, so it passes validation but differs from PO-1001
    invoice = make_invoice(tmp_path, net="1050.00", vat="199.50", gross="1249.50")
    result = reconcile(invoice)
    assert result["status"] == "PRICE_VARIANCE"


def test_no_purchase_order(tmp_path):
    invoice = make_invoice(tmp_path, buyer="04011000-99999-99")
    result = reconcile(invoice)
    assert result["status"] == "NO_PO"


def test_validation_failed_when_math_is_wrong(tmp_path):
    # Net changed but VAT and gross left alone, so the invoice doesn't add up
    invoice = make_invoice(tmp_path, net="1050.00")
    result = reconcile(invoice)
    assert result["status"] == "VALIDATION_FAILED"


def test_validation_runs_before_purchase_order_check(tmp_path):
    # Broken math AND unknown buyer: validation must win, because rule order matters
    invoice = make_invoice(tmp_path, net="1050.00", buyer="04011000-99999-99")
    result = reconcile(invoice)
    assert result["status"] == "VALIDATION_FAILED"


# --- Money and parsing -------------------------------------------------------

def test_decimal_equality_treats_1000_and_1000_00_as_equal(tmp_path):
    # Text comparison would call these different; Decimal does not
    invoice = make_invoice(tmp_path, net="1000", vat="190", gross="1190")
    result = reconcile(invoice)
    assert result["status"] == "MATCHED"


def test_tax_math_passes_for_consistent_invoice(tmp_path):
    invoice = read_invoice(make_invoice(tmp_path))
    assert check_tax_math(invoice)


def test_tax_math_fails_for_inconsistent_invoice(tmp_path):
    invoice = read_invoice(make_invoice(tmp_path, vat="19.00"))
    assert not check_tax_math(invoice)


def test_missing_field_raises_clear_error(tmp_path):
    path = tmp_path / "broken.xml"
    path.write_text('<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2"/>',
                    encoding="utf-8")
    with pytest.raises(ValueError, match="Missing field"):
        read_invoice(path)


# --- Archive fingerprints ----------------------------------------------------

def test_one_byte_change_changes_fingerprint(tmp_path):
    path = make_invoice(tmp_path)
    original = sha256_of(path)

    path.write_text(path.read_text(encoding="utf-8") + " ", encoding="utf-8")
    assert sha256_of(path) != original


def test_same_file_gives_same_fingerprint(tmp_path):
    path = make_invoice(tmp_path)
    assert sha256_of(path) == sha256_of(path)