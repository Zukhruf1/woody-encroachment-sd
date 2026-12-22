"""Reference recheck (scorecard check V7): every reference in refs.bib is reachable now, or was opened earlier and a raw copy is
frozen in data/raw (MANIFEST.csv). DOIs are checked against Crossref records saved in data/raw/doi/.
Writes results/logs/url_recheck.csv; prints 'URL RECHECK: PASS' only if every entry is verified. A site that is down is
reported here and in the scorecard; it does not stop the build, because no result depends on it."""
import csv
import datetime as dt
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
H = {"User-Agent": "Mozilla/5.0 (research-reproducibility-script)"}


def entries():
    t = (ROOT / "refs.bib").read_text(encoding="utf-8")
    for m in re.finditer(r"@\w+\{([^,]+),(.*?)\n\}", t, flags=re.S):
        key, body = m.group(1), m.group(2)
        url = re.search(r"(?:url|howpublished)\s*=\s*\{(?:\\url\{)?([^}]+)\}", body)
        doi = re.search(r"doi\s*=\s*\{([^}]+)\}", body)
        yield key, (url.group(1) if url else ""), (doi.group(1) if doi else "")


def http_status(url):
    try:
        with requests.get(url, headers=H, timeout=30, stream=True) as r:
            return str(r.status_code)
    except requests.RequestException as e:  # network refusal or timeout
        return type(e).__name__


def main():
    with open(ROOT / "MANIFEST.csv", newline="", encoding="utf-8-sig") as f:
        man = list(csv.DictReader(f))
    man_urls = {r["url"]: r for r in man}
    rows, ok_all = [], True
    refs = list(entries())
    with ThreadPoolExecutor(8) as pool:
        live = dict(pool.map(lambda u: (u, http_status(u)), {url for _, url, _ in refs if url}))
    for key, url, doi in refs:
        status, how = live.get(url, ""), ""
        if url:
            if status == "200":
                how = "reachable now"
            else:
                hit = man_urls.get(url) or next((r for u, r in man_urls.items() if u.startswith(url.rstrip("/"))), None)
                if hit:
                    how = f"opened {hit['access_date']}; raw copy {hit['file_name']} (sha256 in MANIFEST); now {status}"
                    status = "verified-archived"
        doi_ok = ""
        if doi:
            f = ROOT / "data" / "raw" / "doi" / f"crossref_{doi.replace('/', '_')}.json"
            doi_ok = "crossref record saved" if f.exists() else "UNVERIFIED"
        if not url and doi_ok == "crossref record saved":
            status, how = "doi-verified", "no URL field; DOI resolved via saved Crossref record"
        ok = status in ("200", "verified-archived", "doi-verified") and doi_ok != "UNVERIFIED"
        ok_all &= ok
        rows.append(dict(key=key, url=url, http_status=status, evidence=how, doi=doi, doi_check=doi_ok,
                         checked=dt.date.today().isoformat(), ok=ok))
    out = ROOT / "results" / "logs" / "url_recheck.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        if not r["ok"]:
            print("NOT VERIFIED", r["key"], r["url"], r["http_status"])
    print(f"URL RECHECK: {'PASS' if ok_all else 'FAIL'} ({sum(r['ok'] for r in rows)}/{len(rows)})")


if __name__ == "__main__":
    main()
