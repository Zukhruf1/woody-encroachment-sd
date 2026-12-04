"""check_sources: fail loudly on any missing or changed raw file.
1) every MANIFEST.csv row: file exists and sha256 matches;
2) every required source (D1–D16 + supporting) has at least the expected files in MANIFEST.
Prints 'CHECK SOURCES: PASS' only if both hold; exits 1 otherwise."""
import csv
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = {  # source → minimum number of manifest files
    "rap": 7, "wlfw": 2, "wlfw/county": 66, "tiger": 1, "nlcd": 16, "nass": 23, "sdsu": 1, "nrcs_fa": 2,
    "nrcs_payment": 3, "gpgi": 2, "doi": 2, "bea": 2, "landfire": 17, "params": 3, "nass_docs": 1,
}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def main():
    with open(ROOT / "MANIFEST.csv", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    errors = []
    counts = {}
    for r in rows:
        counts[r["source"]] = counts.get(r["source"], 0) + 1
        p = ROOT / r["file_name"]
        if not p.exists():
            errors.append(f"MISSING {r['file_name']}")
        elif sha256(p) != r["sha256"]:
            errors.append(f"CHANGED {r['file_name']}")
        for k in ("url", "access_date", "terms_note"):
            if not r.get(k):
                errors.append(f"manifest field {k} empty for {r['file_name']}")
    for src, n in REQUIRED.items():
        if counts.get(src, 0) < n:
            errors.append(f"source {src}: {counts.get(src, 0)} files in manifest, expected ≥ {n}")
    for e in errors:
        print("FAIL", e)
    if errors:
        sys.exit(1)
    print(f"CHECK SOURCES: PASS ({len(rows)} files, {len(counts)} sources)")


if __name__ == "__main__":
    main()
