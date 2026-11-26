import json
from collections import Counter

from audit_log import LOG_FILE

STATUSES = ["MATCHED", "PRICE_VARIANCE", "NO_PO", "VALIDATION_FAILED"]


def main() -> None:
    if not LOG_FILE.exists():
        print("No audit log found. Run audit_log.py on an invoice first.")
        return

    entries = [json.loads(line) for line in LOG_FILE.read_text(encoding="utf-8").splitlines()]
    counts = Counter(e["status"] for e in entries)

    print(f"Audit report: {len(entries)} checks recorded")
    print()
    for status in STATUSES:
        print(f"{status:<18} {counts.get(status, 0)}")

    print()
    print("Details:")
    for e in entries:
        print(f"{e['timestamp']}  {e['invoice_number']:<14} {e['status']:<18} {e['reason']}")


if __name__ == "__main__":
    main()