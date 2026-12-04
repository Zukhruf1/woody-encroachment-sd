"""Scorecard check V3 (Part C): compare the Python (statsmodels) and R (fixest) estimates of the main PPML.
Pass: |Δcoef| ≤ 1e-4 and |ΔSE| ≤ 1e-3 for every term. Writes results/tables/partC_dual_implementation.csv."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import TABLES  # noqa: E402


def main():
    py = pd.read_csv(TABLES / "partC_main_python.csv")[["term", "coef", "se"]]
    r = pd.read_csv(TABLES / "partC_main_R.csv")[["term", "coef", "se"]]
    m = py.merge(r, on="term", suffixes=("_python", "_r"), validate="1:1")
    assert len(m) == len(py) == len(r)
    m["abs_diff_coef"] = (m.coef_python - m.coef_r).abs()
    m["abs_diff_se"] = (m.se_python - m.se_r).abs()
    m["pass"] = (m.abs_diff_coef <= 1e-4) & (m.abs_diff_se <= 1e-3)
    m.to_csv(TABLES / "partC_dual_implementation.csv", index=False)
    print(m.to_string(index=False))
    print("OK partC_compare: all terms pass" if m["pass"].all() else "FAIL partC_compare")
    if not m["pass"].all():
        sys.exit(1)


if __name__ == "__main__":
    main()
