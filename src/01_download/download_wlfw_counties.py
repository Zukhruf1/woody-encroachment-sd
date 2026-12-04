"""Data dictionary D3: download each SD county's WLFW data table. County directory names are read from
the frozen state page's map markers (window.open("./<Dir>/index.html"))."""
import re

from dl import RAW, fetch

state_html = (RAW / "wlfw" / "wlfw_sd_index.html").read_text(encoding="utf-8")
dirs = sorted(set(re.findall(r'window\.open\(\\+"\./([A-Za-z]+)/index\.html', state_html)))
print("county dirs found:", len(dirs))
if len(dirs) != 66:
    raise SystemExit(f"FAIL expected 66 county dirs, got {len(dirs)}: {dirs}")
for d in dirs:
    url = f"https://wlfw.org/yieldgap/SouthDakota/{d}/data.csv"
    p = fetch("wlfw/county", url, f"{d}_data.csv",
              "WLFW public county data table ('Download the data table used to produce this report')")
print("OK downloaded", len(dirs), "county tables")
