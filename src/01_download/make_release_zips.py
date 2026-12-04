"""Build the GitHub Release data zips (one per large source, plus one with all of data/raw).

Usage: python src/01_download/make_release_zips.py --out <zip folder> [--src <project folder, default: this project>]
Paths inside each zip keep the project layout (data/raw/..., data/clean/...), so unzipping into the project root puts
every file where the code expects it. Writes RELEASE_FILES.csv (zip, size, sha256, files) in the project root."""
import argparse
import csv
import hashlib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GROUPS = {
    "data_rap.zip": ["data/raw/rap/*.tif"],
    "data_nlcd.zip": ["data/raw/nlcd/*.tif"],
    "data_landfire.zip": ["data/raw/landfire/*"],
    "data_tiger.zip": ["data/raw/tiger/*.zip"],
    "data_nrcs_fa.zip": ["data/raw/nrcs_fa/*.zip"],
    "data_nrcs_payment.zip": ["data/raw/nrcs_payment/sd_eqip1_payment_schedule_results.html"],
    "data_clean_rasters.zip": ["data/clean/*.tif"],
}
MAX_BYTES = 2 * 1024 ** 3  # GitHub Release asset limit


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""):
            h.update(c)
    return h.hexdigest()


def build(name, files, src, out):
    z = out / name
    with zipfile.ZipFile(z, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as zf:
        for p in files:
            rel = p.relative_to(src).as_posix()
            if rel.endswith((".part", ".part.tif")):
                continue  # interrupted downloads
            zf.write(p, rel)
    with zipfile.ZipFile(z) as zf:
        names = zf.namelist()
    size = z.stat().st_size
    if size >= MAX_BYTES:
        raise SystemExit(f"FAIL {name}: {size} bytes >= 2 GB")
    return dict(zip=name, size_bytes=size, sha256=sha256(z), n_files=len(names), files=";".join(names))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=ROOT)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, pats in GROUPS.items():
        files = sorted(p for pat in pats for p in a.src.glob(pat) if p.is_file())
        rows.append(build(name, files, a.src, a.out))
        print(f"OK {name}: {rows[-1]['n_files']} files, {rows[-1]['size_bytes'] / 1e6:,.1f} MB")
    allraw = sorted(p for p in (a.src / "data" / "raw").rglob("*") if p.is_file())
    rows.append(build("data_all_raw.zip", allraw, a.src, a.out))
    print(f"OK data_all_raw.zip: {rows[-1]['n_files']} files, {rows[-1]['size_bytes'] / 1e6:,.1f} MB")
    with open(ROOT / "RELEASE_FILES.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["zip", "size_bytes", "sha256", "n_files", "files"])
        w.writeheader()
        w.writerows(rows)
    print("OK RELEASE_FILES.csv written")


if __name__ == "__main__":
    main()
