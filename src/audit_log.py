import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from archive_invoice import sha256_of
from reconcile import reconcile

LOG_FILE = Path("logs/audit_log.jsonl")


def last_entry_hash() -> str:
    """Return the fingerprint of the most recent log line, or GENESIS for an empty log."""
    if not LOG_FILE.exists():
        return "GENESIS"
    lines = LOG_FILE.read_text(encoding="utf-8").splitlines()
    if not lines:
        return "GENESIS"
    return hashlib.sha256(lines[-1].encode("utf-8")).hexdigest()


def record(invoice_path: Path) -> dict:
    """Run the reconciliation and append the result to the audit log."""
    result = reconcile(invoice_path)
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "invoice_file": str(invoice_path),
        "file_sha256": sha256_of(invoice_path),
        "invoice_number": result["invoice_number"],
        "status": result["status"],
        "reason": result["reason"],
        "action": result["action"],
        "prev_hash": last_entry_hash(),
    }
    LOG_FILE.parent.mkdir(exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def verify_log() -> bool:
    """Check that every entry points to the correct previous entry."""
    if not LOG_FILE.exists():
        print("No audit log yet.")
        return True

    lines = LOG_FILE.read_text(encoding="utf-8").splitlines()
    expected_prev = "GENESIS"

    for number, line in enumerate(lines, start=1):
        entry = json.loads(line)
        if entry["prev_hash"] != expected_prev:
            print(f"Chain broken at line {number}: the log was changed.")
            return False
        expected_prev = hashlib.sha256(line.encode("utf-8")).hexdigest()

    print(f"Log OK: {len(lines)} entries, chain intact.")
    return True


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--verify":
        sys.exit(0 if verify_log() else 1)

    if len(sys.argv) != 2:
        print("Usage: python3 src/audit_log.py <invoice-file>")
        print("       python3 src/audit_log.py --verify")
        sys.exit(1)

    entry = record(Path(sys.argv[1]))
    print(f"Logged: {entry['invoice_number']} -> {entry['status']}")