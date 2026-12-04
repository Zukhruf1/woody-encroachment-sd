"""clean_nrcs_payment: D10 NRCS South Dakota EQIP payment schedule + practice scenarios (314, 338)
→ data/clean/nrcs_scenarios_314_338.csv (one row per practice × scenario).

Columns: scenario cost per unit (full cost, from the Practice Scenarios report) and the EQIP payment rate per unit
for the regular, HU (historically underserved) and PR (high-priority) rate types (from the Payment Schedule
report 'South Dakota EQIP-1'). Dollar strings are parsed by stripping '$' and ','. Captured 2026-11-26;
the tool does not display a fiscal year (see docs/decisions.md)."""
import html
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN, RAW, log_cleaning  # noqa: E402

SRC = RAW / "nrcs_payment"


def _maybe_json(text: str) -> str:
    t = text.strip()
    return json.loads(t) if t.startswith('"') else t


def money(s: str) -> float:
    return float(s.replace("$", "").replace(",", ""))


def scenarios(practice: str) -> pd.DataFrame:
    t = _maybe_json((SRC / f"sd_practice_scenarios_{practice}.txt").read_text(encoding="utf-8"))
    rows = []
    for b in t.split("Practice Code Name:")[1:]:
        g = lambda pat: re.search(pat, b).group(1).strip()  # noqa: E731
        tot = re.search(r"\nTotal\t(\$[\d,\.]+)\t(\$[\d,\.]+)", b)
        rows.append(dict(practice=int(practice), scenario_number=int(g(r"Scenario Number: (\d+)")),
                         scenario_name=g(r"Scenario Name: (.*)"), scenario_unit=g(r"Scenario Unit: (.*)"),
                         typical_size=float(g(r"Scenario Typical Size: ([\d\.,]+)").replace(",", "")),
                         cost_usd_per_unit=money(tot.group(2)), cost_usd_total_typical=money(tot.group(1)),
                         description=g(r"Scenario Description: (.*)"),
                         before=g(r"Before Situation: (.*)"), after=g(r"After Situation: (.*)")))
    return pd.DataFrame(rows)


def payments() -> pd.DataFrame:
    h = _maybe_json((SRC / "sd_eqip1_payment_schedule_results.html").read_text(encoding="utf-8"))
    trs = re.findall(r"<tr[^>]*>(.*?)</tr>", h, flags=re.S)
    rows = []
    for tr in trs:
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.S)]
        if len(cells) == 7 and cells[2] in ("314", "338"):
            comp = cells[4]
            m = re.match(r"^(HU|PR)-(.*)$", comp)
            rate_type, name = (m.group(1), m.group(2)) if m else ("regular", comp)
            rows.append(dict(practice=int(cells[2]), scenario_name=name, rate_type=rate_type, unit=cells[5],
                             payment_usd_per_unit=money(cells[6]), cost_list=cells[1]))
    p = pd.DataFrame(rows)
    assert not p.duplicated(["practice", "scenario_name", "rate_type"]).any()
    return p.pivot(index=["practice", "scenario_name"], columns="rate_type", values="payment_usd_per_unit") \
            .rename(columns=lambda c: f"payment_usd_per_ac_{c.lower()}").reset_index()


def main():
    sc = pd.concat([scenarios("314"), scenarios("338")], ignore_index=True)
    pay = payments()
    n_in = len(sc)
    m = sc.merge(pay, on=["practice", "scenario_name"], how="outer", indicator=True)
    unmatched = m[m["_merge"] != "both"][["practice", "scenario_name", "_merge"]]
    if len(unmatched):
        print("Unmatched scenario names (reported, kept with NA):\n", unmatched.to_string(index=False))
    m = m.drop(columns="_merge")
    m["payment_share_of_cost_regular"] = m["payment_usd_per_ac_regular"] / m["cost_usd_per_unit"]
    assert m["cost_usd_per_unit"].dropna().ge(0).all()
    assert not m.duplicated(["practice", "scenario_name"]).any()
    m = m.sort_values(["practice", "scenario_name"])
    m.to_csv(CLEAN / "nrcs_scenarios_314_338.csv", index=False)
    log_cleaning("D10_nrcs_payment", rows_in=n_in, rows_out=len(m), recoded=0, flagged=len(unmatched),
                 reason="parsed scenario reports + payment schedule; '$' and ',' stripped; HU/PR rate types pivoted; "
                        "unmatched names kept with NA")
    print(m[["practice", "scenario_name", "cost_usd_per_unit", "payment_usd_per_ac_regular",
             "payment_share_of_cost_regular"]].to_string(index=False))
    print(f"OK clean_nrcs_payment: {len(m)} scenarios")


if __name__ == "__main__":
    main()
