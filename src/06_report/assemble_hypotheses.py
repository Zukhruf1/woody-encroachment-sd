"""Assemble results/tables/hypothesis_outcomes.csv from the per-part hypothesis rows (one or more rows per
pre-registered hypothesis: H, variant, test, n, statistic, p/CI, decision, reason)."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import TABLES  # noqa: E402

IDS = ["H-A1", "H-A2", "H-A3", "H-B1", "H-B2", "H-B3", "H-C1", "H-C2", "H-D1", "H-D2"]
COLS = ["hypothesis", "variant", "test", "n", "statistic", "p_value", "effect", "ci_95", "decision", "reason"]


def main():
    parts = []
    for f in ("hyp_partA.csv", "hyp_partB.csv", "hyp_partC.csv", "hyp_partD.csv"):
        d = pd.read_csv(TABLES / f)
        if "variant" not in d:
            d["variant"] = "main"
        parts.append(d.reindex(columns=COLS))
    H = pd.concat(parts, ignore_index=True)
    H["variant"] = H.variant.fillna("main")
    missing = set(IDS) - set(H.hypothesis)
    assert not missing, f"missing hypotheses: {missing}"
    H["order"] = H.hypothesis.map({h: i for i, h in enumerate(IDS)})
    H = H.sort_values(["order"], kind="stable").drop(columns="order")
    H.to_csv(TABLES / "hypothesis_outcomes.csv", index=False)
    print(f"OK assemble_hypotheses: {len(H)} rows covering {H.hypothesis.nunique()} hypotheses")


if __name__ == "__main__":
    main()
