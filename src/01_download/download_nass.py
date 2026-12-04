"""NASS Quick Stats API pulls (data dictionary D7, D14, D15, D16). Key read from .env (NASS_API_KEY),
never printed, never written to MANIFEST (the manifest URL omits the key).
Each pull is saved unmodified as returned by the API (format=CSV)."""
import urllib.parse

import requests
from dotenv import dotenv_values

from dl import RAW, ROOT, record

KEY = dotenv_values(ROOT / ".env").get("NASS_API_KEY")
if not KEY:
    raise SystemExit("FAIL: NASS_API_KEY missing from .env")
API = "https://quickstats.nass.usda.gov/api/"
TERMS = "USDA NASS Quick Stats; US federal public data"

PULLS = []
for yr in ("2017", "2022"):
    for com in ("PRACTICES", "AG LAND", "FARM OPERATIONS", "PRODUCERS", "CATTLE"):
        for lvl in ("COUNTY", "STATE"):
            PULLS.append((f"census_{yr}_{com.replace(' ', '_').lower()}_{lvl.lower()}.csv",
                          dict(source_desc="CENSUS", state_alpha="SD", year=yr, commodity_desc=com,
                               agg_level_desc=lvl, sector_desc=None)))
for lvl in ("COUNTY", "AGRICULTURAL DISTRICT", "STATE"):
    PULLS.append((f"survey_rent_{lvl.replace(' ', '_').lower()}.csv",
                  dict(source_desc="SURVEY", state_alpha="SD", commodity_desc="RENT", agg_level_desc=lvl)))


def main():
    out_dir = RAW / "nass"
    out_dir.mkdir(parents=True, exist_ok=True)
    for fname, q in PULLS:
        q = {k: v for k, v in q.items() if v is not None}
        out = out_dir / fname
        if out.exists():
            print("exists", fname)
            continue
        c = requests.get(API + "get_counts/", params=dict(key=KEY, **q), timeout=120)
        c.raise_for_status()
        n = int(c.json()["count"])
        if n == 0:
            raise SystemExit(f"FAIL zero rows for {q}")
        if n > 50000:
            raise SystemExit(f"FAIL {n} rows exceeds API limit for {q}; split the query")
        r = requests.get(API + "api_GET/", params=dict(key=KEY, format="CSV", **q), timeout=600)
        r.raise_for_status()
        out.write_bytes(r.content)
        url = API + "api_GET/?" + urllib.parse.urlencode(dict(key="<NASS_API_KEY>", format="CSV", **q))
        record("nass", url, out, TERMS, method="Quick Stats API api_GET (key redacted)")
        print(f"OK {fname}: {n} rows")


if __name__ == "__main__":
    main()
