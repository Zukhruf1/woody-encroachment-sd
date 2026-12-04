"""Shared download helper: saves to data/raw/<source>/, never overwrites silently,
records source, exact URL, access date, file name, sha256, terms note in MANIFEST.csv."""
from __future__ import annotations

import csv
import datetime as dt
import hashlib
import os
import stat
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "MANIFEST.csv"
FIELDS = ["source", "url", "access_date", "file_name", "sha256", "terms_note", "method"]
UA = {"User-Agent": "Mozilla/5.0 (research-reproducibility-script)"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_manifest() -> list[dict]:
    if not MANIFEST.exists():
        return []
    with open(MANIFEST, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def record(source: str, url: str, path: Path, terms: str, method: str = "python requests") -> dict:
    """Add/replace the manifest row for this file (keyed on file_name)."""
    rel = path.relative_to(ROOT).as_posix()
    rows = [r for r in read_manifest() if r["file_name"] != rel]
    row = dict(source=source, url=url, access_date=dt.date.today().isoformat(),
               file_name=rel, sha256=sha256(path), terms_note=terms, method=method)
    rows.append(row)
    rows.sort(key=lambda r: (r["source"], r["file_name"]))
    with open(MANIFEST, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    # freeze raw file: read-only
    os.chmod(path, stat.S_IREAD | stat.S_IRGRP | stat.S_IROTH)
    return row


def fetch(source: str, url: str, fname: str, terms: str, *, timeout: int = 300,
          params: dict | None = None, force: bool = False, url_for_manifest: str | None = None) -> Path:
    out_dir = RAW / source
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / fname
    if out.exists() and not force:
        return out
    if out.exists():
        os.chmod(out, stat.S_IWRITE | stat.S_IREAD)
    tmp = out.with_suffix(out.suffix + ".part")
    with requests.get(url, params=params, headers=UA, stream=True, timeout=timeout) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    tmp.replace(out)
    record(source, url_for_manifest or url, out, terms)
    return out
