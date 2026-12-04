"""Register files captured through the browser (NRCS pages block scripted clients, so these were saved from a browser).
1) decode base64 payloads fetched by the Playwright page (JSON {url: {status, type, b64}}) into data/raw/<source>/;
2) record payment-schedule / practice-scenario captures already written to data/raw/nrcs_payment/.
Every file gets a MANIFEST row with method = browser capture and the exact steps."""
import base64
import json
import sys
from pathlib import Path

from dl import RAW, record

TERMS = "US federal government work; public domain (17 USC 105)"
DEST = {
    "SD_GPGI_Map.jpg": ("gpgi", "SD_GPGI_Map.jpg"),
    "Determining%20Carry%20Capacity%20and%20Stocking%20Rates%20_ND.pdf": ("params", "NRCS_ND_carrying_capacity.pdf"),
}
PAYMENT_STEPS = ("Playwright browser on https://www.nrcs.usda.gov/getting-assistance/payment-schedules: "
                 "report type '{rt}', State = South Dakota{extra}, Search; results region saved on 2026-11-26 "
                 "(fiscal year not displayed by the tool)")


def main(json_path=None):
    if json_path:
        payload = json.loads(Path(json_path).read_text(encoding="utf-8"))
        if isinstance(payload, str):
            payload = json.loads(payload)
        for url, v in payload.items():
            key = url.rsplit("/", 1)[-1]
            src, fn = DEST[key]
            if v.get("status") != 200:
                raise SystemExit(f"FAIL {url}: {v}")
            out = RAW / src / fn
            out.parent.mkdir(parents=True, exist_ok=True)
            if not out.exists():
                out.write_bytes(base64.b64decode(v["b64"]))
                record(src, url, out, TERMS, method="Playwright browser fetch (nrcs.usda.gov times out for scripted clients)")
            print("OK", src, fn, out.stat().st_size)
    caps = [
        ("sd_eqip1_payment_schedule_results.html", "Payment Schedules", ", County = Hughes, Payment Schedule Name = South Dakota EQIP-1"),
        ("sd_practice_scenarios_314.txt", "Practice Scenarios", ", Practice = 314 - Brush Management"),
        ("sd_practice_scenarios_338.txt", "Practice Scenarios", ", Practice = 338 - Prescribed Burning"),
    ]
    news = RAW / "gpgi" / "nrcs_gpgi_news_2024.html"
    if news.exists():
        record("gpgi", "https://www.nrcs.usda.gov/news/nrcs-announces-application-date-for-great-plains-grassland-initiative", news,
               TERMS, method="Playwright browser capture of the page HTML (JSON-encoded string), 2026-11-28")
        print("OK registered", news.name)
    for fn, rt, extra in caps:
        p = RAW / "nrcs_payment" / fn
        if p.exists():
            record("nrcs_payment", "https://www.nrcs.usda.gov/getting-assistance/payment-schedules", p, TERMS,
                   method=PAYMENT_STEPS.format(rt=rt, extra=extra))
            print("OK registered", fn)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
