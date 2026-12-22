"""Headline numbers of the working paper ("The Economics of Woody Encroachment in South Dakota") against the result tables.
paper_claims.csv lists each number as printed and where it comes from; the table value, rounded to the printed digits,
must be the same."""
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
CLAIMS = pd.read_csv(HERE / "paper_claims.csv", dtype=str, keep_default_na=False)


@pytest.mark.parametrize("c", CLAIMS.itertuples(), ids=CLAIMS.claim)
def test_paper_number(c):
    d = pd.read_csv(HERE.parent / "results" / "tables" / f"{c.table}.csv")
    if c.where:
        d = d.query(c.where, engine="python")
    value = float(d[c.column].agg(c.stat) if c.stat != "first" else d[c.column].iloc[0])
    digits = len(c.printed.partition(".")[2])
    assert round(value, digits) == float(c.printed)
