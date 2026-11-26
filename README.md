# E-Rechnung & GoBD Reconciliation Agent

A prototype that processes German B2B invoices in the formats required by the
E-Rechnung rules (XRechnung and ZUGFeRD), archives them in a GoBD-oriented way,
checks them against purchase orders, and records every decision in a
tamper-evident audit log.

> **Status:** Early prototype for learning and demonstration. It is not a
> certified compliance tool and does not give tax advice. A tax advisor or the
> managing director makes the final decision.

## What the project does

For each incoming invoice, the system:

1. **Archives** an untouched copy, identified by its SHA-256 fingerprint.
2. **Reads** the key fields: invoice number, date, buyer reference, net, VAT, and gross.
3. **Checks the tax math**: net + VAT must equal gross.
4. **Matches** the invoice against purchase orders by buyer reference and net total.
5. **Assigns one status**: `MATCHED`, `PRICE_VARIANCE`, `NO_PO`, or `VALIDATION_FAILED`.
6. **Suggests an action** for each status, and explains the result in plain English.
7. **Logs** every check in an append-only, hash-linked audit log.

## Project structure

```
e-rechnung-gobd-agent/
├── archive/                  # Untouched copies of invoices (not in git)
├── data/
│   ├── incoming/             # Invoices received (not in git)
│   └── purchase_orders.json  # Test purchase orders
├── logs/                     # Audit log (not in git)
├── src/
│   ├── archive_invoice.py    # Stage 2: fingerprint and archive
│   ├── read_invoice.py       # Stage 3: read fields, check tax math
│   ├── process_invoice.py    # Stage 3: archive, read, and check in one command
│   ├── match_invoice.py      # Stage 4: match against purchase orders
│   ├── reconcile.py          # Stage 5: status, reason, and action
│   ├── explain_result.py     # Stage 5: plain-English explanation with Claude
│   ├── audit_log.py          # Stage 6: hash-linked audit log
│   └── report.py             # Stage 6: summary report
├── .gitignore
└── README.md
```

## Setup

Requires Python 3.10 or newer, on Linux or WSL (Ubuntu).

```bash
cd ~/e-rechnung-gobd-agent
python3 -m venv .venv
source .venv/bin/activate
pip install lxml factur-x pydantic anthropic
```

To use the explanation step, set your Anthropic API key as an environment
variable. Never put the key in code or in the repository:

```bash
echo 'export ANTHROPIC_API_KEY="your-key-here"' >> ~/.bashrc
source ~/.bashrc
```

## Usage

Run each command from the project root with the virtual environment active.

```bash
# Archive, read, and check the math of one invoice
python3 src/process_invoice.py data/incoming/sample_invoice.xml

# Match against purchase orders
python3 src/match_invoice.py data/incoming/sample_invoice.xml

# Get a status, reason, and action
python3 src/reconcile.py data/incoming/sample_invoice.xml

# Get a plain-English explanation (needs ANTHROPIC_API_KEY)
python3 src/explain_result.py data/incoming/mismatch_invoice.xml

# Record a check in the audit log
python3 src/audit_log.py data/incoming/sample_invoice.xml

# Verify the audit log has not been altered
python3 src/audit_log.py --verify

# Summary of all recorded checks
python3 src/report.py
```

## Test cases

The project uses small invoice variants to exercise each status:

| File | Expected status |
|---|---|
| `sample_invoice.xml` | `MATCHED` |
| `mismatch_invoice.xml` (net 1050.00, consistent) | `PRICE_VARIANCE` |
| `no_po_invoice.xml` (unknown buyer reference) | `NO_PO` |
| Invoice where net + VAT ≠ gross | `VALIDATION_FAILED` |

## Design principles

- **Deterministic where the law requires it.** Tax math, matching, and status
  decisions are plain code that gives the same answer every time.
- **The LLM explains, it does not decide.** Claude receives the result and
  writes an explanation. It cannot change the status, amounts, or action.
- **Originals are never modified.** Incoming files are copied and fingerprinted
  before anything else happens.
- **Tamper-evident, not tamper-proof.** Each audit log entry stores the hash of
  the previous one, so edits are detectable. Real deployments also need an
  external anchor for the latest hash.

## Known limitations

- Reads only a simplified UBL XML format. Real XRechnung and ZUGFeRD files
  need extraction from PDFs and full validation.
- Official validation with the KoSIT validator is not yet connected.
- Matches on net total only. Quantities, unit prices, and line items are not checked.
- Only the first candidate purchase order is explained when nothing matches.
- Purchase orders come from a hand-written JSON file.
- Single-file processing only. No batch mode yet.

## Roadmap

1. Batch processing of `data/incoming/`
2. ZUGFeRD and XRechnung extraction and official validation
3. Line-item and quantity matching
4. Simple web dashboard (FastAPI)
5. Purchase order import from real systems
6. External anchoring of the audit log hash

## Legal note

This prototype supports technical pre-validation and reconciliation. It does
not provide tax advice and is not certified as GoBD-compliant. Anyone deploying
it for real invoices must review the legal requirements, including data
protection (GDPR/DSGVO) and a data processing agreement with each client.
