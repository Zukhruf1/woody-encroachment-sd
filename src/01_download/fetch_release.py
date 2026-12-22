"""Download the large data files from the project's GitHub Release, check each zip's sha256 against RELEASE_FILES.csv,
unzip into the project root (zips keep the data/raw/... layout), then run check_sources.py so every raw file matches
its sha256 in MANIFEST.csv.

Usage:
  python src/01_download/fetch_release.py                 # per-source zips from the Release
  python src/01_download/fetch_release.py --all           # the single data_all_raw.zip instead
  python src/01_download/fetch_release.py --local <dir>   # use zips already on disk (same checks)
Release location: environment variable WOODY_RELEASE_URL, or the first line of release_url.txt
(e.g. https://github.com/<owner>/<repo>/releases/download/<tag>)."""
import argparse
import csv
import hashlib
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
PER_SOURCE = ["data_rap.zip", "data_nlcd.zip", "data_landfire.zip", "data_tiger.zip", "data_nrcs_fa.zip",
              "data_nrcs_payment.zip", "data_clean_rasters.zip"]


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""):
            h.update(c)
    return h.hexdigest()


def base_url():
    u = os.environ.get("WOODY_RELEASE_URL")
    if not u and (ROOT / "release_url.txt").exists():
        u = (ROOT / "release_url.txt").read_text(encoding="utf-8").splitlines()[0].strip()
    if not u:
        raise SystemExit("Set WOODY_RELEASE_URL or create release_url.txt with the Release download URL.")
    return u.rstrip("/")


def download(url, dest, size, tries=20):
    """Download url to dest. A dropped connection resumes where it stopped, also after a restart of the script."""
    tmp = dest.with_suffix(".part")
    for _ in range(tries):
        have = tmp.stat().st_size if tmp.exists() else 0
        if have >= size:
            break
        try:
            with requests.get(url, stream=True, timeout=60, headers={"Range": f"bytes={have}-"}) as r:
                r.raise_for_status()
                with open(tmp, "ab" if r.status_code == 206 else "wb") as f:
                    for c in r.iter_content(1 << 20):
                        f.write(c)
        except requests.RequestException as e:
            print(f"  connection lost at {tmp.stat().st_size if tmp.exists() else 0:,} of {size:,} bytes "
                  f"({type(e).__name__}); resuming", flush=True)
            time.sleep(5)
    else:
        raise SystemExit(f"FAIL could not download {url}; run the command again to resume")
    tmp.replace(dest)


def safe_extract(z, root):
    with zipfile.ZipFile(z) as zf:
        for m in zf.infolist():
            target = (root / m.filename).resolve()
            if root.resolve() not in target.parents or not m.filename.startswith("data/"):
                raise SystemExit(f"FAIL unsafe path in {z.name}: {m.filename}")
        zf.extractall(root)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--local", type=Path)
    a = ap.parse_args()
    check = [sys.executable, str(ROOT / "src" / "01_download" / "check_sources.py")]
    if (ROOT / "data/clean/bps_class_nlcdgrid.tif").exists() and subprocess.run(check, cwd=ROOT, capture_output=True).returncode == 0:
        print("OK all data files are in place and match their sha256; nothing to download")
        return
    with open(ROOT / "RELEASE_FILES.csv", newline="", encoding="utf-8") as f:
        meta = {r["zip"]: r for r in csv.DictReader(f)}
    names = ["data_all_raw.zip", "data_clean_rasters.zip"] if a.all else PER_SOURCE
    cache = a.local or (ROOT / "release_zips")
    cache.mkdir(exist_ok=True)
    for n in names:
        z = cache / n
        if not z.exists():
            if a.local:
                raise SystemExit(f"FAIL {n} not found in {a.local}")
            print(f"downloading {n} ({int(meta[n]['size_bytes']) / 1e6:,.0f} MB)", flush=True)
            download(f"{base_url()}/{n}", z, int(meta[n]["size_bytes"]))
        got = sha256(z)
        if got != meta[n]["sha256"]:
            if not a.local:
                z.unlink()  # so that the next run downloads it again
            raise SystemExit(f"FAIL sha256 mismatch for {n}: {got} != {meta[n]['sha256']}")
        safe_extract(z, ROOT)
        print(f"OK {n}: sha256 verified, {meta[n]['n_files']} files extracted")
    sys.exit(subprocess.run(check, cwd=ROOT).returncode)


if __name__ == "__main__":
    main()
