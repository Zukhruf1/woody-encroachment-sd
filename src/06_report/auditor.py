"""Number auditor for generated documents. Every number placed in report text goes through one of:
  v(...)    a value read from a results table cell, formatted, and logged as type 'result' (verify re-checks the cell);
  cell(...) a whole text cell from a results table (e.g. 'z = 3.825'); every number token inside is logged as 'result';
  lit(...)  a design literal (year, practice code, fixed parameter, citation detail) logged as 'literal' with a reason.
After rendering, check(md) fails if any number token in the document is not in the audit."""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from verify import NUM_RE, report_numbers  # noqa: E402  (same tokenizer as the verifier)

FIELDS = ["doc", "number", "context", "type", "script", "table_file", "row_key_col", "row_key", "column", "format",
          "rendered_from_cell", "reason"]


def _tok(s):
    return [m.group(0).replace("−", "-") for m in NUM_RE.finditer(s)]


class Auditor:
    def __init__(self, doc, script):
        self.doc, self.script, self.rows, self._cache = doc, script, [], {}

    def _table(self, rel):
        if rel not in self._cache:
            with open(ROOT / rel, newline="", encoding="utf-8-sig") as f:
                self._cache[rel] = list(csv.DictReader(f))
        return self._cache[rel]

    def _get(self, rel, keycols, key):
        cols = keycols.split("+")
        hits = [r for r in self._table(rel) if "|".join(str(r.get(c)) for c in cols) == key]
        if len(hits) != 1:
            raise KeyError(f"{rel}: key {keycols}={key!r} matched {len(hits)} rows")
        return hits[0]

    def v(self, rel, keycols, key, col, fmt, kind="num", context=""):
        raw = self._get(rel, keycols, key)[col]
        x = float(raw)
        rendered = format(x, fmt)
        if kind == "money":
            disp = ("−$" if x < 0 else "$") + format(abs(x), fmt)
            disp = disp if rendered.lstrip("-") != "0" else "$" + format(abs(x), fmt)
        elif kind == "pct":
            disp = rendered.replace("-", "−") + "%"
        else:
            disp = rendered.replace("-", "−")
        for t in _tok(disp):
            self.rows.append(dict(doc=self.doc, number=t, context=context, type="result", script=self.script, table_file=rel,
                                  row_key_col=keycols, row_key=key, column=col, format=fmt, rendered_from_cell=rendered, reason=""))
        return disp

    def cell(self, rel, keycols, key, col, context=""):
        raw = self._get(rel, keycols, key)[col]
        for t in _tok(raw):
            self.rows.append(dict(doc=self.doc, number=t, context=context, type="result", script=self.script, table_file=rel,
                                  row_key_col=keycols, row_key=key, column=col, format="s", rendered_from_cell=raw, reason=""))
        return raw

    def lit(self, text, reason):
        for t in _tok(text):
            self.rows.append(dict(doc=self.doc, number=t, context=text, type="literal", script=self.script, table_file="",
                                  row_key_col="", row_key="", column="", format="", rendered_from_cell="", reason=reason))
        return text

    def check(self, md):
        found = report_numbers(md)
        covered = {r["number"] for r in self.rows}
        missing = sorted({n for n in found if n not in covered})
        if missing:
            raise SystemExit(f"FAIL audit: {self.doc} has numbers not traced to a table or literal: {missing}")
        return len(found)


def write_audit(auditors, path):
    rows = [r for a in auditors for r in a.rows]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    return len(rows)
