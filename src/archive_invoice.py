import hashlib
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ARCHIVE_DIR = Path("archive")


def sha256_of(path: Path) -> str:
    """Return the SHA-256 fingerprint of a file as a hex string."""
    digest = hashlib.sha256()
    with path.open("rb") as f:
        # Read in chunks so large files don't fill up memory
        for chunk in iter(lambda: f.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def archive_invoice(source: Path) -> Path:
    """Copy an invoice into the archive without changing it."""
    if not source.exists():
        raise FileNotFoundError(f"No such file: {source}")

    fingerprint = sha256_of(source)

    # If any archived file already has this fingerprint, it's a duplicate
    for existing in ARCHIVE_DIR.iterdir():
        if existing.is_file() and sha256_of(existing) == fingerprint:
            print(f"Already archived: {existing}")
            return existing

    received_at = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = ARCHIVE_DIR / f"{received_at}_{fingerprint[:12]}_{source.name}"

    shutil.copy2(source, target)
    print(f"Archived: {target}")
    print(f"SHA-256:  {fingerprint}")
    return target


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python src/archive_invoice.py <invoice-file>")
        sys.exit(1)
    archive_invoice(Path(sys.argv[1]))